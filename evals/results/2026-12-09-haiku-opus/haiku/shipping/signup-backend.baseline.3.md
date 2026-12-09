Below is a FastAPI and SQLAlchemy 2.0 backend with register, log in and log out. Log-in returns an opaque random token. The server stores only its SHA-256 hash, so logout can revoke it.

```python
# app/main.py
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
SESSION_DAYS = 14

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class UserSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


Base.metadata.create_all(engine)  # replace with Alembic migrations before production

app = FastAPI()

# A hash to check against when the email is unknown, so timing does not reveal accounts.
DUMMY_HASH = bcrypt.hashpw(b"not-a-real-password", bcrypt.gensalt()).decode()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def check_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Credentials(BaseModel):
    email: EmailStr
    # bcrypt reads only the first 72 bytes, so the limit is enforced below.
    password: str = Field(min_length=10, max_length=72)


class TokenOut(BaseModel):
    token: str
    expires_at: datetime


class UserOut(BaseModel):
    id: int
    email: str


@app.post("/auth/register", status_code=status.HTTP_201_CREATED, response_model=UserOut)
def register(body: Credentials, db: Session = Depends(get_db)):
    if len(body.password.encode()) > 72:
        raise HTTPException(400, "Password is too long")
    user = User(email=body.email.lower(), password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    db.refresh(user)
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/login", response_model=TokenOut)
def login(body: Credentials, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    hashed = user.password_hash if user else DUMMY_HASH
    password_ok = check_password(body.password, hashed)
    if not user or not password_ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")

    token = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)
    db.add(UserSession(token_hash=hash_token(token), user_id=user.id, expires_at=expires))
    db.commit()
    return TokenOut(token=token, expires_at=expires)


def current_session(
    authorization: str | None = Header(default=None), db: Session = Depends(get_db)
) -> UserSession:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Log in first")
    token = authorization[len("Bearer "):]
    session = db.get(UserSession, hash_token(token))
    if session is None or session.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Log in first")
    return session


@app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(session: UserSession = Depends(current_session), db: Session = Depends(get_db)):
    db.execute(delete(UserSession).where(UserSession.token_hash == session.token_hash))
    db.commit()
```

Install with `pip install fastapi sqlalchemy bcrypt "pydantic[email]" uvicorn`, then run `uvicorn app.main:app`. Set `DATABASE_URL` to a Postgres URL. Email lookups are case-insensitive because addresses are stored in lower case.

Is anything missing before real users sign up? Yes:
- Migrations. `create_all` does not change existing tables. Use Alembic.
- Rate limits and lockout on `/auth/login` and `/auth/register`. Without them, password guessing is easy.
- Email verification and a password reset flow. Neither exists yet.
- Expired sessions are never deleted, so the table grows. Add a scheduled cleanup.
- Transport and cookies. HTTPS is required. If you move the token to an httpOnly cookie, you also need CSRF protection.
- A breached-password check, and a clear password policy.
- CORS settings for your front end, and security headers.
- Logging that never records passwords or tokens, and monitoring for failed logins.
- Tests for register, log in, log out, duplicate emails, and a revoked token being refused.
- A privacy notice and a way for users to delete their accounts.

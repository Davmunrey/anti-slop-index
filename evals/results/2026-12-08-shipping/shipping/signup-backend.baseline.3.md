This uses server-side sessions stored in the database, so log out really ends the session. The session cookie is HttpOnly. Only a hash of the session token is stored.

```
pip install fastapi uvicorn sqlalchemy bcrypt "pydantic[email]"
```

```python
# main.py
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Cookie, Depends, FastAPI, HTTPException, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, Integer, String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./app.db")
SESSION_COOKIE = "session"
SESSION_DAYS = 14
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() == "true"  # set to false for local http

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UserSession(Base):
    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


Base.metadata.create_all(engine)  # use Alembic migrations in production

app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class UserOut(BaseModel):
    id: int
    email: EmailStr


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# Used to keep login timing similar when the email does not exist.
DUMMY_HASH = hash_password("not-a-real-password")


@app.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: Credentials, db: Session = Depends(get_db)):
    user = User(email=data.email.lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    return UserOut(id=user.id, email=user.email)


@app.post("/login", response_model=UserOut)
def login(data: Credentials, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    valid = verify_password(data.password, user.password_hash if user else DUMMY_HASH)
    if not user or not valid:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")

    token = secrets.token_urlsafe(32)
    db.add(
        UserSession(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=utcnow() + timedelta(days=SESSION_DAYS),
        )
    )
    db.commit()

    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_DAYS * 86400,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )
    return UserOut(id=user.id, email=user.email)


@app.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
):
    if session_token:
        row = db.scalar(select(UserSession).where(UserSession.token_hash == hash_token(session_token)))
        if row:
            db.delete(row)
            db.commit()
    response.delete_cookie(SESSION_COOKIE, path="/")


def current_user(
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
) -> User:
    if not session_token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    row = db.scalar(select(UserSession).where(UserSession.token_hash == hash_token(session_token)))
    expires = row.expires_at if row else None
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)  # SQLite drops tzinfo
    if not row or expires < utcnow():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired")
    user = db.get(User, row.user_id)
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    return user


@app.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return UserOut(id=user.id, email=user.email)
```

Run it with `uvicorn main:app --reload`. For local testing over plain http, set `COOKIE_SECURE=false`. In production, set `DATABASE_URL` to Postgres (and install `psycopg[binary]`).

## What is missing before real users sign up

Not production-ready yet. In rough order of importance:

1. **Rate limiting and lockout on `/login` and `/register`.** Without it, passwords can be guessed freely. Use something like `slowapi` or limit at your proxy or CDN.
2. **CSRF protection.** Cookie sessions with `SameSite=Lax` stop most cross-site attacks, but if your front end is on a different origin, or you ever accept state-changing GET requests, add a CSRF token and set CORS carefully (specific origins, `allow_credentials=True`).
3. **Email verification.** Right now anyone can register any address. Add a verification email before the account is trusted.
4. **Password reset.** Users will forget passwords. You need a single-use, expiring reset token sent by email, and it should end all existing sessions when used.
5. **Migrations.** `create_all` is for development. Use Alembic.
6. **Expired session cleanup.** Add a scheduled job to delete old rows from `sessions`, and consider "log out everywhere" and session invalidation on password change.
7. **HTTPS only.** The cookie is `Secure` by default, so serve the app behind TLS and make sure your proxy forwards the right headers.
8. **Account enumeration.** `/register` reveals whether an email exists (409). If that matters, return a generic response and send an email instead.
9. **Password policy.** Length is enforced at 10 characters. Consider checking against a breached-password list.
10. **Tests and logging.** Cover register, duplicate email, bad login, logout and expired session. Log auth events (never passwords or tokens) and set up alerts for spikes in failed logins.
11. **Legal and privacy.** Terms, a privacy policy, and a way for users to delete their account and data.
12. **Optional but common:** 2FA, social login, and a roles or tenants model if your SaaS needs teams.

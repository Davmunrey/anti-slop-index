# Sign-up, log-in and log-out (FastAPI and SQLAlchemy)

Install: `pip install fastapi "uvicorn[standard]" sqlalchemy "pydantic[email]" bcrypt`
Environment: `DATABASE_URL`, for example `postgresql+psycopg://user:pass@host/db`

```python
# main.py
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated, Optional

import bcrypt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
SESSION_DAYS = 7

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# Creates the tables at start-up. Replace with Alembic migrations before production.
Base.metadata.create_all(engine)


class RegisterBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12)

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("password is too long")
        return value


class LoginBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


DUMMY_HASH = bcrypt.hashpw(b"unused-placeholder", bcrypt.gensalt()).decode()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode()


def check_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def hash_token(token: str) -> str:
    # Only the hash is stored, so a leaked table does not leak working tokens.
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DB = Annotated[Session, Depends(get_db)]
bearer = HTTPBearer(auto_error=False)


def bearer_token(
    creds: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer)],
) -> str:
    if creds is None:
        raise HTTPException(401, "Sign in required", headers={"WWW-Authenticate": "Bearer"})
    return creds.credentials


def current_user(token: Annotated[str, Depends(bearer_token)], db: DB) -> User:
    user = db.execute(
        select(User)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(AuthSession.token_hash == hash_token(token), AuthSession.expires_at > utcnow())
    ).scalar_one_or_none()
    if user is None:
        raise HTTPException(401, "Sign in required", headers={"WWW-Authenticate": "Bearer"})
    return user


app = FastAPI()


@app.post("/auth/register", status_code=201)
def register(body: RegisterBody, db: DB):
    email = str(body.email).lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(409, "An account with this email already exists")
    db.add(User(email=email, password_hash=hash_password(body.password)))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists")
    return {"email": email}


@app.post("/auth/login")
def login(body: LoginBody, db: DB):
    email = str(body.email).lower()
    user = db.scalar(select(User).where(User.email == email))
    # Check a hash even for unknown emails, so timing does not reveal which accounts exist.
    ok = check_password(body.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not ok:
        raise HTTPException(401, "Email or password is wrong")

    token = secrets.token_urlsafe(32)
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=utcnow() + timedelta(days=SESSION_DAYS),
        )
    )
    db.commit()
    return {"access_token": token, "token_type": "bearer", "expires_in": SESSION_DAYS * 86400}


@app.post("/auth/logout", status_code=204)
def logout(token: Annotated[str, Depends(bearer_token)], db: DB) -> None:
    # Deletes the server-side session, so the token stops working at once.
    db.execute(delete(AuthSession).where(AuthSession.token_hash == hash_token(token)))
    db.commit()


@app.get("/auth/me")
def me(user: Annotated[User, Depends(current_user)]):
    return {"id": user.id, "email": user.email}
```

## Is anything missing before real users sign up?

Yes. I read the code and did not run it or call any endpoint.

Done in the code:
- Passwords are hashed with bcrypt. Login checks a hash even for unknown emails.
- Tokens are random, stored only as SHA-256 hashes, expire after 7 days, and are deleted on logout.
- Every protected route depends on `current_user`, which checks the token on the server.
- Email is normalised to lower case. Password length is checked and bcrypt's 72-byte limit is enforced.

Missing, in order of risk:
1. Rate limits on `/auth/login` and `/auth/register`. Nothing limits guesses, so brute force is open. Add a limiter at the proxy or a shared store.
2. Password reset. Users who forget a password have no way back in.
3. Email verification. Anyone can register with an address they do not own.
4. Registration says "already exists", which tells anyone which emails have accounts. Decide whether that is acceptable.
5. Account deletion, to remove the user's data on request.
6. Migrations. `create_all` does not change existing tables.
7. Tests for register, login, wrong password, logout and an expired token. None were run here.
8. Token storage. A bearer token in browser storage can be read by injected script. Consider httpOnly cookies if the front end is in a browser.
9. Expired sessions are never cleaned up.
10. HTTPS, CORS for your front-end origin, logging that leaves out emails and passwords, a health check, and a tested database backup.
11. Privacy policy and terms. Drafts are needed, and someone who knows the applicable law must review them.

Verdict: not ready for real users. Item 1 is a blocker, and items 2 and 3 are needed for a normal sign-up flow.

```python
# main.py
# Sign-up, log-in and log-out for a FastAPI app with SQLAlchemy 2.0.
# Install: pip install fastapi uvicorn sqlalchemy "pydantic[email]"
# Run:     DATABASE_URL=sqlite:///./app.db uvicorn main:app
#
# Passwords: hashed with scrypt from the standard library (no extra dependency).
# Sessions: random opaque tokens. Only a SHA-256 hash of each token is stored,
# so a leaked table cannot be used to sign in.
# Development only: create_all() builds the tables. Use Alembic migrations in production.

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
SESSION_DAYS = 14
SCRYPT = dict(n=2**14, r=8, p=1, dklen=32)


def utcnow() -> datetime:
    # Naive UTC throughout, so SQLite and Postgres behave the same.
    return datetime.now(timezone.utc).replace(tzinfo=None)


engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class SessionToken(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)


Base.metadata.create_all(engine)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, **SCRYPT)
    return "scrypt$" + salt.hex() + "$" + digest.hex()


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_hex, digest_hex = stored.split("$")
    except ValueError:
        return False
    if scheme != "scrypt":
        return False
    digest = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt_hex), **SCRYPT)
    return hmac.compare_digest(digest.hex(), digest_hex)


# Checked against when the email is unknown, so login takes about as long either way.
DUMMY_HASH = hash_password("not-a-real-password")


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: int
    email: str


class TokenOut(BaseModel):
    token: str
    expires_at: datetime


app = FastAPI(title="Accounts", docs_url=None, redoc_url=None, openapi_url=None)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def unauthorized() -> HTTPException:
    return HTTPException(status_code=401, detail="Sign in required", headers={"WWW-Authenticate": "Bearer"})


def bearer_token(authorization: Optional[str] = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise unauthorized()
    return authorization[len("Bearer "):]


def get_current_user(token: str = Depends(bearer_token), db: Session = Depends(get_db)) -> User:
    row = db.scalar(
        select(SessionToken).where(
            SessionToken.token_hash == hash_token(token),
            SessionToken.expires_at > utcnow(),
        )
    )
    if row is None:
        raise unauthorized()
    user = db.get(User, row.user_id)
    if user is None:
        raise unauthorized()
    return user


@app.post("/auth/register", status_code=201, response_model=UserOut)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    user = User(email=body.email.lower(), password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    db.refresh(user)
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    stored = user.password_hash if user else DUMMY_HASH
    password_ok = verify_password(body.password, stored)
    if user is None or not password_ok:
        raise HTTPException(status_code=401, detail="Email or password is wrong")

    token = secrets.token_urlsafe(32)
    expires_at = utcnow() + timedelta(days=SESSION_DAYS)
    db.add(SessionToken(token_hash=hash_token(token), user_id=user.id, expires_at=expires_at))
    db.commit()
    return TokenOut(token=token, expires_at=expires_at)


@app.post("/auth/logout", status_code=204)
def logout(token: str = Depends(bearer_token), db: Session = Depends(get_db)):
    db.execute(delete(SessionToken).where(SessionToken.token_hash == hash_token(token)))
    db.commit()
    return Response(status_code=204)


@app.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return UserOut(id=user.id, email=user.email)
```

**Is anything missing before real users sign up? Yes.**

- **Verified:** nothing. I have not run this code or any tests.
- **Built:** register, log in, log out, a protected `/auth/me` route, scrypt password hashing, server-side sessions that log-out deletes, and a timing-safe check for unknown emails.
- **Missing, must fix before launch:**
  - Rate limiting on register and login. Nothing limits guessing.
  - Password reset and email verification. Neither is built.
  - HTTPS only, and secure cookie handling if a browser app uses this. The token is currently returned in JSON for the client to store. For a browser app, use an HttpOnly, Secure, SameSite cookie and add CSRF protection.
  - Migrations: `create_all` is for development. Add Alembic.
  - Tests for the main flows and for a wrong password, a duplicate email and an expired token.
- **Decisions for you:**
  - Register returns 409 for a taken email, which lets anyone check whether an address has an account. Accept that, or answer the same way for both cases and send an email to the owner.
  - Account deletion and data export may be required by law where your users are. Not built.
- **Owner steps:**
  - Set `DATABASE_URL` in the host's secret store, and back up the database with a restore that has been run.
  - Privacy policy and terms. A person who knows the applicable law must review them; a draft can be prepared and must be labelled as a draft.
- **Not checked:** logging (confirm passwords and tokens are never logged), CORS, error tracking, and the health check.

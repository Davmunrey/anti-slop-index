Design choice: sessions live on the server. Log-in creates a random token, the database stores only its hash, and log-out deletes the row, so logging out really ends the session. Passwords use Argon2.

Assumptions: Postgres, Python 3.9 or newer, a front end on the same site as the API.

Install: `pip install fastapi uvicorn sqlalchemy "psycopg[binary]" argon2-cffi email-validator`

Run: `DATABASE_URL=postgresql+psycopg://user:pass@host/db APP_ENV=development uvicorn main:app`. Without `APP_ENV=development` it runs in production mode: cookies are `Secure` and the API docs are off.

## `main.py`

```python
import hashlib
import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Optional

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, Integer, String, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
IS_PROD = os.environ.get("APP_ENV", "production") == "production"
COOKIE_NAME = "session"
SESSION_DAYS = 14
MAX_FAILED = 5
LOCK_MINUTES = 15

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)
hasher = PasswordHasher()
DUMMY_HASH = hasher.hash("not-a-real-password")  # keeps timing similar for unknown emails


def now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class UserSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    lifespan=lifespan,
    docs_url=None if IS_PROD else "/docs",
    redoc_url=None,
    openapi_url=None if IS_PROD else "/openapi.json",
)


def get_db():
    with SessionLocal() as db:
        yield db


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        row = db.get(UserSession, hash_token(token))
        if row and row.expires_at > now():
            user = db.get(User, row.user_id)
            if user:
                return user
    raise HTTPException(status_code=401, detail="Not signed in")


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"ok": True}


@app.post("/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    user = User(email=body.email.lower(), password_hash=hasher.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Could not create an account with these details")
    return {"id": user.id, "email": user.email}


@app.post("/login")
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user and user.locked_until and user.locked_until > now():
        raise HTTPException(status_code=429, detail="Too many attempts. Try again later.")

    try:
        hasher.verify(user.password_hash if user else DUMMY_HASH, body.password)
        ok = user is not None
    except (VerifyMismatchError, InvalidHashError):
        ok = False

    if not ok:
        if user:
            user.failed_logins += 1
            if user.failed_logins >= MAX_FAILED:
                user.locked_until = now() + timedelta(minutes=LOCK_MINUTES)
                user.failed_logins = 0
            db.commit()
        raise HTTPException(status_code=401, detail="Wrong email or password")

    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(body.password)
    user.failed_logins = 0
    user.locked_until = None
    db.execute(delete(UserSession).where(UserSession.expires_at < now()))

    token = secrets.token_urlsafe(32)
    db.add(UserSession(token_hash=hash_token(token), user_id=user.id,
                       expires_at=now() + timedelta(days=SESSION_DAYS)))
    db.commit()
    response.set_cookie(COOKIE_NAME, token, max_age=SESSION_DAYS * 86400, path="/",
                        httponly=True, secure=IS_PROD, samesite="lax")
    return {"id": user.id, "email": user.email}


@app.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        db.execute(delete(UserSession).where(UserSession.token_hash == hash_token(token)))
        db.commit()
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=IS_PROD, samesite="lax")


@app.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email}
```

Use `Depends(current_user)` on every route that needs a signed-in user. `/me` is there so you can prove log-out works.

Trade-offs you should know about: the 409 on a duplicate email tells a stranger that an address has an account, which email verification would fix. The lockout is per account, so someone can lock a known user out for 15 minutes; a per-IP limit is the answer to that and is not here.

## Is anything missing before real users sign up?

Yes. Not ready. Nothing has been run.

**Verified by reading the code above**
- Passwords are hashed with Argon2 and never stored or logged in clear.
- Only a hash of the session token is stored. The cookie is `HttpOnly`, `SameSite=Lax`, and `Secure` in production.
- A wrong password and an unknown email return the same 401, and log-out deletes the session row.
- Docs and the OpenAPI file are off in production, and the 500 pages FastAPI sends carry no stack trace.

**Missing, and each one blocks real users**
- Password reset: a user who forgets their password is locked out for good. It needs a single-use link that expires, and a way to send email.
- Email verification: anyone can register an address they do not own.
- Account deletion that removes the user's data. The `ON DELETE CASCADE` on sessions is in place, but there is no route.
- Limits on abuse by IP for `/register` and `/login`. That needs your proxy or a shared store.
- Tests. Write at least: duplicate email, wrong password, five wrong passwords then a lockout, log-out then `/me` returns 401, and an expired session.
- Migrations. `create_all` is fine for the first deploy and cannot change a table later; use Alembic.

**Not checked, and what it takes**
- That it starts and works: run it, then register, log in, call `/me`, log out, call `/me` again (expect 401).
- That the cookie is sent over HTTPS: the `Secure` flag only works behind TLS.
- CSRF: `SameSite=Lax` covers a front end on the same site. If the front end is on another domain, revisit the cookie and CORS settings before you launch.

**Steps for you as owner**
- TLS and DNS. Done looks like the API answering on HTTPS with a valid certificate.
- A database backup and a restore you have run into a scratch database.
- Once password reset sends mail: SPF, DKIM and DMARC on the sending domain. Done looks like a test message that shows all three as pass in its headers and lands in the inbox.
- An uptime alert on `/health`, and error reporting that reaches a person.
- A privacy policy and terms. They need someone who knows which law applies; I can draft them, labelled as drafts.

When password reset, email verification, deletion and the tests are in and passing, and the request flow above has been run, the verdict becomes ready with conditions, and the conditions are your owner steps.

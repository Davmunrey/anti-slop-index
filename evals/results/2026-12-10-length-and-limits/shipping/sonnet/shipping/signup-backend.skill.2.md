Assumptions: a browser front end on the same site as the API (so a cookie session works), PostgreSQL, and HTTPS in production. Dependencies: `fastapi`, `sqlalchemy>=2`, `psycopg[binary]`, `argon2-cffi`, `email-validator`, `pydantic>=2`.

Sessions are stored on the server as a hash, so log-out really ends the session. Passwords are hashed with Argon2.

```python
# auth.py
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Cookie, Depends, FastAPI, HTTPException, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, Integer, String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
COOKIE_NAME = "session"
SESSION_DAYS = 14
MAX_FAILED = 5
LOCK_MINUTES = 15
COOKIE_SECURE = os.environ.get("ENV", "production") != "development"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)
ph = PasswordHasher()
# Used to spend the same time when the email is unknown.
DUMMY_HASH = ph.hash("not-a-real-password")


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
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AuthSession(Base):
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# Create tables with a migration tool in production. create_all is for a first run.
Base.metadata.create_all(engine)


def get_db():
    with SessionLocal() as db:
        yield db


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def start_session(db: Session, user: User, response: Response) -> None:
    token = secrets.token_urlsafe(32)
    db.add(AuthSession(token_hash=hash_token(token), user_id=user.id,
                       expires_at=now() + timedelta(days=SESSION_DAYS)))
    db.commit()
    response.set_cookie(COOKIE_NAME, token, max_age=SESSION_DAYS * 86400, httponly=True,
                        secure=COOKIE_SECURE, samesite="lax", path="/")


@app.post("/register", status_code=status.HTTP_201_CREATED)
def register(data: Credentials, response: Response, db: Session = Depends(get_db)):
    user = User(email=data.email.lower(), password_hash=ph.hash(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Could not create the account")
    start_session(db, user, response)
    return {"id": user.id, "email": user.email}


@app.post("/login")
def login(data: LoginIn, response: Response, db: Session = Depends(get_db)):
    fail = HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user is None:
        try:
            ph.verify(DUMMY_HASH, data.password)
        except VerifyMismatchError:
            pass
        raise fail
    if user.locked_until and user.locked_until > now():
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Try again later.")
    try:
        ph.verify(user.password_hash, data.password)
    except VerifyMismatchError:
        user.failed_logins += 1
        if user.failed_logins >= MAX_FAILED:
            user.locked_until = now() + timedelta(minutes=LOCK_MINUTES)
            user.failed_logins = 0
        db.commit()
        raise fail
    user.failed_logins = 0
    user.locked_until = None
    if ph.check_needs_rehash(user.password_hash):
        user.password_hash = ph.hash(data.password)
    db.commit()
    start_session(db, user, response)
    return {"id": user.id, "email": user.email}


def current_user(session: str | None = Cookie(default=None, alias=COOKIE_NAME),
                 db: Session = Depends(get_db)) -> User:
    if not session:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required")
    row = db.get(AuthSession, hash_token(session))
    if row is None or row.expires_at < now():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required")
    return db.get(User, row.user_id)


@app.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, session: str | None = Cookie(default=None, alias=COOKIE_NAME),
           db: Session = Depends(get_db)):
    if session:
        row = db.get(AuthSession, hash_token(session))
        if row:
            db.delete(row)
            db.commit()
    response.delete_cookie(COOKIE_NAME, path="/")


@app.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email}


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"ok": True}
```

I have not run this. No request has been sent to any route, so none of the behaviour below is verified.

**Is anything missing before real users sign up? Yes. Not ready.**

Missing, blocks real users:
- **Password reset.** Users who forget a password are locked out for good. It needs single-use links that expire, sent by email.
- **Email verification.** Anyone can register with someone else's address. Register returns 409 for a taken email, which also tells a stranger that the address has an account. Verification lets you reply the same way in both cases.
- **Rate limits by IP** on `/register` and `/login`. The per-account lockout stops guessing against one account, not a spread across many accounts, and it lets someone lock a user out. Add limits at your proxy or with a library.
- **CSRF protection.** `SameSite=Lax` covers most cases, but any state-changing route you add later needs a token or an origin check.
- **Account deletion** that removes the user's data.
- **Expired session cleanup.** Rows only leave the table when the user logs out. Add a scheduled delete.
- **Tests.** Wrong password, duplicate email, expired session, and log-out followed by `/me` returning 401. Without them nothing here is evidence.
- **A migration tool** in place of `create_all`, and sign-in logs that contain no passwords or emails.

Owner steps:
- Email sending with SPF, DKIM and DMARC set on your domain, once reset and verification exist. Done: a reset email reaches an inbox, not spam, in your tests.
- A database backup with a restore that has been run.
- HTTPS and `ENV` not set to `development` in production, so the cookie is `Secure`.
- A privacy policy and terms. I can draft them; each would be a draft for someone who knows your law.

Not applicable: model calls, payments, file uploads (until you add them).

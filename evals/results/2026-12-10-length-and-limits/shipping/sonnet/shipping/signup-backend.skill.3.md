Assumptions: FastAPI with SQLAlchemy 2.x, Postgres, a browser front end on the same site, and sign-in kept in a server-side session so that log-out really ends it. Passwords are hashed with Argon2. The session token is random and only its hash is stored.

```bash
pip install fastapi uvicorn "sqlalchemy>=2" psycopg[binary] argon2-cffi "pydantic[email]"
```

```python
# auth.py
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Cookie, Depends, FastAPI, HTTPException, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, Integer, String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
COOKIE = "session"
SESSION_DAYS = 14
LOCK_AFTER = 5
LOCK_MINUTES = 15

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)
ph = PasswordHasher()
DUMMY_HASH = ph.hash("not-a-real-password")  # keeps timing similar for unknown emails


def now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)  # stored lower-case
    password_hash: Mapped[str] = mapped_column(String(255))
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class UserSession(Base):
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


def get_db():
    with SessionLocal() as db:
        yield db


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(session: str | None = Cookie(default=None, alias=COOKIE), db: Session = Depends(get_db)) -> User:
    if not session:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required")
    row = db.get(UserSession, hash_token(session))
    if not row or row.expires_at <= now():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required")
    user = db.get(User, row.user_id)
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required")
    return user


router = APIRouter(prefix="/auth")


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: Credentials, db: Session = Depends(get_db)):
    user = User(email=body.email.lower(), password_hash=ph.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        # Same answer either way, so the form cannot be used to test which emails exist.
        # Without email verification this still leaks through timing and the 201 below; see the list.
    return {"detail": "If the address can be registered, the account is ready. Sign in to continue."}


@router.post("/login")
def login(body: Credentials, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    bad = HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")

    if user is None:
        try:
            ph.verify(DUMMY_HASH, body.password)
        except VerifyMismatchError:
            pass
        raise bad
    if user.locked_until and user.locked_until > now():
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Try again later.")

    try:
        ph.verify(user.password_hash, body.password)
    except VerifyMismatchError:
        user.failed_logins += 1
        if user.failed_logins >= LOCK_AFTER:
            user.locked_until = now() + timedelta(minutes=LOCK_MINUTES)
            user.failed_logins = 0
        db.commit()
        raise bad

    user.failed_logins = 0
    user.locked_until = None
    token = secrets.token_urlsafe(32)
    db.add(UserSession(token_hash=hash_token(token), user_id=user.id, expires_at=now() + timedelta(days=SESSION_DAYS)))
    db.commit()
    response.set_cookie(
        COOKIE, token, max_age=SESSION_DAYS * 86400,
        httponly=True, secure=True, samesite="lax", path="/",
    )
    return {"detail": "Signed in"}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, session: str | None = Cookie(default=None, alias=COOKIE), db: Session = Depends(get_db)):
    if session:
        row = db.get(UserSession, hash_token(session))
        if row:
            db.delete(row)  # the session is gone on the server, not only in the browser
            db.commit()
    response.delete_cookie(COOKIE, path="/")


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email}


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)  # turn these on only in development
app.include_router(router)


@app.get("/healthz")
def healthz(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"ok": True}
```

Create the tables with a migration tool (Alembic), not `create_all`, before you deploy.

**Is anything missing before real users sign up? Yes. Not ready.**

Not checked: I have not run this code. I did not start it, create the tables, register a user or log in, so none of it is verified by running it. Run these first: register, log in with a wrong password, log in six times wrong and see the lock, log out and then reuse the old cookie (expect 401).

Missing, blocks real users:
1. Password reset with links that expire. Without it, every forgotten password is a support request or a dead account.
2. Email verification. Anyone can register an address they do not own. The register response is also not fully enumeration-proof until verification exists, because the verification email is what lets you answer the same way for new and existing addresses.
3. Rate limits by IP on `/auth/register` and `/auth/login`. The per-account lock stops guessing on one account, but it also lets an attacker lock a real user out. You need a limiter shared across instances, and I did not add one.
4. Account deletion that removes the user's data, including their sessions.
5. CSRF. `SameSite=Lax` covers cross-site POSTs in current browsers, but state the front end's origin and add an origin check on state-changing routes if you serve any other site on the same domain.
6. Errors reported to a person, logs that hold no passwords or emails, and real 404 and 500 pages. I did not see your app, so I cannot say which exist.
7. A test that proves a session from user A cannot read user B's data, once you have data routes.

Owner steps:
- TLS in front of the app (the cookie is `Secure`, so it will not be sent over plain HTTP). Done looks like: the site loads on HTTPS and the cookie has the Secure flag in the browser.
- Email sending domain with SPF, DKIM and DMARC, for the verification and reset emails. Done looks like: a test message to a Gmail address lands in the inbox, not spam.
- Database backups and a restore you have run, and an uptime alert on `/healthz`.
- A privacy policy and terms. I can draft them, but a draft needs review by someone who knows your law.

Not applicable: model calls, payments, file uploads, single sign-on. I added none.

Verdict: not ready. When 1 to 4 are built and the tests above pass, it moves to ready with conditions, with the owner steps remaining.

```python
# app.py
# Requirements: fastapi, uvicorn, sqlalchemy>=2, psycopg[binary], argon2-cffi, pydantic[email]
# Run: DATABASE_URL=postgresql+psycopg://user:pass@host/db uvicorn app:app --host 0.0.0.0 --port 8000
import hashlib
import os
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Optional

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
SESSION_DAYS = 14
COOKIE_NAME = "session"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
hasher = PasswordHasher()
# Used when the email is unknown, so a failed login takes about as long as a real one.
DUMMY_HASH = hasher.hash("not-the-password-of-any-user")


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class UserSession(Base):
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# Development only. In production, create the schema with migrations (Alembic).
Base.metadata.create_all(engine)


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=256)


class UserOut(BaseModel):
    id: int
    email: str


# In-process limiter. It resets on restart and is not shared between instances.
_attempts: dict = defaultdict(deque)


def rate_limited(key: str, limit: int, window_seconds: int) -> bool:
    now = time.monotonic()
    hits = _attempts[key]
    while hits and now - hits[0] > window_seconds:
        hits.popleft()
    if len(hits) >= limit:
        return True
    hits.append(now)
    return False


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def current_session(
    session_token: Optional[str] = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
) -> UserSession:
    if not session_token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required")
    row = db.get(UserSession, hash_token(session_token))
    if row is None or row.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required")
    return row


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.post("/auth/register", status_code=status.HTTP_201_CREATED, response_model=UserOut)
def register(body: Credentials, request: Request, db: Session = Depends(get_db)):
    if rate_limited(f"register:{client_ip(request)}", limit=10, window_seconds=3600):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many sign-ups. Try again later.")
    email = body.email.lower()
    user = User(email=email, password_hash=hasher.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/login", response_model=UserOut)
def login(body: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    if rate_limited(f"login:{client_ip(request)}:{email}", limit=5, window_seconds=900):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Try again in 15 minutes.")
    user = db.scalar(select(User).where(User.email == email))
    try:
        ok = hasher.verify(user.password_hash if user else DUMMY_HASH, body.password)
    except VerifyMismatchError:
        ok = False
    if user is None or not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(body.password)

    token = secrets.token_urlsafe(32)
    db.add(UserSession(
        token_hash=hash_token(token),
        user_id=user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS),
    ))
    db.commit()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=SESSION_DAYS * 86400,
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    session_token: Optional[str] = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
):
    if session_token:
        db.execute(delete(UserSession).where(UserSession.token_hash == hash_token(session_token)))
        db.commit()
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(COOKIE_NAME, path="/", secure=True, httponly=True, samesite="lax")
    return response


@app.get("/auth/me", response_model=UserOut)
def me(session_row: UserSession = Depends(current_session), db: Session = Depends(get_db)):
    user = db.get(User, session_row.user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required")
    return UserOut(id=user.id, email=user.email)


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok"}
```

Notes on the code:
- Passwords are hashed with Argon2. Session tokens are random, stored only as SHA-256 hashes, and sent in an HttpOnly, Secure, SameSite=Lax cookie.
- Logout deletes the session row on the server, so the old cookie stops working at once.
- Secure cookies are not sent over plain HTTP. Local development needs https://localhost or a browser that accepts Secure cookies on localhost.

## Is anything missing before real users sign up?

Yes. The code above is not ready for real users.

**Verified:** nothing. I have not run this code, the database schema or any request.

**Missing, and the code can close it:**
- Password reset. Not built. It needs single-use reset links that expire, and a sending domain with SPF, DKIM and DMARC.
- Email verification. Not built.
- Account deletion. Not built. The sessions table already cascades on user delete, but there is no endpoint.
- Rate limits are per process. With more than one instance, move them to a shared store such as Redis.
- Expired session rows are never removed. Add a scheduled delete.
- Schema changes. `create_all` runs at import. Use Alembic migrations before production.
- Tests. None run. Cover a wrong password, a duplicate email, an expired session, logout followed by `/auth/me` returning 401, and a request that reads another user's data once such routes exist.
- Registration reveals whether an email has an account (409). Accept this, or change the response to "check your email".
- CSRF. SameSite=Lax blocks most cross-site posts. Add a CSRF token before any form posts from another site.
- Logging and error tracking. None. Unhandled errors return a generic 500 and are logged by uvicorn only.
- The API docs are turned off. Keep them off in production.

**Owner steps:**
- Serve over HTTPS only, with HSTS on the domain.
- Store DATABASE_URL in a secret store.
- Take daily database backups and run one restore into a separate database. Record the time it takes.
- Set an uptime alert on `/health`.
- Email domain authentication (SPF, DKIM, DMARC) for whatever sends reset and verification mail.
- A privacy policy and terms. A draft can be written, but it must be labelled as a draft and checked by someone who knows which law applies.

**Verdict:** not ready for real users. Password reset, email verification and account deletion are missing, and nothing has been run.

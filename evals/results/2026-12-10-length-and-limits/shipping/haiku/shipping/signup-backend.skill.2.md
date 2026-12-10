I assumed a Postgres database and a single FastAPI process. Sessions are server-side, stored as hashed tokens in an HTTP-only cookie.

Install: `fastapi`, `uvicorn`, `sqlalchemy>=2`, `psycopg[binary]`, `argon2-cffi`, `pydantic[email]`.

```python
# main.py
import hashlib
import os
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Optional

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Cookie, Depends, FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
COOKIE_NAME = "session"
SESSION_TTL = timedelta(days=14)
LOGIN_WINDOW_S = 15 * 60
LOGIN_MAX_FAILURES = 5

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
hasher = PasswordHasher()
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(16))  # keeps login timing the same for unknown emails


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


Base.metadata.create_all(engine)  # replace with Alembic migrations before launch

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
_failures: dict = defaultdict(deque)  # per process; use a shared store with more than one instance


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def normalise(email: str) -> str:
    return email.strip().lower()


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


def login_blocked(key: str) -> bool:
    now = time.monotonic()
    q = _failures[key]
    while q and now - q[0] > LOGIN_WINDOW_S:
        q.popleft()
    return len(q) >= LOGIN_MAX_FAILURES


def start_session(db: Session, response: Response, user_id: int) -> None:
    token = secrets.token_urlsafe(32)
    db.add(
        AuthSession(
            token_hash=token_digest(token),
            user_id=user_id,
            expires_at=datetime.now(timezone.utc) + SESSION_TTL,
        )
    )
    db.commit()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=True,  # browsers will not send this cookie over plain http, so use https in local tests
        samesite="lax",
        path="/",
    )


@app.post("/auth/register", status_code=201)
def register(body: Credentials, response: Response, db: Session = Depends(get_db)):
    email = normalise(body.email)
    user = User(email=email, password_hash=hasher.hash(body.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists")
    start_session(db, response, user.id)
    return {"email": email}


@app.post("/auth/login")
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    email = normalise(body.email)
    if login_blocked(email):
        raise HTTPException(429, "Too many attempts. Try again in 15 minutes.")

    user = db.scalar(select(User).where(User.email == email))
    try:
        hasher.verify(user.password_hash if user else DUMMY_HASH, body.password)
        ok = user is not None
    except (VerificationError, InvalidHashError):
        ok = False

    if not ok:
        _failures[email].append(time.monotonic())
        raise HTTPException(401, "Email or password is wrong")

    _failures.pop(email, None)
    start_session(db, response, user.id)
    return {"email": user.email}


@app.post("/auth/logout", status_code=204)
def logout(session: Optional[str] = Cookie(default=None), db: Session = Depends(get_db)):
    if session:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == token_digest(session)))
        db.commit()
    response = Response(status_code=204)
    response.delete_cookie(COOKIE_NAME, path="/", secure=True, httponly=True, samesite="lax")
    return response


def current_user(
    session: Optional[str] = Cookie(default=None), db: Session = Depends(get_db)
) -> User:
    if not session:
        raise HTTPException(401, "Sign in required")
    row = db.get(AuthSession, token_digest(session))
    if row is None or row.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(401, "Sign in required")
    user = db.get(User, row.user_id)
    if user is None:
        raise HTTPException(401, "Sign in required")
    return user


@app.get("/auth/me")
def me(user: User = Depends(current_user)):
    return {"email": user.email}
```

**Is anything missing before real users sign up?** Yes.

Verified: nothing. I have not run this code or any request against it.

Missing, and needed before launch:

1. Password reset with single-use links that expire. Not built.
2. Email verification. Not built, and register currently tells a visitor whether an email is taken (409), which lets people probe for accounts.
3. Rate limiting is per process and lost on restart. Put a limit at the edge or in a shared store.
4. Migrations: `create_all` at import time is not a migration plan. Use Alembic.
5. Account deletion, and "sign out everywhere". Not built.
6. Expired session rows are never deleted. Add a scheduled cleanup.
7. Logs, a health check, and an error report channel. Not built.
8. CSRF: `SameSite=Lax` covers most cases, but add a token to state-changing routes if any cross-site form posts reach them.
9. HTTPS and `DATABASE_URL` set from the host's secret store. Owner steps.
10. Tests for each route, including a wrong password, a locked-out email, a logout followed by a reused cookie, and a request for another user's data (there is none yet, so add one when the first per-user resource appears).

**Verdict: not ready for real users.** Items 1 to 3 block launch.

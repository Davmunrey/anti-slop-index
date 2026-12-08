I assumed FastAPI with SQLAlchemy 2.x, Postgres, a browser front end on the same site, and server-side sessions instead of JWTs, so that log out really ends the session. Install: `pip install fastapi uvicorn sqlalchemy "psycopg[binary]" argon2-cffi "pydantic[email]"`.

```python
# main.py
import hashlib
import os
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]  # e.g. postgresql+psycopg://user:pass@host/db
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true") == "true"  # set "false" only for local http
COOKIE_NAME = "session"
SESSION_DAYS = 7

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)
hasher = PasswordHasher()
DUMMY_HASH = hasher.hash("not-a-real-password")  # keeps timing equal for unknown emails


def now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class UserSession(Base):
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)  # only the hash is stored
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


Base.metadata.create_all(engine)  # replace with Alembic migrations before production

app = FastAPI(docs_url=None, redoc_url=None)  # turn docs back on for development only


def get_db():
    with SessionLocal() as db:
        yield db


# --- limits: in memory, per process. Use a shared store if you run more than one instance. ---
_attempts: dict[str, deque] = defaultdict(deque)


def rate_limit(key: str, limit: int, window: int = 900) -> None:
    t = time.monotonic()
    q = _attempts[key]
    while q and t - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(429, "Too many attempts. Try again later.")
    q.append(t)


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"  # behind a proxy, configure trusted headers


def start_session(db: Session, user_id: int, response: Response) -> None:
    token = secrets.token_urlsafe(32)
    db.add(UserSession(
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        user_id=user_id,
        expires_at=now() + timedelta(days=SESSION_DAYS),
    ))
    db.commit()
    response.set_cookie(
        COOKIE_NAME, token, max_age=SESSION_DAYS * 86400,
        httponly=True, secure=COOKIE_SECURE, samesite="lax", path="/",
    )


@app.post("/auth/register", status_code=201)
def register(body: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    rate_limit(f"register:{client_ip(request)}", 10)
    user = User(email=body.email.lower(), password_hash=hasher.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That email is already registered")
    start_session(db, user.id, response)
    return {"id": user.id, "email": user.email}


@app.post("/auth/login")
def login(body: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    rate_limit(f"login:{client_ip(request)}", 20)
    rate_limit(f"login:{email}", 5)
    user = db.scalar(select(User).where(User.email == email))
    try:
        hasher.verify(user.password_hash if user else DUMMY_HASH, body.password)
        valid = user is not None
    except VerifyMismatchError:
        valid = False
    if not valid:
        raise HTTPException(401, "Wrong email or password")
    start_session(db, user.id, response)
    return {"id": user.id, "email": user.email}


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        row = db.get(UserSession, hashlib.sha256(token.encode()).hexdigest())
        if row and row.expires_at > now():
            user = db.get(User, row.user_id)
            if user:
                return user
    raise HTTPException(401, "Sign in required")


@app.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        row = db.get(UserSession, hashlib.sha256(token.encode()).hexdigest())
        if row:
            db.delete(row)  # the session ends on the server, not only in the browser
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

Notes on what I chose: passwords are hashed with Argon2, session tokens are random and stored only as a SHA-256 hash, the cookie is HttpOnly and `SameSite=Lax`, and logging in and out are checked against the database on every request. Registration reveals whether an email is taken; that is a trade-off for a clear message, and you can switch it to a neutral reply once email verification exists.

**Is anything missing before real users sign up? Yes. Not ready.**

I have not run this, so nothing here is verified: not the register-log in-log out round trip, not a wrong password, not a request after logout.

**Missing, and each one blocks real users**
- **Password reset.** A user who forgets a password is locked out for good. It needs a single-use token that expires, sent by email.
- **Email verification.** Anyone can register with someone else's address.
- **Account deletion** that removes the user's data. Add `DELETE /me`.
- **Migrations.** `create_all` is for development. Add Alembic.
- **Tests,** including a failed login, a registration with a taken email, and a call to `/me` after logout that returns 401.

**Missing, smaller**
- Delete expired rows from `sessions` on a schedule.
- CSRF: `SameSite=Lax` covers cross-site form posts. If your front end lives on a different site, you need a token or a different design.
- Sessions are not revoked when a password changes, because password change does not exist yet.
- The rate limiter is per process and forgets on restart.
- Real 404 and 500 pages, and error reporting where a person will see it. Check that logs hold no passwords or emails.

**For you to finish**
- HTTPS everywhere (the cookie is `Secure`), a strong `DATABASE_URL` secret held in the host and not in git.
- Email sending for reset and verification, with SPF, DKIM and DMARC set on your domain. Done looks like: a reset email from your domain lands in a normal inbox, not in spam.
- A database backup and one restore you have actually run.
- A privacy policy and terms from someone who knows which law applies. I can draft them, labelled as drafts.

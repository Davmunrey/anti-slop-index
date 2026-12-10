Assumptions: FastAPI with SQLAlchemy 2.x (sync), Postgres, and a browser front end on the same site. Log-in uses a server-side session in an HttpOnly cookie, so log-out really ends the session on the server. Install: `fastapi`, `sqlalchemy`, `psycopg[binary]`, `argon2-cffi`, `pydantic[email]`.

`auth.py`:

```python
import hashlib
import os
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() != "false"  # set "false" only for local http
SESSION_TTL = timedelta(days=14)
COOKIE_NAME = "sid"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UserSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)  # sha256 of the cookie value
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


Base.metadata.create_all(engine)  # fine for a first run; use Alembic migrations before real data exists

ph = PasswordHasher()
DUMMY_HASH = ph.hash("not-a-real-password")  # keeps timing similar when the email is unknown

app = FastAPI(
    docs_url=None if os.environ.get("ENV") == "production" else "/docs",
    redoc_url=None,
    openapi_url=None if os.environ.get("ENV") == "production" else "/openapi.json",
)


def get_db():
    with SessionLocal() as db:
        yield db


# Per-process limiter. It does not survive a restart and is not shared across workers.
_hits: dict[str, deque] = defaultdict(deque)


def check_limit(key: str, max_hits: int, window_s: int) -> None:
    now = time.monotonic()
    q = _hits[key]
    while q and now - q[0] > window_s:
        q.popleft()
    if len(q) >= max_hits:
        raise HTTPException(429, "Too many attempts. Try again later.", headers={"Retry-After": str(window_s)})
    q.append(now)


def client_ip(request: Request) -> str:
    # Behind a proxy this is the proxy's address. Run uvicorn with --proxy-headers and a trusted forwarded-allow-ips.
    return request.client.host if request.client else "unknown"


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


@app.get("/healthz")
def healthz(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"ok": True}


@app.post("/register", status_code=201)
def register(body: Credentials, request: Request, db: Session = Depends(get_db)):
    check_limit(f"register:{client_ip(request)}", 10, 3600)
    user = User(email=body.email.lower(), password_hash=ph.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That email is already registered.")
    return {"id": user.id, "email": user.email}


@app.post("/login")
def login(body: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    check_limit(f"login:ip:{client_ip(request)}", 20, 900)
    check_limit(f"login:email:{email}", 5, 900)  # counts every attempt, not only failures

    user = db.scalar(select(User).where(User.email == email))
    try:
        ph.verify(user.password_hash if user else DUMMY_HASH, body.password)
        password_ok = user is not None
    except (VerifyMismatchError, InvalidHashError):
        password_ok = False
    if not password_ok:
        raise HTTPException(401, "Wrong email or password.")

    token = secrets.token_urlsafe(32)
    db.add(UserSession(token_hash=hash_token(token), user_id=user.id, expires_at=utcnow() + SESSION_TTL))
    db.commit()
    response.set_cookie(
        COOKIE_NAME, token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True, secure=COOKIE_SECURE, samesite="lax", path="/",
    )
    return {"id": user.id, "email": user.email}


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(401, "Sign in required.")
    row = db.get(UserSession, hash_token(token))
    if row is None:
        raise HTTPException(401, "Sign in required.")
    if row.expires_at <= utcnow():
        db.delete(row)
        db.commit()
        raise HTTPException(401, "Session expired.")
    user = db.get(User, row.user_id)
    if user is None:
        raise HTTPException(401, "Sign in required.")
    return user


@app.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email}


@app.post("/logout", status_code=204)
def logout(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        db.execute(delete(UserSession).where(UserSession.token_hash == hash_token(token)))
        db.commit()
    resp = Response(status_code=204)
    resp.delete_cookie(COOKIE_NAME, path="/")
    return resp
```

Use `Depends(current_user)` on every other route, and filter every query by `user.id`, not by an ID from the request.

Is anything missing before real users sign up? Yes, and it is not ready. I have not run this code, so nothing below is verified.

Missing (blocks real users):
- Password reset with links that expire. Without it, anyone who forgets a password is locked out.
- Email verification. Today anyone can register with an address they do not own.
- Account deletion that removes the user's data. The `ondelete="CASCADE"` on sessions helps, but you need the route and a rule for your other tables.
- Rate limits that hold in production. The one above is per process, so several workers or a restart each get a fresh count. Use a shared store you already run.
- Migrations. `create_all` does not change existing tables; set up Alembic before the first real row.
- Tests: wrong password returns 401, unknown email returns 401, duplicate email returns 409, a request after logout returns 401, an expired session returns 401.

Not checked:
- Cookie behaviour over HTTPS on your real domain, including `Secure` and `SameSite`. If your front end is on a different site, `SameSite=Lax` will not send the cookie on cross-site POSTs, and you will need CSRF tokens and a different plan.
- The client address behind your proxy (see the comment in `client_ip`).
- Old session rows are removed only when someone presents an expired cookie. Add a periodic cleanup.

Trade-off you should decide: `/register` says when an email is taken, which lets someone test whether an address has an account. The usual fix is a generic message plus an email to the owner, which needs email sending.

Owner steps once you send email: SPF, DKIM and DMARC on the sending domain, with a test message that lands in the inbox; database backups with one restore run; uptime alert on `/healthz`. A privacy policy and terms need someone who knows your law. I can draft them, marked as drafts.

Verdict: not ready for real users. It can be ready with conditions after password reset, email verification, account deletion and the tests are done, and only the owner steps remain.

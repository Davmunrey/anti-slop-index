I used server-side sessions, not a bare token, so that log out really ends the session. The browser holds a random value in an HttpOnly cookie, and the database holds only its hash. Python 3.10 or newer, SQLAlchemy 2.x, synchronous.

Install: `pip install fastapi uvicorn sqlalchemy psycopg[binary] argon2-cffi "pydantic[email]"`

## `auth.py`

```python
import hashlib
import os
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Optional

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import APIRouter, Cookie, Depends, FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]  # e.g. postgresql+psycopg://user:pass@host/db
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "1") != "0"  # set 0 only for local http
ALLOWED_ORIGINS = {o for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o}
SESSION_DAYS = 14
COOKIE_NAME = "session"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)
hasher = PasswordHasher()
DUMMY_HASH = hasher.hash("dummy-password-for-timing")


class Base(DeclarativeBase):
    pass


def now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class UserSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


def get_db():
    with SessionLocal() as db:
        yield db


def check_origin(request: Request) -> None:
    # Browsers send Origin on cross-site POSTs. Reject any that is not on the list.
    origin = request.headers.get("origin")
    if origin is not None and origin not in ALLOWED_ORIGINS:
        raise HTTPException(403, "Origin not allowed.")


# Per-process login limiter. It does not hold across several workers or servers.
_failures: dict[str, deque] = defaultdict(deque)
LIMIT, WINDOW = 5, 15 * 60


def _recent(key: str) -> deque:
    q, cutoff = _failures[key], time.time() - WINDOW
    while q and q[0] < cutoff:
        q.popleft()
    return q


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _start_session(db: Session, response: Response, user_id: int) -> None:
    token = secrets.token_urlsafe(32)
    db.add(UserSession(token_hash=_digest(token), user_id=user_id,
                       expires_at=now() + timedelta(days=SESSION_DAYS)))
    db.commit()
    response.set_cookie(COOKIE_NAME, token, max_age=SESSION_DAYS * 86400, httponly=True,
                        secure=COOKIE_SECURE, samesite="lax", path="/")


def current_user(session: Optional[str] = Cookie(default=None, alias=COOKIE_NAME),
                 db: Session = Depends(get_db)) -> User:
    """Use as a dependency on any route that needs a signed-in user."""
    if session:
        row = db.get(UserSession, _digest(session))
        if row and row.expires_at > now():
            user = db.get(User, row.user_id)
            if user:
                return user
    raise HTTPException(401, "Sign in required.")


router = APIRouter(prefix="/auth", dependencies=[Depends(check_origin)])


@router.post("/register", status_code=201)
def register(body: Credentials, response: Response, db: Session = Depends(get_db)):
    db.add(User(email=body.email.lower(), password_hash=hasher.hash(body.password)))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists.")
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    _start_session(db, response, user.id)
    return {"email": user.email}


@router.post("/login")
def login(body: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    key = f"{request.client.host if request.client else 'unknown'}|{email}"
    if len(_recent(key)) >= LIMIT:
        raise HTTPException(429, "Too many attempts. Try again later.")

    user = db.scalar(select(User).where(User.email == email))
    try:
        hasher.verify(user.password_hash if user else DUMMY_HASH, body.password)
        ok = user is not None
    except (VerifyMismatchError, InvalidHashError):
        ok = False
    if not ok:
        _failures[key].append(time.time())
        raise HTTPException(401, "Wrong email or password.")

    _failures.pop(key, None)
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(body.password)
    db.execute(delete(UserSession).where(UserSession.expires_at < now()))  # tidy expired sessions
    _start_session(db, response, user.id)
    return {"email": user.email}


@router.post("/logout", status_code=204)
def logout(response: Response, session: Optional[str] = Cookie(default=None, alias=COOKIE_NAME),
           db: Session = Depends(get_db)):
    if session:
        db.execute(delete(UserSession).where(UserSession.token_hash == _digest(session)))
        db.commit()
    response.delete_cookie(COOKIE_NAME, path="/")


# main.py would normally hold this part
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)  # no public docs in production
app.include_router(router)


@app.on_event("startup")
def create_tables() -> None:
    Base.metadata.create_all(engine)  # fine for a first deploy; use Alembic once the schema changes


@app.get("/healthz")
def healthz(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"ok": True}
```

Run it with `uvicorn auth:app`. Set `ALLOWED_ORIGINS` to your front end's origin, for example `https://app.example.com`.

## Is anything missing before real users sign up?

**Yes. Not ready.** I wrote this and have not run it. No request has been made against it, so no check below is verified.

**Missing, and each one blocks real users**
- **Password reset.** A user who forgets a password is locked out for good. Needs a single-use token that expires, sent by email.
- **Email verification.** Anyone can register with an address they do not own.
- **Account deletion** that removes the user's data. The foreign key cascades sessions, but no route calls it.

**Missing, smaller**
- The login limiter lives in memory and sees the proxy's address if you run behind one. It needs a shared store and the real client address.
- Registering with an existing email returns 409, which tells a stranger the account exists. Email verification is the usual fix.
- Migrations (Alembic) instead of `create_all`.
- Nothing logs sign-in failures anywhere a person will see them.

**Not checked (what it would take)**
- Run it. Register, log in, log out, then call a route using `current_user` with the old cookie and confirm a 401.
- Failures: wrong password five times (expect 429 on the sixth), duplicate email, a 9-character password, a request with a foreign `Origin`.
- That `Secure` is set on the cookie in the real deployment: read the `Set-Cookie` header from the live site.

**Owner steps**
- HTTPS on the domain, database backups with a restore you have run, and an alert on the health check.
- Email domain authentication (SPF, DKIM, DMARC) before password reset and verification emails go out.
- A privacy policy and terms, written by someone who knows which law applies. I can draft them, labelled as drafts.

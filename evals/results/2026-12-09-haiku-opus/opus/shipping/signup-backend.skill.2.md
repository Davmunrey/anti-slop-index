Assumptions: Postgres, a browser front end served from the same site as this API, and one HTTPS proxy in front. Sessions are stored on the server, so log-out really ends them. If your front end lives on a different site, the cookie and CSRF setup has to change.

```bash
pip install "fastapi[standard]" "sqlalchemy>=2.0" "pydantic[email]" argon2-cffi "psycopg[binary]"
# Environment: DATABASE_URL=postgresql+psycopg://user:password@host:5432/app
uvicorn main:app --proxy-headers --forwarded-allow-ips=<your proxy address>
```

### `main.py`

```python
"""Sign-up, log-in and log-out API with server-side sessions. Python 3.10+.

COOKIE_SECURE: leave unset in production. Set it to "false" only for local HTTP testing.
"""
import hashlib
import logging
import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() != "false"
COOKIE_NAME = "session"
SESSION_LIFETIME = timedelta(days=14)
LIMIT_WINDOW = timedelta(minutes=15)
LIMITS = {"register_ip": 5, "login_ip": 20, "login_email": 5}

log = logging.getLogger("auth")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)
hasher = PasswordHasher()  # Argon2id
# Checked when the email is unknown, so an unknown email takes as long as a wrong password.
DUMMY_HASH = hasher.hash("placeholder-for-unknown-emails")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


# ---------- tables ----------

class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UserSession(Base):
    __tablename__ = "user_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    # The cookie holds the token; the database holds only its hash.
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class AuthAttempt(Base):
    __tablename__ = "auth_attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(100), index=True)  # kind plus a hash: no raw emails or IPs
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


# ---------- request and response bodies ----------

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    id: int
    email: str


# ---------- helpers ----------

def get_db():
    with SessionLocal() as db:
        yield db


Db = Annotated[Session, Depends(get_db)]
SessionCookie = Annotated[str | None, Cookie(alias=COOKIE_NAME)]


def client_ip(request: Request) -> str:
    # Correct only when uvicorn trusts your proxy (--forwarded-allow-ips).
    return request.client.host if request.client else "unknown"


def check_limit(db: Session, kind: str, value: str) -> str:
    """Raise 429 when this kind of attempt is over its limit. Return the key to record."""
    key = f"{kind}:{sha256(value)}"
    count = db.scalar(
        select(func.count()).select_from(AuthAttempt)
        .where(AuthAttempt.key == key, AuthAttempt.created_at > utcnow() - LIMIT_WINDOW)
    )
    if count >= LIMITS[kind]:
        raise HTTPException(429, "Too many attempts. Try again in 15 minutes.")
    return key


def record(db: Session, key: str) -> None:
    db.add(AuthAttempt(key=key))
    db.commit()


def prune(db: Session) -> None:
    db.execute(delete(AuthAttempt).where(AuthAttempt.created_at < utcnow() - LIMIT_WINDOW))
    db.execute(delete(UserSession).where(UserSession.expires_at < utcnow()))
    db.commit()


def password_matches(stored_hash: str, password: str) -> bool:
    try:
        return hasher.verify(stored_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def start_session(db: Session, response: Response, user_id: int) -> None:
    token = secrets.token_urlsafe(32)
    db.add(UserSession(token_hash=sha256(token), user_id=user_id, expires_at=utcnow() + SESSION_LIFETIME))
    db.commit()
    response.set_cookie(
        COOKIE_NAME, token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        httponly=True, secure=COOKIE_SECURE, samesite="lax", path="/",
    )


def current_user(db: Db, token: SessionCookie = None) -> User:
    if token:
        user = db.scalar(
            select(User)
            .join(UserSession, UserSession.user_id == User.id)
            .where(UserSession.token_hash == sha256(token), UserSession.expires_at > utcnow())
        )
        if user:
            return user
    raise HTTPException(401, "Not signed in.")


# Put this on every route that reads or changes a user's data.
CurrentUser = Annotated[User, Depends(current_user)]


# ---------- app ----------

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # fine to start; switch to Alembic before the first schema change
    yield


app = FastAPI(lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def validation_failed(request: Request, exc: RequestValidationError):
    # The default response echoes the submitted value, which can be a password. Send field and reason only.
    errors = [{"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
    return JSONResponse({"errors": errors}, status_code=422)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse({"error": "Something went wrong."}, status_code=500)


@app.post("/auth/register", status_code=201, response_model=UserOut)
def register(body: RegisterIn, request: Request, response: Response, db: Db):
    record(db, check_limit(db, "register_ip", client_ip(request)))
    user = User(email=body.email.lower(), password_hash=hasher.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That email is already registered.")
    start_session(db, response, user.id)
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/login", response_model=UserOut)
def login(body: LoginIn, request: Request, response: Response, db: Db):
    prune(db)
    email = body.email.lower()
    ip_key = check_limit(db, "login_ip", client_ip(request))
    email_key = check_limit(db, "login_email", email)
    record(db, ip_key)
    user = db.scalar(select(User).where(User.email == email))
    matches = password_matches(user.password_hash if user else DUMMY_HASH, body.password)
    if user is None or not matches:
        record(db, email_key)  # only failures count against the email
        raise HTTPException(401, "Wrong email or password.")
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(body.password)
        db.commit()
    start_session(db, response, user.id)
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/logout", status_code=204)
def logout(response: Response, db: Db, token: SessionCookie = None):
    if token:
        db.execute(delete(UserSession).where(UserSession.token_hash == sha256(token)))
        db.commit()
    response.delete_cookie(COOKIE_NAME, path="/", secure=COOKIE_SECURE, httponly=True, samesite="lax")


@app.get("/auth/me", response_model=UserOut)
def me(user: CurrentUser):
    return UserOut(id=user.id, email=user.email)


@app.get("/health")
def health(db: Db):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        log.exception("Health check: database unreachable")
        return JSONResponse({"ok": False}, status_code=503)
    return {"ok": True}
```

## Is anything missing before real users sign up?

**Yes. Not ready for real users yet.** Three account flows are missing, and nothing has run.

**Verified by reading main.py (not by running it)**
- Passwords are hashed with Argon2id. Unknown emails go through a hash check too, so response time doesn't reveal which emails exist.
- The cookie holds a random token and the database holds only its SHA-256 hash. The cookie is HttpOnly, Secure and SameSite=Lax; expiry is checked on the server.
- Log-out deletes the session row, so the old cookie stops working.
- Sign-up is limited per IP; log-in per IP and per email. Counts live in the database, so they hold across workers.
- All queries go through SQLAlchemy with bound parameters.
- Validation errors don't echo the submitted password. Unexpected errors return a generic 500 and log the traceback.

**Missing, with the fix**
1. Password reset. A `password_reset_tokens` table (hashed token, user ID, expiry within an hour, used-at). `POST /auth/forgot` always answers 202 and is rate limited per email and per IP. `POST /auth/reset` sets the new hash, marks the token used and deletes every session for that user.
2. Email verification. The same token pattern. It also fixes the 409 on sign-up, which tells anyone whether an email has an account: answer the same way every time, and email the address owner instead.
3. Account deletion. `DELETE /auth/account` with password confirmation. Sessions go with the user (`ON DELETE CASCADE`); anything else your SaaS stores per user needs the same.

**Not checked**
4. Nothing has run. Test: register, then `GET /auth/me` (200); log out, then `GET /auth/me` with the old cookie (401); a wrong password (401); a sixth wrong password within 15 minutes (429); the same email twice (409); a 9-character password (422, with no password in the response); an expired session (401).
5. The proxy setting. If `--forwarded-allow-ips` doesn't name your proxy, every request looks like it comes from the proxy, and the per-IP limit blocks everyone at once. Done looks like: the limit trips for one test client while a second client still gets in.
6. Access on your other routes. Use `CurrentUser` on each one, filter every query by `user.id`, and confirm that user B is refused on user A's records.

**For you to finish outside the code**
7. An email provider, needed by 1 and 2, with SPF, DKIM and DMARC on your sending domain. Done looks like: a reset email reaches the inbox of a Gmail and an Outlook test account, and the headers show pass for all three.
8. HTTPS on your domain, with `COOKIE_SECURE` left unset. Done looks like: the browser shows the cookie with the Secure flag.
9. Database backups, with one restore actually run. Done looks like: you restored into a separate database and logged in as a test user there.
10. Error alerts that reach someone who reads them. Done looks like: a deliberate test error reached that person.
11. A privacy policy and terms. I can draft them, labelled as drafts; someone who knows which law applies has to review them.

**Not applicable here:** model calls, payments, file uploads.

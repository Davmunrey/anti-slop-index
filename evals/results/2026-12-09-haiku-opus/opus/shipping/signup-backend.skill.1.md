Assumptions: the database is Postgres, the code runs on Python 3.10 or newer, and the browser front end is served from the same site as this API. Sessions use a cookie, not a token in local storage.

## auth_app.py

```python
# auth_app.py: register, log in and log out with FastAPI and SQLAlchemy 2.0.
#
# pip install fastapi "uvicorn[standard]" "sqlalchemy>=2.0" "psycopg[binary]" "pydantic[email]>=2" "argon2-cffi>=23.1"
# Run behind your proxy:
#   uvicorn auth_app:app --proxy-headers --forwarded-allow-ips="<your proxy's IP>"
#
# Environment:
#   DATABASE_URL   postgresql+psycopg://user:pass@host:5432/db   (required)
#   COOKIE_SECURE  default "true"; set "false" only for plain-HTTP testing on a host other than localhost
#   ENABLE_DOCS    "true" to serve /docs; off by default
#
# Sessions live in the database. The browser keeps a random token in an HttpOnly
# cookie and the database keeps only its SHA-256 hash, so a copy of the database
# does not hand out live sessions. Logging out deletes the row, so the cookie stops working.

import hashlib
import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Boolean, DateTime, ForeignKey, String, create_engine, delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() != "false"
ENABLE_DOCS = os.environ.get("ENABLE_DOCS", "false").lower() == "true"

SESSION_COOKIE = "session"
SESSION_TTL = timedelta(days=14)
PASSWORD_MIN, PASSWORD_MAX = 12, 128
LOGIN_WINDOW = timedelta(minutes=15)
MAX_FAILED_LOGINS_PER_EMAIL = 5
MAX_FAILED_LOGINS_PER_IP = 30
SIGNUP_WINDOW = timedelta(hours=1)
MAX_SIGNUPS_PER_IP = 5

ph = PasswordHasher()  # Argon2id with the library's default parameters
DUMMY_HASH = ph.hash(secrets.token_urlsafe(16))  # verified against when the email is unknown


# ---------- Database ----------

class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)  # stored lowercased
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuthSession(Base):
    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AuthAttempt(Base):
    """Recent sign-up and log-in attempts, used for rate limits. Pruned after a day."""
    __tablename__ = "auth_attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(16))  # "login" or "register"
    email: Mapped[str] = mapped_column(String(320), index=True)
    ip: Mapped[str] = mapped_column(String(64), index=True)
    succeeded: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db():
    with SessionLocal() as db:
        yield db


# ---------- Helpers ----------

def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def client_ip(request: Request) -> str:
    # Correct only when uvicorn runs with --proxy-headers and the proxy's IP is trusted.
    return request.client.host if request.client else "unknown"


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return ph.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def count_attempts(db: Session, kind: str, since: datetime, *, email: str | None = None,
                   ip: str | None = None, failed_only: bool = False) -> int:
    stmt = select(func.count()).select_from(AuthAttempt).where(
        AuthAttempt.kind == kind, AuthAttempt.created_at > since
    )
    if email is not None:
        stmt = stmt.where(AuthAttempt.email == email)
    if ip is not None:
        stmt = stmt.where(AuthAttempt.ip == ip)
    if failed_only:
        stmt = stmt.where(AuthAttempt.succeeded.is_(False))
    return db.scalar(stmt) or 0


def record_attempt(db: Session, kind: str, email: str, ip: str, succeeded: bool) -> None:
    db.add(AuthAttempt(kind=kind, email=email, ip=ip, succeeded=succeeded))
    # These rows hold email addresses and IPs: keep one day only.
    db.execute(delete(AuthAttempt).where(AuthAttempt.created_at < utcnow() - timedelta(days=1)))
    db.commit()


def start_session(db: Session, response: Response, user_id: int) -> None:
    token = secrets.token_urlsafe(32)
    db.execute(delete(AuthSession).where(AuthSession.user_id == user_id, AuthSession.expires_at < utcnow()))
    db.add(AuthSession(token_hash=hash_token(token), user_id=user_id, expires_at=utcnow() + SESSION_TTL))
    db.commit()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


def current_user(
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
) -> User:
    """Use as a dependency on every route that needs a signed-in user."""
    if not session_token:
        raise HTTPException(401, "Not signed in.")
    user = db.execute(
        select(User)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(AuthSession.token_hash == hash_token(session_token), AuthSession.expires_at > utcnow())
    ).scalar_one_or_none()
    if user is None:
        raise HTTPException(401, "Not signed in.")
    return user


# ---------- Schemas ----------

class RegisterBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=PASSWORD_MIN, max_length=PASSWORD_MAX)


class LoginBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=PASSWORD_MAX)


class UserOut(BaseModel):
    id: int
    email: str


# ---------- App ----------

@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Fine for a first deploy. Move to Alembic migrations before the schema changes.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    lifespan=lifespan,
    docs_url="/docs" if ENABLE_DOCS else None,
    redoc_url=None,
    openapi_url="/openapi.json" if ENABLE_DOCS else None,
)


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    # FastAPI's default 422 body echoes the submitted values, passwords included.
    errors = [
        {"field": ".".join(str(part) for part in err["loc"][1:]), "message": err["msg"]}
        for err in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.post("/auth/register", status_code=201, response_model=UserOut)
def register(body: RegisterBody, request: Request, response: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    ip = client_ip(request)
    if count_attempts(db, "register", utcnow() - SIGNUP_WINDOW, ip=ip) >= MAX_SIGNUPS_PER_IP:
        raise HTTPException(429, "Too many sign-ups from this network. Try again later.")

    user = User(email=email, password_hash=ph.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        record_attempt(db, "register", email, ip, False)
        raise HTTPException(409, "An account with this email already exists.")

    record_attempt(db, "register", email, ip, True)
    start_session(db, response, user.id)
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/login", response_model=UserOut)
def login(body: LoginBody, request: Request, response: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    ip = client_ip(request)
    since = utcnow() - LOGIN_WINDOW
    if (
        count_attempts(db, "login", since, email=email, failed_only=True) >= MAX_FAILED_LOGINS_PER_EMAIL
        or count_attempts(db, "login", since, ip=ip, failed_only=True) >= MAX_FAILED_LOGINS_PER_IP
    ):
        raise HTTPException(429, "Too many failed attempts. Wait 15 minutes and try again.")

    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        verify_password(DUMMY_HASH, body.password)  # same work either way, so timing reveals nothing
        ok = False
    else:
        ok = verify_password(user.password_hash, body.password)

    record_attempt(db, "login", email, ip, ok)
    if not ok:
        raise HTTPException(401, "Email or password is incorrect.")

    if ph.check_needs_rehash(user.password_hash):
        user.password_hash = ph.hash(body.password)
        db.commit()
    start_session(db, response, user.id)
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/logout", status_code=204)
def logout(
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
):
    if session_token:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == hash_token(session_token)))
        db.commit()
    resp = Response(status_code=204)
    resp.delete_cookie(SESSION_COOKIE, path="/", secure=COOKIE_SECURE, httponly=True, samesite="lax")
    return resp


@app.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return UserOut(id=user.id, email=user.email)


@app.get("/healthz")
def healthz(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"ok": True}
```

Protect your other routes with `user: User = Depends(current_user)`. Any route that changes data must use POST, PUT, PATCH or DELETE, never GET. The `SameSite=Lax` cookie is what keeps other sites from making those requests as your user.

## Is anything missing before real users sign up?

**Yes.** Three account flows that real users need are not built, and I have not run any of this code.

**Missing**

1. **Password reset.** A user who forgets their password is locked out for good. To fix it, add `POST /auth/password-reset`, which always answers 202 so it does not reveal which addresses have accounts. It emails a random single-use token, stores only the token's hash, and the token expires after a short window such as 30 minutes. A confirm endpoint sets the new password and deletes all of that user's sessions. Rate-limit both endpoints by email and by IP, the same way `login` is limited.
2. **Email verification.** Right now anyone can sign up with someone else's address, so you cannot trust the address for password reset. To fix it, add an `email_verified_at` column, send a verification link built the same way as the reset link, and block anything that needs a real address until it is set. Once this exists, `register` can give the same answer for new and existing addresses. Today its 409 tells anyone that an address has an account.
3. **Account deletion.** To fix it, add `DELETE /auth/account` and require the current password. It deletes the user row, and the sessions go with it through `ON DELETE CASCADE`. Any table you add later that is keyed on the user must be deleted in the same step.
4. **Tests.** There are none. Cover these cases:
   - Register, call `/auth/me`, log out, then call `/auth/me` again. The last call returns 401.
   - Reuse an old cookie after logout. You get 401.
   - Enter a wrong password six times. You get 429.
   - Register the same email twice. You get 409.
   - Register with an 11-character password. You get 422, and the password is not echoed back.
5. **Error alerts.** Errors only reach the server log. Send them to an error tracker or a log alert that a person reads.

**Verified in the code above (read, not run)**

- Passwords are hashed with Argon2id (`ph`) and rehashed at login when the parameters change.
- Sessions are kept on the server. `logout` deletes the row, so a copied cookie stops working. The cookie is HttpOnly, Secure and SameSite=Lax (`start_session`).
- An unknown email and a wrong password get the same message and the same hashing work (`DUMMY_HASH`).
- Limits are stored in the database, so they hold across workers. `login` allows 5 failed attempts per email and 30 per IP in 15 minutes. `register` allows 5 sign-ups per IP per hour. Be aware that the per-email limit lets someone lock a user out for 15 minutes.
- All queries go through the ORM, so none are built from strings.
- Validation errors do not echo passwords, and `/docs` is off unless `ENABLE_DOCS` is set.

**Not checked**

- That the code runs at all against your Postgres. Run it through the tests in item 4.
- Client IPs behind your proxy. Without `--proxy-headers` and the proxy's IP in `--forwarded-allow-ips`, every request looks like it comes from the proxy, and the per-IP limits lock everyone out together.

**Your steps, outside the code**

- **HTTPS on every page.** The Secure cookie is not sent over plain HTTP.
- **Email domain authentication.** Before reset and verification emails go out, set up SPF, DKIM and DMARC for the sending domain. Done looks like this: a test email reaches the inbox at Gmail and at Outlook, and its headers show SPF and DKIM passing.
- **Database backups.** Set them up and run one real restore.
- **Privacy policy and terms.** You store email addresses and IP addresses. I can draft both, marked as drafts. Someone who knows which law applies to your users has to check them.

**Not applicable here:** model calls, payments and file uploads.

**Verdict:** not ready for real users. Once items 1 to 5 are built and the tests pass, it is ready with conditions. The conditions are your four steps.

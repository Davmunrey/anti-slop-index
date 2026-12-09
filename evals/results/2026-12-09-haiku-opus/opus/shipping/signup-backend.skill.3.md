Assumptions: Postgres, email and password accounts, and a browser front end on the same site as the API. Sessions are random tokens stored hashed in the database and sent as an HttpOnly cookie, so log-out ends the session on the server, not only in the browser.

Install:

```bash
pip install fastapi "uvicorn[standard]" sqlalchemy "psycopg[binary]" argon2-cffi "pydantic[email]"
```

`main.py`:

```python
"""Register, log in and log out for a FastAPI app. Postgres through SQLAlchemy 2."""
import hashlib
import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]  # postgresql+psycopg://user:password@host/dbname
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() != "false"
IS_PRODUCTION = os.environ.get("ENV") == "production"

SESSION_COOKIE = "session"
SESSION_TTL = timedelta(days=14)
PASSWORD_MIN, PASSWORD_MAX = 12, 128

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
hasher = PasswordHasher()  # Argon2id with the library's current defaults
# Checked when the email is unknown, so a wrong email takes as long as a wrong password.
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(16))


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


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
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class RateEvent(Base):
    """One row per attempt. Shared by all workers because it lives in the database."""
    __tablename__ = "rate_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(300), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=PASSWORD_MIN, max_length=PASSWORD_MAX)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=PASSWORD_MAX)


class UserOut(BaseModel):
    id: int
    email: str


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Enough for a first deploy. Move to Alembic migrations before the schema changes.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    lifespan=lifespan,
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None,
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    # The default 422 body echoes the submitted values, passwords included. This one does not.
    errors = [
        {"field": ".".join(str(part) for part in e["loc"][1:]), "message": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


def get_db():
    with SessionLocal() as db:
        yield db


def client_ip(request: Request) -> str:
    # Behind a proxy, start uvicorn with --proxy-headers and --forwarded-allow-ips set to
    # the proxy's address. Otherwise every user shares the proxy's IP in the limits below.
    return request.client.host if request.client else "unknown"


def limit(db: Session, key: str, max_events: int, window: timedelta) -> None:
    db.execute(delete(RateEvent).where(RateEvent.key == key, RateEvent.created_at < utcnow() - window))
    count = db.scalar(select(func.count()).select_from(RateEvent).where(RateEvent.key == key))
    if count >= max_events:
        db.commit()
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Try again later.")
    db.add(RateEvent(key=key))
    db.commit()


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def start_session(db: Session, response: Response, user_id: int) -> None:
    token = secrets.token_urlsafe(32)
    db.add(UserSession(token_hash=hash_token(token), user_id=user_id, expires_at=utcnow() + SESSION_TTL))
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


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Use as a dependency on every route that needs to know who is asking."""
    token = request.cookies.get(SESSION_COOKIE)
    user = None
    if token:
        user = db.scalar(
            select(User)
            .join(UserSession, UserSession.user_id == User.id)
            .where(UserSession.token_hash == hash_token(token), UserSession.expires_at > utcnow())
        )
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in.")
    return user


@app.post("/auth/register", status_code=201, response_model=UserOut)
def register(body: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    limit(db, f"register:ip:{client_ip(request)}", 5, timedelta(hours=1))
    user = User(email=body.email.strip().lower(), password_hash=hasher.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")
    start_session(db, response, user.id)
    return {"id": user.id, "email": user.email}


@app.post("/auth/login", response_model=UserOut)
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    limit(db, f"login:ip:{client_ip(request)}", 30, timedelta(minutes=15))
    limit(db, f"login:email:{email}", 10, timedelta(minutes=15))

    user = db.scalar(select(User).where(User.email == email))
    password_ok = verify_password(user.password_hash if user else DUMMY_HASH, body.password)
    if user is None or not password_ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email or password is incorrect.")

    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(body.password)
        db.commit()
    start_session(db, response, user.id)
    return {"id": user.id, "email": user.email}


@app.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> None:
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        db.execute(delete(UserSession).where(UserSession.token_hash == hash_token(token)))
        db.commit()
    response.delete_cookie(SESSION_COOKIE, path="/", secure=COOKIE_SECURE, httponly=True, samesite="lax")


@app.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email}
```

Run in production with `ENV=production` and, behind a proxy, `uvicorn main:app --proxy-headers --forwarded-allow-ips=<proxy address>`. For local HTTP testing on a host other than localhost, set `COOKIE_SECURE=false`. Keep `DATABASE_URL` in an environment file that is listed in `.gitignore`.

## Is anything missing before real users sign up?

Yes. Verdict: not ready. Three flows a real user needs do not exist yet, and I have not run any of this.

Missing:

1. Password reset. Without it, a user who forgets their password is locked out for good. Fix: a table holding a hash of a random token, a short expiry (30 to 60 minutes), single use, and on success delete all of that user's sessions. Answer the same way whether or not the email has an account, and rate-limit it like login.
2. Email verification. Today anyone can register an address they do not own. Fix: an `email_verified_at` column, a token mailed at sign-up, and a block on anything that needs a confirmed address until it is set.
3. Account deletion that removes the data. Sessions already cascade. Every table you add later that holds user data needs to cascade too, or be deleted in the same transaction.
4. Email sending. Items 1 and 2 need it, and the domain needs the owner steps below.
5. Tests for each journey, with failures: register then `/auth/me` returns the user; a second register with the same email gives 409; a wrong password gives 401; the 11th login attempt in 15 minutes gives 429; after log-out, the old cookie on `/auth/me` gives 401.
6. A daily job that deletes expired `user_sessions` rows and `rate_events` rows older than a day. The code only cleans up keys that come back.

Not checked:

- Whether it runs. I have not started it against Postgres.
- Cross-site requests. The cookie is `SameSite=Lax`, which stops other sites from sending it with a POST in current browsers. If your front end is on a different site from the API, this needs CORS with an allowlist and a CSRF token. Tell me the two domains and I will add it.
- Client IPs behind your proxy. Without the uvicorn flags above, all users share one IP and the per-IP limits lock everyone out together. To check: log `client_ip` for two requests from different networks and confirm they differ.
- Docs hidden in production. With `ENV=production`, a request to `/docs` should give 404.

Only you can finish:

- HTTPS on the domain. The cookie is `Secure`, so browsers will not send it over plain HTTP. Done when a log-in over HTTPS sets the cookie and the next request carries it.
- SPF, DKIM and DMARC for the domain that sends reset and verification emails. Done when a test email to a Gmail address shows `spf=pass`, `dkim=pass` and `dmarc=pass` in its headers and lands in the inbox.
- Database backups, with one restore actually performed. Done when you have restored to a separate database and logged in there with a test account.
- A privacy policy and terms. You will hold email addresses and password hashes, and someone who knows which law applies must approve the text. I can write drafts, labelled as drafts.

Known trade-off: register returns 409 for a taken email, which tells anyone whether an address has an account. Once verification exists, change it to always answer "check your email".

Not applicable: model call limits, because nothing here calls a model.

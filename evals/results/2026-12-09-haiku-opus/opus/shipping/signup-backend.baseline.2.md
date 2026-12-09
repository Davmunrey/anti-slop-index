This uses server-side sessions in an HttpOnly cookie, so logging out really ends the session.

```python
"""
Sign-up, log-in and log-out backend (FastAPI + SQLAlchemy 2.0).

pip install fastapi "uvicorn[standard]" "sqlalchemy>=2.0" "psycopg[binary]" argon2-cffi email-validator

DATABASE_URL=postgresql+psycopg://user:pass@localhost/app uvicorn app:app --reload
Set COOKIE_SECURE=false only for local development over plain http.
"""
import hashlib
import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Annotated, Iterator

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
COOKIE_NAME = "session_id"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").lower() != "false"
SESSION_TTL = timedelta(days=14)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

password_hasher = PasswordHasher()  # Argon2id with the library's current defaults
# Checked when the email is unknown, so a failed login takes the same time either way.
DUMMY_HASH = password_hasher.hash(secrets.token_urlsafe(32))


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------- models ----------
class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    # SHA-256 of the cookie value: a leaked database row cannot be replayed as a cookie.
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# ---------- schemas ----------
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str


# ---------- app and dependencies ----------
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # replace with Alembic migrations before production
    yield


app = FastAPI(lifespan=lifespan)


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db


DB = Annotated[Session, Depends(get_db)]


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def start_session(db: Session, response: Response, user: User) -> None:
    token = secrets.token_urlsafe(32)
    db.add(
        AuthSession(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=utcnow() + SESSION_TTL,
        )
    )
    db.commit()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


def current_user(request: Request, db: DB) -> User:
    token = request.cookies.get(COOKIE_NAME)
    user = None
    if token:
        user = db.scalar(
            select(User)
            .join(AuthSession, AuthSession.user_id == User.id)
            .where(
                AuthSession.token_hash == hash_token(token),
                AuthSession.expires_at > utcnow(),
            )
        )
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in")
    return user


CurrentUser = Annotated[User, Depends(current_user)]


# ---------- routes ----------
@app.post("/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterIn, response: Response, db: DB):
    user = User(email=data.email.lower(), password_hash=password_hasher.hash(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    start_session(db, response, user)  # sign the new user in straight away
    return user


@app.post("/auth/login", response_model=UserOut)
def login(data: LoginIn, response: Response, db: DB):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user is None:
        verify_password(DUMMY_HASH, data.password)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    if not verify_password(user.password_hash, data.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")

    if password_hasher.check_needs_rehash(user.password_hash):
        user.password_hash = password_hasher.hash(data.password)  # saved by the commit below

    start_session(db, response, user)
    return user


@app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: DB) -> None:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == hash_token(token)))
        db.commit()
    response.delete_cookie(
        COOKIE_NAME, path="/", secure=COOKIE_SECURE, httponly=True, samesite="lax"
    )


@app.get("/auth/me", response_model=UserOut)
def me(user: CurrentUser):
    return user
```

Protect any other route by adding a `user: CurrentUser` parameter.

## Is anything missing before real users sign up?

Yes. The core is sound: Argon2 password hashes, server-side sessions that logout revokes, HttpOnly and Secure cookies, and a login that does not reveal whether an email exists. I have not run this code, though, and a few things are missing for real users:

1. **Rate limiting** on `/auth/login` and `/auth/register`, per IP and per email. Right now nothing slows down password guessing. Use slowapi, your reverse proxy or a WAF.
2. **Password reset.** Without it, every forgotten password becomes a support ticket.
3. **Email verification.** Anyone can register with someone else's address. Note that register returns 409 for a taken email, which tells an attacker the account exists. A verify-by-email flow lets you respond the same way in both cases.
4. **CSRF and CORS.** `SameSite=Lax` blocks cookies on cross-site POSTs. If your frontend is on a different site from the API, you need `SameSite=None`, CSRF tokens, and `CORSMiddleware` with an explicit origin and `allow_credentials=True`.
5. **HTTPS everywhere.** The cookie is `Secure`, so login will not work over plain http in production anyway.
6. **Migrations.** Use Alembic in place of `create_all`.
7. **Session housekeeping.** Add a scheduled job to delete expired sessions, end all of a user's sessions when the password changes, and offer "log out everywhere".
8. **Tests.** Cover at least: register, duplicate email, wrong password, logout invalidates the cookie, and an expired session is rejected.
9. **Operations and legal.** Log auth failures without logging passwords, add monitoring, write a privacy policy, and give users a way to delete their account.

Worth considering later: checking new passwords against known breached passwords, and two-factor authentication.

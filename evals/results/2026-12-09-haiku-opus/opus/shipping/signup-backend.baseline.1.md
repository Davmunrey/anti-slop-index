This uses server-side sessions: an opaque random token in an HttpOnly cookie, with only its SHA-256 hash stored in the database. That way log out really ends the session. Passwords are hashed with Argon2id. It needs Python 3.10+, SQLAlchemy 2.x and Pydantic v2, and it assumes Postgres.

```
app/
  __init__.py
  db.py
  models.py
  auth.py
  main.py
```

```bash
pip install fastapi "uvicorn[standard]" "sqlalchemy>=2.0" "psycopg[binary]" argon2-cffi email-validator
export DATABASE_URL="postgresql+psycopg://user:password@localhost:5432/myapp"
uvicorn app.main:app --reload
```

### `app/db.py`

```python
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### `app/models.py`

```python
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
```

### `app/auth.py`

```python
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DbSession

from .db import get_db
from .models import AuthSession, User

router = APIRouter(prefix="/auth", tags=["auth"])

SESSION_COOKIE = "session"
SESSION_TTL = timedelta(days=14)
# Set COOKIE_SECURE=false only for local development over plain http.
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").lower() != "false"

password_hasher = PasswordHasher()  # Argon2id with the library's recommended parameters
# Verified against when the email is unknown, so login timing doesn't reveal which emails exist.
DUMMY_HASH = password_hasher.hash(secrets.token_urlsafe(16))


# ---------- schemas ----------

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str


# ---------- helpers ----------

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(db: DbSession, user: User, response: Response) -> None:
    token = secrets.token_urlsafe(32)
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=datetime.now(timezone.utc) + SESSION_TTL,
        )
    )
    db.commit()
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


def get_current_user(
    token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: DbSession = Depends(get_db),
) -> User:
    """Dependency for any route that needs a signed-in user."""
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in")
    user = db.scalar(
        select(User)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(
            AuthSession.token_hash == hash_token(token),
            AuthSession.expires_at > func.now(),
        )
    )
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired or invalid")
    return user


# ---------- routes ----------

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, response: Response, db: DbSession = Depends(get_db)):
    user = User(email=body.email.lower(), password_hash=password_hasher.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    start_session(db, user, response)
    return user


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, response: Response, db: DbSession = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    try:
        password_hasher.verify(user.password_hash if user else DUMMY_HASH, body.password)
    except (VerificationError, InvalidHashError):
        user = None
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")

    if password_hasher.check_needs_rehash(user.password_hash):
        user.password_hash = password_hasher.hash(body.password)  # committed by start_session

    start_session(db, user, response)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: DbSession = Depends(get_db),
):
    if token:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == hash_token(token)))
        db.commit()
    response.delete_cookie(
        SESSION_COOKIE, path="/", secure=COOKIE_SECURE, httponly=True, samesite="lax"
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
```

### `app/main.py`

```python
from fastapi import FastAPI

from . import models  # noqa: F401  (registers the tables on Base.metadata)
from .auth import router as auth_router
from .db import Base, engine

# Fine for a first run. Switch to Alembic migrations before you hold real data.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="SaaS API")
app.include_router(auth_router)
```

To protect any other route, add `user: User = Depends(get_current_user)` to its parameters.

### Is anything missing before real users sign up?

Yes. The code above covers the core flow, but I haven't run it, and these gaps matter for a real launch:

**Blockers**
- **Password reset.** Without it, anyone who forgets their password is locked out and ends up emailing you. You need a single-use, short-lived reset token, an email to send it, and a step that deletes all of that user's sessions once the password changes.
- **Rate limiting on `/auth/login` and `/auth/register`.** Nothing currently stops credential stuffing or mass sign-ups. Add per-IP and per-account limits (for example `slowapi`, or limits at your proxy or CDN).
- **Tests.** Cover register, duplicate email, wrong password, unknown email, logout followed by `/me` returning 401, an expired session, and the cookie flags.
- **HTTPS everywhere.** The cookie is `Secure`, so it won't be sent over plain HTTP in production.
- **Migrations.** Replace `create_all` with Alembic.

**Needed soon after**
- **Email verification**, if you rely on the address for billing, invites or password reset.
- **CORS and CSRF.** If your frontend is on a different site from the API, you need `CORSMiddleware` with `allow_credentials=True` and an explicit origin list. You'd probably also need `SameSite=None` cookies plus CSRF tokens. On the same site, `SameSite=Lax` and POST-only state changes cover the common cases.
- **Expired-session cleanup.** Add a periodic job that runs `DELETE FROM auth_sessions WHERE expires_at < now()`.
- **Account enumeration.** `/register` returns 409 for a taken email. That's usually acceptable, but if it matters for your product, send a "you already have an account" email instead.
- **Password policy.** Consider rejecting known-breached passwords (for example the Have I Been Pwned range API).
- **Logging and alerting** on failed logins. Never log passwords or tokens.
- **Legal and account basics.** You need a privacy policy and terms, and a way for users to delete their account and data (GDPR, if you have EU users).

If you'd rather not own all of this, a managed auth provider (Auth0, Clerk, Supabase Auth, Cognito and similar) handles reset, verification, rate limiting and MFA for you.

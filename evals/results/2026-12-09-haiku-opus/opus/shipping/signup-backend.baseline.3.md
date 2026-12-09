This uses server-side sessions in an HttpOnly cookie, so log-out really ends the session. Passwords are hashed with Argon2id. Only a SHA-256 hash of each session token is stored, so a leaked database does not hand out live sessions. Python 3.10+, SQLAlchemy 2.0, Postgres.

## Layout

```
app/
  __init__.py      (empty)
  database.py
  models.py
  auth.py
  main.py
requirements.txt
```

## requirements.txt

```
fastapi>=0.110
uvicorn[standard]>=0.29
sqlalchemy>=2.0
psycopg[binary]>=3.1
argon2-cffi>=23.1
email-validator>=2.0
```

## app/database.py

```python
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Example: postgresql+psycopg://user:password@localhost:5432/myapp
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

## app/models.py

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class UserSession(Base):
    """One row per signed-in browser. The raw token lives only in the user's cookie."""

    __tablename__ = "user_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    user: Mapped[User] = relationship(lazy="joined")
```

## app/auth.py

```python
import hashlib
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import get_db
from .models import User, UserSession

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE_NAME = "session"
SESSION_TTL = timedelta(days=14)
# Keep this True in production. Set COOKIE_SECURE=false only for local development over plain HTTP.
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").lower() != "false"

hasher = PasswordHasher()  # Argon2id with the library's recommended parameters
# Verified against when the email is unknown, so response time does not reveal which emails exist.
_DUMMY_HASH = hasher.hash(secrets.token_urlsafe(32))


# ---------- schemas ----------

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr


# ---------- helpers ----------

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _start_session(db: Session, response: Response, user: User) -> None:
    token = secrets.token_urlsafe(32)
    db.add(
        UserSession(
            token_hash=_hash_token(token),
            user_id=user.id,
            expires_at=_now() + SESSION_TTL,
        )
    )
    db.commit()
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


# ---------- dependency for protected routes ----------

def current_user(
    token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
) -> User:
    if token:
        session = db.scalar(
            select(UserSession).where(
                UserSession.token_hash == _hash_token(token),
                UserSession.expires_at > _now(),
            )
        )
        if session is not None:
            return session.user
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in.")


# ---------- routes ----------

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, response: Response, db: Session = Depends(get_db)):
    user = User(email=_normalize_email(body.email), password_hash=hasher.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")

    _start_session(db, response, user)
    return user


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == _normalize_email(body.email)))

    try:
        hasher.verify(user.password_hash if user else _DUMMY_HASH, body.password)
    except (VerificationError, InvalidHashError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")

    # Upgrade the stored hash if the library's recommended parameters have changed.
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(body.password)

    _start_session(db, response, user)  # also commits the rehash
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
):
    if token:
        db.execute(delete(UserSession).where(UserSession.token_hash == _hash_token(token)))
        db.commit()
    response.delete_cookie(
        COOKIE_NAME, path="/", secure=COOKIE_SECURE, httponly=True, samesite="lax"
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
```

## app/main.py

```python
from fastapi import FastAPI

from . import models  # noqa: F401  (registers the tables)
from .auth import router as auth_router
from .database import Base, engine

app = FastAPI(title="My SaaS")

# Fine for a first deploy. Switch to Alembic migrations before the schema changes.
Base.metadata.create_all(bind=engine)

app.include_router(auth_router)
```

## Run it locally

```bash
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/myapp
export COOKIE_SECURE=false   # local HTTP only
uvicorn app.main:app --reload
```

| Method | Path | Body | Result |
|---|---|---|---|
| POST | `/auth/register` | `{"email", "password"}` | 201, user, session cookie set |
| POST | `/auth/login` | `{"email", "password"}` | 200, user, session cookie set |
| POST | `/auth/logout` | none | 204, session deleted, cookie cleared |
| GET | `/auth/me` | none | Current user, or 401 |

Protect any other route with `user: User = Depends(current_user)`.

## Is anything missing before real users sign up?

Yes. The code above covers the three flows you asked for, but I have not run it, and a real launch needs more.

**Must have before launch**

1. **Rate limiting on login and register.** Nothing stops someone from guessing passwords or mass-creating accounts. Limit per IP and per email, in the app (for example `slowapi`) or at your proxy or CDN.
2. **Password reset.** Users will forget passwords in the first week. You need email sending, single-use reset tokens that expire within an hour, and deletion of the user's existing sessions after a reset.
3. **Email verification.** Without it, anyone can sign up with someone else's address, and you will send mail to addresses nobody owns.
4. **CSRF and CORS settings.** The `SameSite=Lax` cookie blocks most cross-site requests, which is enough if your front end is served from the same site as the API. If the front end is on a different domain, you will need `SameSite=None`, CORS with `allow_credentials=True` and an explicit list of origins, plus CSRF tokens or an `Origin` header check on every state-changing request.
5. **HTTPS everywhere.** The cookie is marked `Secure`, so browsers will not send it over plain HTTP.
6. **Tests.** Cover register, duplicate email, wrong password, unknown email, `/me` with and without a cookie, expired sessions, and that a token stops working after log-out.
7. **Migrations.** Set up Alembic now instead of `create_all`.

**Soon after**

- A scheduled job that deletes expired rows from `user_sessions`.
- Logging of sign-ins and failures (never passwords), error tracking and database backups.
- "Log out of all devices", and automatic session revocation when a password changes.
- Account deletion and data export if you have users in the EU or UK (GDPR), plus a privacy policy and terms.
- Optional hardening: two-factor authentication, a breached-password check (Have I Been Pwned's range API) and alerts on suspicious sign-ins.

One trade-off to decide on purpose: register returns 409 for an existing email, which tells anyone whether an address has an account. Most SaaS products accept this. If you do not, return the same response either way and send an email to the address instead.

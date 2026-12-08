This uses server-side sessions: the login sets an opaque random token in an HttpOnly cookie, and the database stores only its hash. That makes logout real, because deleting the session row ends it.

Install: `pip install fastapi uvicorn sqlalchemy bcrypt "pydantic[email]"`

```python
# main.py
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./app.db")
SESSION_COOKIE = "session"
SESSION_TTL = timedelta(days=7)
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true") == "true"  # set false for local http

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuthSession(Base):
    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- helpers ----------
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt(12)).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode()[:72], hashed.encode())
    except ValueError:
        return False


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# A real hash to compare against when the email is unknown, so timing doesn't reveal which emails exist.
DUMMY_HASH = hash_password("not-a-real-password")


def create_session(db: Session, user: User, response: Response) -> None:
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
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    sess = db.scalar(select(AuthSession).where(AuthSession.token_hash == hash_token(token)))
    if not sess:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    expires = sess.expires_at
    if expires.tzinfo is None:  # SQLite returns naive datetimes
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < utcnow():
        db.delete(sess)
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired")
    user = db.get(User, sess.user_id)
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    return user


# ---------- schemas ----------
class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    id: int
    email: str


# ---------- app ----------
app = FastAPI()


@app.post("/auth/register", response_model=UserOut, status_code=201)
def register(data: Credentials, response: Response, db: Session = Depends(get_db)):
    user = User(email=data.email.lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    db.refresh(user)
    create_session(db, user, response)
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/login", response_model=UserOut)
def login(data: Credentials, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    valid = verify_password(data.password, user.password_hash if user else DUMMY_HASH)
    if not user or not valid:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    create_session(db, user, response)
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        sess = db.scalar(select(AuthSession).where(AuthSession.token_hash == hash_token(token)))
        if sess:
            db.delete(sess)
            db.commit()
    response.delete_cookie(SESSION_COOKIE, path="/")


@app.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return UserOut(id=user.id, email=user.email)
```

Run it with `COOKIE_SECURE=false uvicorn main:app --reload` locally. Protect other routes with `user: User = Depends(current_user)`.

## What is missing before real users sign up

Must have:

- **Rate limiting and lockout** on `/auth/login` and `/auth/register` (for example `slowapi`, or limits at your proxy). Right now nothing slows credential stuffing.
- **CSRF protection.** The cookie is `SameSite=Lax`, which blocks most cross-site POSTs, but if your frontend runs on a different site or you use cross-origin requests, add a CSRF token or an origin check, and configure CORS carefully (no wildcard with credentials).
- **Password reset.** Without it, every forgotten password becomes a support ticket or a lost customer. This needs email sending, single-use expiring tokens, and invalidating existing sessions after a reset.
- **Email verification.** Right now anyone can register with someone else's address.
- **Migrations.** Replace `create_all` with Alembic.
- **HTTPS everywhere**, with `COOKIE_SECURE=true` in production, and a real Postgres `DATABASE_URL`.
- **Cleanup of expired sessions** (a scheduled job), and "log out everywhere" / session revocation on password change.
- **Account enumeration.** Login is uniform, but registration returns 409 for an existing email. If that matters, send a "you already have an account" email instead.
- **Tests** for the happy paths and for expired and tampered sessions.

Worth adding soon: password strength checks (for example a breached-password check), audit logging of auth events, 2FA, and account deletion for privacy compliance.

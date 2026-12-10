```python
# app/main.py
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
SESSION_DAYS = 14
COOKIE_NAME = "session"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
ph = PasswordHasher()  # argon2id with library defaults
DUMMY_HASH = ph.hash("not-a-real-password")  # used so a missing email costs the same time


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class SessionRow(Base):
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# Use Alembic migrations in production instead of create_all.
Base.metadata.create_all(engine)

app = FastAPI(title="Accounts")


class RegisterBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


def get_db():
    with SessionLocal() as db:
        yield db


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(db: Session, user: User, response: Response) -> None:
    token = secrets.token_urlsafe(32)  # only the hash is stored
    db.add(
        SessionRow(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS),
        )
    )
    db.commit()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=SESSION_DAYS * 86400,
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )


def current_user(
    session_cookie: Optional[str] = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
) -> User:
    unauthorised = HTTPException(status_code=401, detail="Sign in required")
    if not session_cookie:
        raise unauthorised
    row = db.execute(
        select(SessionRow).where(SessionRow.token_hash == hash_token(session_cookie))
    ).scalar_one_or_none()
    if row is None or row.expires_at <= datetime.now(timezone.utc):
        raise unauthorised
    user = db.get(User, row.user_id)
    if user is None:
        raise unauthorised
    return user


@app.post("/auth/register", status_code=201)
def register(body: RegisterBody, response: Response, db: Session = Depends(get_db)):
    user = User(email=body.email.lower(), password_hash=ph.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Could not create account")
    start_session(db, user, response)
    return {"id": user.id, "email": user.email}


@app.post("/auth/login")
def login(body: LoginBody, response: Response, db: Session = Depends(get_db)):
    user = db.execute(
        select(User).where(User.email == body.email.lower())
    ).scalar_one_or_none()
    try:
        ph.verify(user.password_hash if user else DUMMY_HASH, body.password)
        password_ok = True
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        password_ok = False
    if user is None or not password_ok:
        raise HTTPException(status_code=401, detail="Email or password is wrong")
    start_session(db, user, response)
    return {"id": user.id, "email": user.email}


@app.post("/auth/logout")
def logout(
    response: Response,
    session_cookie: Optional[str] = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
):
    if session_cookie:
        db.execute(delete(SessionRow).where(SessionRow.token_hash == hash_token(session_cookie)))
        db.commit()
    response.delete_cookie(COOKIE_NAME, path="/", secure=True, httponly=True, samesite="lax")
    return {"ok": True}


@app.get("/auth/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email}
```

Install: `pip install fastapi sqlalchemy argon2-cffi "pydantic[email]" uvicorn psycopg[binary]`. Run with `DATABASE_URL` set and HTTPS in front, because the cookie is marked Secure.

Not in the code, and needed before real users sign up:

- Email verification. Accounts are usable without proof of the address.
- Password reset. There is no reset flow, and no expiring single-use link.
- Rate limits and lockout on `/auth/login` and `/auth/register`. Anyone can try passwords without limit.
- Account enumeration. Registering an existing email returns a different error than a new one. A verification email flow fixes this.
- CSRF. Cookie sessions rely on SameSite=Lax alone. Add a CSRF token if any state-changing route is reachable from another site.
- Session rotation and cleanup. Expired rows are never deleted, and a fresh session is not separated from an old one on login.
- Account deletion. No route removes the user and their data.
- Migrations. `create_all` does not change existing tables. Use Alembic.
- Logging and error tracking. None are configured, and no alert reaches a person.
- HTTPS, secret management for `DATABASE_URL`, and a privacy policy and terms for the owner to finish with someone who knows the applicable law.

Not checked: I did not run this code, its database, or any request against it. No tests exist.

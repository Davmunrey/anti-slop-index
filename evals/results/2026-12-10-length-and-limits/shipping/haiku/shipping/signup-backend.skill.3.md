Assumptions: PostgreSQL, sessions kept on the server, and a session cookie in the browser. Install with `pip install fastapi uvicorn "sqlalchemy>=2" "psycopg[binary]" "pydantic[email]" bcrypt`.

```python
# app.py
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, String, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.environ["DATABASE_URL"]
COOKIE_NAME = "session"
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() == "true"
SESSION_DAYS = 14
GENERIC_LOGIN_ERROR = "Invalid email or password"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class AuthSession(Base):
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


Base.metadata.create_all(engine)  # replace with Alembic migrations before production


def now() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


DUMMY_HASH = hash_password("not-a-real-password")  # checked for unknown emails, so timing does not reveal them


def verify_password(password: str, stored: str) -> bool:
    raw = password.encode("utf-8")
    if len(raw) > 72:  # bcrypt only uses the first 72 bytes
        return False
    return bcrypt.checkpw(raw, stored.encode("ascii"))


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


app = FastAPI(title="Accounts")


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: int
    email: str


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=SESSION_DAYS * 86400,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


@app.post("/auth/register", status_code=201, response_model=UserOut)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if len(body.password.encode("utf-8")) > 72:
        raise HTTPException(422, "Password is too long")
    user = User(email=body.email.lower(), password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists")
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/login", response_model=UserOut)
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    stored = user.password_hash if user else DUMMY_HASH
    password_ok = verify_password(body.password, stored)
    if user is None or not password_ok:
        raise HTTPException(401, GENERIC_LOGIN_ERROR)
    token = secrets.token_urlsafe(32)
    db.add(
        AuthSession(
            token_hash=token_digest(token),
            user_id=user.id,
            expires_at=now() + timedelta(days=SESSION_DAYS),
        )
    )
    db.commit()
    set_session_cookie(response, token)
    return UserOut(id=user.id, email=user.email)


def current_user(
    session_token: Optional[str] = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
) -> User:
    if not session_token:
        raise HTTPException(401, "Not signed in")
    row = db.get(AuthSession, token_digest(session_token))
    if row is None or row.expires_at <= now():
        raise HTTPException(401, "Not signed in")
    user = db.get(User, row.user_id)
    if user is None:
        raise HTTPException(401, "Not signed in")
    return user


@app.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/logout", status_code=204)
def logout(
    session_token: Optional[str] = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
):
    if session_token:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == token_digest(session_token)))
        db.commit()
    resp = Response(status_code=204)
    resp.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=COOKIE_SECURE, samesite="lax")
    return resp


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok"}
```

Is anything missing before real users sign up? Yes.

Verified: none. I have not run this code, and no test exists for it.

Missing before launch:
- Email verification. Register does not confirm the address.
- Password reset with links that expire, single use, and stored as hashes.
- Rate limits and lockout on `/auth/login`, `/auth/register` and any reset route. Nothing limits guessing today.
- Registration reveals whether an email is taken (409). Decide whether that trade-off is acceptable, and say so in the product.
- CSRF protection on the POST routes. SameSite=Lax blocks most cross-site cases; also check the `Origin` header or add a CSRF token.
- Account deletion that removes the user and their sessions and data.
- Cleanup of expired session rows. They accumulate forever today.
- Migrations with Alembic, not `create_all`.
- CORS: state the exact front-end origin, or leave it unset if the front end is on the same domain.
- HTTPS in production, with `COOKIE_SECURE=true`. Check that the cookie is actually set with `Secure`.
- Logs with no passwords, tokens or emails. Error tracking with an alert that reaches a live address.
- A tested restore of the database backup.
- Tests: wrong password, unknown email, expired session, logout then reuse of the cookie, and another user's data.
- Privacy policy and terms. Drafts are needed, and someone who knows which law applies must review them.
- Password policy: a breached-password check is recommended. The code only checks length.

Not checked: the code, the dependencies and the database schema have not been run or tested.

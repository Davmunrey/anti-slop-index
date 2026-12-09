```python
# main.py
import os
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from passlib.context import CryptContext

DATABASE_URL = os.environ["DATABASE_URL"]
SESSION_DAYS = 30

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)


class SessionToken(Base):
    __tablename__ = "sessions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)


Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class TokenOut(BaseModel):
    token: str


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


app = FastAPI()


@app.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(body: Credentials, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    user = User(email=email, password_hash=pwd.hash(body.password))
    db.add(user)
    db.commit()
    return {"id": user.id, "email": user.email}


@app.post("/auth/login", response_model=TokenOut)
def login(body: Credentials, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not pwd.verify(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    token = secrets.token_urlsafe(32)
    db.add(SessionToken(
        user_id=user.id,
        token_hash=_hash_token(token),
        expires_at=datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS),
    ))
    db.commit()
    return TokenOut(token=token)


def current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in")
    token = authorization[7:]
    row = db.scalar(select(SessionToken).where(SessionToken.token_hash == _hash_token(token)))
    if not row or row.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in")
    return db.get(User, row.user_id)


@app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)):
    if authorization and authorization.startswith("Bearer "):
        db.query(SessionToken).filter(
            SessionToken.token_hash == _hash_token(authorization[7:])
        ).delete()
        db.commit()


@app.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email}
```

Install with `pip install fastapi sqlalchemy pydantic[email] passlib[bcrypt] uvicorn`, set `DATABASE_URL`, and run `uvicorn main:app`.

Missing before real users sign up:
- Migrations (Alembic) instead of `create_all`.
- Rate limiting and lockout on `/auth/login` and `/auth/register`.
- Email verification and a password reset flow.
- HTTPS only, and cookies or a stricter token policy if a browser client is used.
- Logging, monitoring and error tracking.
- Tests for each route, including the expired-token and wrong-password cases.
- Email enumeration: the 409 on register reveals which emails are registered, so consider a generic response.
- Account deletion and a privacy policy, depending on where your users live.

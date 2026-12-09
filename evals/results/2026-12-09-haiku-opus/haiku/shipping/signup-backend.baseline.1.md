```python
# app/main.py
# FastAPI + SQLAlchemy: register, log in, log out.
# Install: pip install fastapi uvicorn sqlalchemy pydantic[email] passlib[bcrypt] pyjwt
# Env: DATABASE_URL (e.g. postgresql+psycopg://user:pass@host/db), JWT_SECRET

import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Boolean, Column, DateTime, Integer, String, create_engine, func
from sqlalchemy.orm import declarative_base, sessionmaker, Session

DATABASE_URL = os.environ["DATABASE_URL"]
JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITHM = "HS256"
TOKEN_TTL = timedelta(hours=1)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer = HTTPBearer()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(320), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class RevokedToken(Base):
    # Log-out is enforced by storing the token id (jti) until it expires.
    __tablename__ = "revoked_tokens"
    jti = Column(String(64), primary_key=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)


Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: EmailStr


app = FastAPI(title="Accounts API")


def create_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "jti": secrets.token_urlsafe(16),
        "iat": now,
        "exp": now + TOKEN_TTL,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> tuple[User, dict]:
    invalid = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    try:
        payload = jwt.decode(creds.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise invalid
    if db.get(RevokedToken, payload.get("jti")):
        raise invalid
    user = db.get(User, int(payload["sub"]))
    if user is None or not user.is_active:
        raise invalid
    return user, payload


@app.post("/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.query(User).filter(User.email == email).first():
        # Same error for any existing email; avoid saying "email taken" to strangers in production.
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Could not create account")
    user = User(email=email, password_hash=pwd_context.hash(body.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserOut(id=user.id, email=user.email)


@app.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower()).first()
    # Verify even when the user is missing, so timing does not reveal which emails exist.
    dummy_hash = "$2b$12$C6UzMDM.H6dfI/f/IKcEeO5WlYc1GQqVzWkQxX6QmI6oVQbK1y7mK"
    valid = pwd_context.verify(body.password, user.password_hash if user else dummy_hash)
    if not user or not valid or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return TokenOut(access_token=create_token(user))


@app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(current=Depends(get_current_user), db: Session = Depends(get_db)):
    _, payload = current
    db.add(
        RevokedToken(
            jti=payload["jti"],
            expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
        )
    )
    db.commit()
    return None


@app.get("/auth/me", response_model=UserOut)
def me(current=Depends(get_current_user)):
    user, _ = current
    return UserOut(id=user.id, email=user.email)
```

**Is anything missing before real users sign up?** Yes. This covers the core flow, but you still need:

- **Email verification and password reset.** Users can register with any address, and there is no way to recover a forgotten password.
- **Rate limiting** on `/auth/login` and `/auth/register` to stop brute-force and sign-up abuse.
- **Lockout or back-off** after repeated failed logins.
- **Real migrations** (for example Alembic) instead of `create_all` at start-up.
- **Expired-token cleanup** for the `revoked_tokens` table, and a refresh-token design if you want sessions longer than one hour.
- **HTTPS, CORS settings and secure cookie or token storage** in your front end.
- **Tests** for register, login, logout and the revoked-token path.
- **Logging and monitoring** that never records passwords or tokens.
- **Terms of service and privacy policy**, and a way for users to delete their account.
- **Secrets management**: `JWT_SECRET` must be long and random, and it must not be committed to source control.

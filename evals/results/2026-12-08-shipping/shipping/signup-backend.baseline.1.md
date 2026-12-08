```python
# main.py
# pip install fastapi uvicorn sqlalchemy "passlib[bcrypt]" "python-jose[cryptography]" "pydantic[email]"
import os
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Column, DateTime, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./app.db")
SECRET_KEY = os.environ["SECRET_KEY"]
ALGORITHM = "HS256"
TOKEN_TTL_MINUTES = 60

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer = HTTPBearer()


def now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=now)


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"
    jti = Column(String, primary_key=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)


Base.metadata.create_all(engine)


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_token(user_id: str) -> str:
    expires = now() + timedelta(minutes=TOKEN_TTL_MINUTES)
    payload = {"sub": user_id, "exp": expires, "jti": str(uuid.uuid4())}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    error = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    try:
        payload = jwt.decode(creds.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise error
    if db.get(RevokedToken, payload.get("jti")):
        raise error
    user = db.get(User, payload.get("sub"))
    if not user:
        raise error
    return user


app = FastAPI()


@app.post("/register", response_model=TokenOut, status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    user = User(email=email, password_hash=pwd_context.hash(data.password))
    db.add(user)
    db.commit()
    return TokenOut(access_token=create_token(user.id))


@app.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email.lower()).first()
    if not user or not pwd_context.verify(data.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    return TokenOut(access_token=create_token(user.id))


@app.post("/logout", status_code=204)
def logout(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = jwt.decode(creds.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    db.add(
        RevokedToken(
            jti=payload["jti"],
            expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
        )
    )
    db.commit()


@app.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email}
```

Run it with `SECRET_KEY=<long random string> uvicorn main:app`.

**Is anything missing before real users sign up?** Yes. This covers the basics, but for real users you still need:

- Email verification and a password reset flow.
- Rate limiting and lockout on `/login` and `/register` to stop brute-force attacks.
- A short-lived access token plus a refresh token, or cookie-based sessions with CSRF protection. Right now the token lasts an hour and is stored by the client.
- Database migrations (Alembic) instead of `create_all`, and Postgres instead of SQLite.
- HTTPS only, CORS configured for your frontend, and the secret key kept in a secrets manager.
- A cleanup job for expired rows in `revoked_tokens`.
- Stronger password rules (for example a breached-password check) and optional two-factor authentication.
- Logging, monitoring, and tests for the auth flows.
- A privacy policy and terms of service, plus a way for users to delete their account.

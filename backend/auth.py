import os
import secrets
import sqlite3
import jwt

from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from pwdlib import PasswordHash
from database import get_db


router = APIRouter(prefix="/api/auth", tags=["Authentication"])

SECRET_KEY = os.getenv("JWT_SECRET") or secrets.token_hex(32)
ALGORITHM = "HS256"
TOKEN_EXPIRY_HOURS = 24

password_hasher = PasswordHash.recommended()
security = HTTPBearer(auto_error=False)


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


def create_token(user_id):
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + timedelta(
            hours=TOKEN_EXPIRY_HOURS
        )
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if not credentials:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]}
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    conn = get_db()

    try:
        user = conn.execute(
            """
            SELECT id, name, email, role
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if not user:
            raise HTTPException(
                status_code=401,
                detail="User not found"
            )

        return dict(user)

    finally:
        conn.close()


def require_admin(user=Depends(get_current_user)):
    if user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    return user


@router.post("/signup", status_code=201)
def signup(data: SignupRequest):
    conn = get_db()

    try:
        email = data.email.lower().strip()
        name = data.name.strip()

        if len(name) < 2:
            raise HTTPException(
                status_code=422,
                detail="Please enter a valid name"
            )

        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        hashed_password = password_hasher.hash(
            data.password
        )

        cursor = conn.execute(
            """
            INSERT INTO users
            (name, email, password_hash, role)
            VALUES (?, ?, ?, 'fan')
            """,
            (name, email, hashed_password)
        )

        conn.commit()

        user = {
            "id": cursor.lastrowid,
            "name": name,
            "email": email,
            "role": "fan"
        }

        return {
            "token": create_token(user["id"]),
            "user": user
        }

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    finally:
        conn.close()


@router.post("/login")
def login(data: LoginRequest):
    conn = get_db()

    try:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (data.email.lower().strip(),)
        ).fetchone()

        if not user or not password_hasher.verify(
            data.password,
            user["password_hash"]
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        return {
            "token": create_token(user["id"]),
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "role": user["role"]
            }
        }

    finally:
        conn.close()


@router.get("/me")
def get_profile(user=Depends(get_current_user)):
    return user
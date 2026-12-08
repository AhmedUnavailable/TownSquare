from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel

from . import config

TOKEN_TTL = timedelta(days=7)


class TokenUser(BaseModel):
    id: str
    role: str
    name: str


def hash_password(plain: str) -> str:
    # Cost 10 to match bcryptjs in the Express backend; hashes are interchangeable.
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt(rounds=10)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except ValueError:
        return False


def create_token(user_id: str, role: str, name: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {"id": user_id, "role": role, "name": name, "iat": now, "exp": now + TOKEN_TTL}
    return jwt.encode(payload, config.JWT_SECRET, algorithm="HS256")


def current_user(request: Request) -> TokenUser:
    header = request.headers.get("authorization", "")
    parts = header.split(" ")
    token = parts[1] if len(parts) > 1 else ""
    if not token:
        raise HTTPException(401, "No token")
    try:
        payload = jwt.decode(token, config.JWT_SECRET, algorithms=["HS256"])
        return TokenUser(**payload)
    except Exception:
        raise HTTPException(401, "Invalid token")


def servant_only(user: TokenUser = Depends(current_user)) -> TokenUser:
    if user.role != "public_servant":
        raise HTTPException(403, "Forbidden")
    return user

from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ..auth import create_token, hash_password, verify_password
from ..models import User

router = APIRouter(prefix="/api/auth")


class RegisterBody(BaseModel):
    name: Any = None
    email: Any = None
    password: Any = None
    role: Any = None


class LoginBody(BaseModel):
    email: Any = None
    password: Any = None


def _auth_response(user: User) -> dict:
    uid = str(user.id)
    return {
        "token": create_token(uid, user.role, user.name),
        "user": {"id": uid, "name": user.name, "email": user.email, "role": user.role},
    }


@router.post("/register")
async def register(body: RegisterBody):
    if not body.name or not body.email or not body.password:
        raise HTTPException(400, "All fields required")
    try:
        if await User.find_one({"email": str(body.email).lower()}):
            raise HTTPException(409, "Email already registered")
        user = User(
            name=body.name,
            email=body.email,
            password=hash_password(str(body.password)),
            role=body.role or "citizen",
        )
        await user.insert()
        return JSONResponse(_auth_response(user), status_code=201)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(500, "Registration failed")


@router.post("/login")
async def login(body: LoginBody):
    try:
        user = await User.find_one({"email": str(body.email or "").lower()})
        if not user or not verify_password(str(body.password or ""), user.password):
            raise HTTPException(401, "Invalid credentials")
        return _auth_response(user)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(500, "Login failed")

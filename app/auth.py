import time

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer
from pydantic import EmailStr, Field
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.config import settings
from app.db import session
from app.models import User
from app.schemas import Input, Name

router = APIRouter(prefix="/api/v1", tags=["Account"])
hasher = PasswordHasher()


class Credentials(Input):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class Registration(Credentials):
    name: Name = "User"


class Profile(Input):
    name: Name


class UserRead(Profile):
    id: int
    email: str
    role: str


class Refresh(Input):
    refresh_token: str


class Tokens(Refresh):
    access_token: str
    token_type: str = "bearer"


def issue(user):
    def token(kind, seconds):
        return jwt.encode(
            {"sub": str(user.id), "kind": kind, "exp": int(time.time()) + seconds},
            settings.app_secret_key,
            algorithm="HS256",
        )

    return Tokens(
        access_token=token("access", settings.access_token_expire_minutes * 60),
        refresh_token=token("refresh", 604800),
    )


async def verify(db, token, kind):
    try:
        payload = jwt.decode(
            token,
            settings.app_secret_key,
            algorithms=["HS256"],
            options={"require": ["exp", "sub", "kind"]},
        )
        if payload["kind"] == kind:
            user = await db.get(User, int(payload["sub"]))
            if user:
                return user
    except (jwt.InvalidTokenError, ValueError):
        pass
    raise HTTPException(401, "Invalid or expired token")


async def get_current_user(
    auth=Depends(HTTPBearer(auto_error=False)), db=Depends(session)
):
    if not auth:
        raise HTTPException(401, "Sign in required")
    return await verify(db, auth.credentials, "access")


@router.post("/auth/register", status_code=201, response_model=UserRead)
async def register(data: Registration, db=Depends(session)):
    email = data.email.lower()
    if await db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(
        name=data.name,
        email=email,
        password_hash=await run_in_threadpool(hasher.hash, data.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/auth/login")
async def login(data: Credentials, db=Depends(session)) -> Tokens:
    user = await db.scalar(select(User).where(User.email == data.email.lower()))
    if user and user.password_hash:
        try:
            await run_in_threadpool(hasher.verify, user.password_hash, data.password)
            return issue(user)
        except VerificationError:
            pass
    raise HTTPException(401, "Invalid credentials")


@router.post("/auth/refresh")
async def refresh(data: Refresh, db=Depends(session)) -> Tokens:
    return issue(await verify(db, data.refresh_token, "refresh"))


@router.get("/users/me", response_model=UserRead)
async def profile(user=Depends(get_current_user)):
    return user


@router.put("/users/me", response_model=UserRead)
async def rename(data: Profile, user=Depends(get_current_user), db=Depends(session)):
    user.name = data.name
    await db.commit()
    return user

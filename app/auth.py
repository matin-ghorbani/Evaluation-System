from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from itsdangerous import BadSignature, URLSafeSerializer

from app.config import SECRET_KEY, SESSION_COOKIE
from app.db import get_db
from app.models import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
serializer = URLSafeSerializer(SECRET_KEY, salt="contest-auth")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_session_token(user_id: int) -> str:
    return serializer.dumps({"user_id": user_id})


def get_user_id_from_token(token: str) -> int | None:
    try:
        data = serializer.loads(token)
        return int(data["user_id"])
    except (BadSignature, KeyError, TypeError, ValueError):
        return None


def get_current_user(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> User | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    user_id = get_user_id_from_token(token)
    if user_id is None:
        return None
    return db.get(User, user_id)


def require_user(
    user: Annotated[User | None, Depends(get_current_user)],
) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/login"},
        )
    return user


def require_admin(
    user: Annotated[User, Depends(require_user)],
) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="دسترسی مجاز نیست")
    return user

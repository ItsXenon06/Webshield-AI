"""Kiểm tra JWT, phiên và quyền truy cập cho các API dùng chung."""
from dataclasses import dataclass
from datetime import datetime, timezone

import jwt
from fastapi import Depends, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database.connection import get_db
from app.models import BlockedEntity, LoginSession, User

bearer = HTTPBearer(auto_error=False)


class AuthError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code


async def auth_error_handler(request: Request, exc: AuthError):
    return JSONResponse(
        {"error": exc.code, "message": str(exc)},
        status_code=exc.status,
        headers={"WWW-Authenticate": "Bearer"} if exc.status == 401 else None,
    )


@dataclass
class CurrentSession:
    user: User
    session: LoginSession


def current_session(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> CurrentSession:
    denied = AuthError(401, "UNAUTHORIZED", "Vui lòng đăng nhập lại")
    if credentials is None:
        raise denied
    try:
        claims = decode_access_token(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError):
        raise denied from None

    now = datetime.now(timezone.utc)
    # Phiên phải thuộc đúng người dùng trong JWT và còn hiệu lực.
    session = db.scalar(select(LoginSession).where(
        LoginSession.id == claims["sid"],
        LoginSession.user_id == int(claims["sub"]),
        LoginSession.revoked.is_(False),
        LoginSession.expires_at > now,
    ))
    if session is None:
        raise denied
    user = db.get(User, session.user_id)
    if user is None:
        raise denied

    ip = request.client.host if request.client else "unknown"
    blocked = db.scalar(select(BlockedEntity.id).where(
        BlockedEntity.expires_at > now,
        or_(
            and_(BlockedEntity.target_type == "user", BlockedEntity.target == user.username),
            and_(BlockedEntity.target_type == "ip", BlockedEntity.target == ip),
        ),
    ).limit(1))
    if not user.is_active or blocked is not None:
        raise AuthError(403, "BLOCKED", "Tài khoản hoặc IP đang bị chặn")

    session.last_active = now
    db.commit()
    return CurrentSession(user, session)


def require_student(current: CurrentSession = Depends(current_session)) -> User:
    if current.user.role != "student":
        raise AuthError(403, "FORBIDDEN", "Chỉ dành cho sinh viên")
    return current.user


def require_admin(current: CurrentSession = Depends(current_session)) -> User:
    if current.user.role != "admin":
        raise AuthError(403, "FORBIDDEN", "Chỉ dành cho quản trị viên")
    return current.user

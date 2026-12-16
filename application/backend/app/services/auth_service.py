from datetime import datetime, timedelta, timezone
from secrets import token_hex

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models import BlockedEntity, LoginHistory, LoginSession, User
from app.schemas.auth import LoginRequest, LoginResponse, UserResponse


# Vẫn chạy Argon2 nếu username không tồn tại.
DUMMY_HASH = hash_password(token_hex(32))


class LoginDenied(Exception):
    def __init__(self, blocked: bool):
        self.blocked = blocked


def login(db: Session, data: LoginRequest, ip: str, user_agent: str) -> LoginResponse:
    user = db.scalar(select(User).where(User.username == data.username))
    valid = verify_password(
        data.password.get_secret_value(), user.password_hash if user else DUMMY_HASH
    )
    now = datetime.now(timezone.utc)
    block_id = db.scalar(select(BlockedEntity.id).where(
        BlockedEntity.expires_at > now,
        or_(
            and_(BlockedEntity.target_type == "ip", BlockedEntity.target == ip),
            and_(BlockedEntity.target_type == "user", BlockedEntity.target == data.username),
        ),
    ).limit(1))
    blocked = block_id is not None or bool(user and valid and not user.is_active)
    success = bool(user and valid and not blocked)

    ua = user_agent.replace("\x00", "")[:512]
    browser = next((b for b in ("Edg", "Firefox", "Chrome", "Safari") if b in ua), "Other")
    os_name = next((s for s in ("Windows", "Android", "iPhone", "Mac", "Linux") if s in ua), "Other")
    device = dict(ip=ip, user_agent=ua, browser=browser, os=os_name)
    # User-Agent chỉ là dấu hiệu gần đúng, không định danh chắc chắn thiết bị.
    new_device = False
    if success and ua:
        previous = db.scalar(select(LoginHistory.id).where(
            LoginHistory.user_id == user.id,
            LoginHistory.success.is_(True),
            LoginHistory.user_agent == ua,
        ).limit(1))
        new_device = previous is None

    db.add(LoginHistory(
        user_id=user.id if user else None, username=data.username, time=now,
        success=success, is_new_device=new_device, **device
    ))
    if not success:
        db.commit()  # Lưu lần thất bại trước khi trả lỗi.
        raise LoginDenied(blocked)

    lifetime = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    session = LoginSession(
        user_id=user.id, created_at=now, last_active=now, expires_at=now+lifetime, **device
    )
    db.add(session)
    db.flush()  # Lấy ID phiên để đưa vào JWT.
    result = LoginResponse(
        access_token=create_access_token(user.id, session.id),
        expires_in=int(lifetime.total_seconds()),
        session_id=session.id,
        user=UserResponse.model_validate(user),
    )
    db.commit()
    return result

from datetime import datetime, timedelta, timezone

import jwt

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import settings


ALGORITHM = "HS256"

hasher = PasswordHasher()


# 1. Băm mật khẩu
def hash_password(password: str) -> str:
    return hasher.hash(password)


# 2. Xác minh mật khẩu
def verify_password(password: str, password_hash: str) -> bool:
    try:
        return hasher.verify(password_hash, password)

    except VerifyMismatchError:
        return False


# 3. Tạo JWT Access Token
def create_access_token(user_id: int, session_id: int) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "sid": session_id,
        "iat": now,
        "exp": now + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY.get_secret_value(),
        algorithm=ALGORITHM
    )


# 4. Giải mã và xác minh JWT
def decode_access_token(token: str) -> dict:
    claims = jwt.decode(
        token,
        settings.SECRET_KEY.get_secret_value(),
        algorithms=[ALGORITHM],
        options={
            "require": ["sub", "sid", "iat", "exp"]
        }
    )

    if (
        not claims["sub"].isascii()
        or not claims["sub"].isdigit()
        or int(claims["sub"]) < 1
    ):
        raise jwt.InvalidTokenError("Invalid user ID")

    if type(claims["sid"]) is not int or claims["sid"] < 1:
        raise jwt.InvalidTokenError("Invalid session ID")

    return claims
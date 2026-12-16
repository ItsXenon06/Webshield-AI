from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentSession, current_session
from app.database.connection import get_db
from app.schemas.auth import LoginRequest, LoginResponse, UserResponse
from app.services.auth_service import LoginDenied, login

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse)
def login_endpoint(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    # Khi dev trực tiếp, lấy IP của kết nối, không tin trực tiếp header từ client.
    ip = request.client.host if request.client else "unknown"
    try:
        return login(db, data, ip, request.headers.get("user-agent", ""))
    except LoginDenied as exc:
        if exc.blocked:
            return JSONResponse(
                {"error": "BLOCKED", "message": "Tài khoản hoặc IP đang bị chặn"}, 403
            )
        return JSONResponse(
            {"error": "UNAUTHORIZED", "message": "Sai tài khoản hoặc mật khẩu"}, 401
        )


@router.get("/me", response_model=UserResponse)
def me(current: CurrentSession = Depends(current_session)):
    return current.user


@router.post("/logout")
def logout(
    current: CurrentSession = Depends(current_session),
    db: Session = Depends(get_db),
):
    current.session.revoked = True
    db.commit()
    return {"message": "ok"}

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.dependencies import AuthError, auth_error_handler
from app.database.connection import engine, Base
from app.api.auth import router as auth_router
from app.api.courses import router as courses_router
from app.api.registrations import router as registrations_router

from app.api.events import router as events_router
from app.api.me import router as me_router
from app.api.admin import router as admin_router

import app.models


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    print("Database initialized successfully!")

    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(
    title="WebShield AI",
    description="Hệ thống bảo vệ cổng đăng ký học phần",
    version="0.2.0",
    docs_url="/api/docs" if settings.ENABLE_DOCS else None,
    openapi_url="/api/openapi.json" if settings.ENABLE_DOCS else None,
    redoc_url=None,
    swagger_ui_oauth2_redirect_url=None,
    lifespan=lifespan
)


# Đăng ký Authentication Router
app.add_exception_handler(AuthError, auth_error_handler)
app.include_router(auth_router)
app.include_router(courses_router)
app.include_router(registrations_router)
app.include_router(events_router)
app.include_router(me_router)
app.include_router(admin_router)


# Xử lý lỗi dữ liệu đầu vào
@app.exception_handler(RequestValidationError)
async def invalid_request(
    request: Request,
    exc: RequestValidationError
):
    return JSONResponse(
        {
            "error": "BAD_REQUEST",
            "message": "Dữ liệu không hợp lệ"
        },
        status_code=400
    )


# Health Check
@app.get("/api/health", tags=["System"])
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {"status": "ok"}

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )
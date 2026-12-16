from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.dependencies import AuthError, CurrentSession, current_session, require_student
from app.database.connection import get_db
from app.models import Alert, LoginHistory, LoginSession, User
from app.schemas.me import Alerts, HistoryPage, Sessions, Success


router = APIRouter(
    prefix="/api/me",
    tags=["Student Security Center"],
    dependencies=[Depends(require_student)],
)

Database = Annotated[Session, Depends(get_db)]
Student = Annotated[User, Depends(require_student)]
RecordId = Annotated[int, Path(gt=0, le=2147483647)]


@router.get("/login-history", response_model=HistoryPage)
def login_history(
    student: Student,
    db: Database,
    page: int = Query(1, ge=1, le=1000000),
    page_size: int = Query(20, ge=1, le=100),
):
    owned = LoginHistory.user_id == student.id
    total = db.scalar(select(func.count()).select_from(LoginHistory).where(owned))
    items = db.scalars(
        select(LoginHistory).where(owned)
        .order_by(LoginHistory.time.desc(), LoginHistory.id.desc())
        .offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {"items": items, "page": page, "page_size": page_size, "total": total}


@router.get("/sessions", response_model=Sessions)
def list_sessions(db: Database, current: CurrentSession = Depends(current_session)):
    rows = db.execute(
        select(
            LoginSession.id, LoginSession.ip, LoginSession.browser, LoginSession.os,
            LoginSession.created_at, LoginSession.last_active,
            (LoginSession.id == current.session.id).label("is_current"),
        ).where(
            LoginSession.user_id == current.user.id,
            LoginSession.revoked.is_(False),
            LoginSession.expires_at > datetime.now(timezone.utc),
        ).order_by(LoginSession.last_active.desc(), LoginSession.id.desc())
    ).mappings().all()
    return {"items": rows}


@router.delete("/sessions/{id}", response_model=Success)
def revoke_session(id: RecordId, student: Student, db: Database):
    # Kiểm tra chủ sở hữu ngay trong câu lệnh cập nhật.
    result = db.execute(
        update(LoginSession).where(
            LoginSession.id == id,
            LoginSession.user_id == student.id,
            LoginSession.revoked.is_(False),
            LoginSession.expires_at > datetime.now(timezone.utc),
        ).values(revoked=True).execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        raise AuthError(404, "NOT_FOUND", "Không tìm thấy phiên đang hoạt động")
    db.commit()
    return Success()


@router.get("/alerts", response_model=Alerts)
def list_alerts(student: Student, db: Database, unread: bool = False):
    stmt = select(Alert).where(Alert.user_id == student.id)
    if unread:
        stmt = stmt.where(Alert.is_read.is_(False))
    return {"items": db.scalars(stmt.order_by(Alert.time.desc(), Alert.id.desc())).all()}


@router.patch("/alerts/{id}/read", response_model=Success)
def read_alert(id: RecordId, student: Student, db: Database):
    result = db.execute(
        update(Alert).where(Alert.id == id, Alert.user_id == student.id)
        .values(is_read=True)
    )
    if result.rowcount == 0:
        raise AuthError(404, "NOT_FOUND", "Không tìm thấy cảnh báo")
    db.commit()
    return Success()

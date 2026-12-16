from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request
from pydantic import AwareDatetime, IPvAnyAddress
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.core.dependencies import AuthError, require_admin
from app.database.connection import get_db
from app.models import BlockedEntity as Block, SecurityEvent as Event, User
from app.schemas import admin as schema
from app.services import admin_service


router = APIRouter(prefix="/api/admin", tags=["Admin Dashboard"],
                   dependencies=[Depends(require_admin)])
Database = Annotated[Session, Depends(get_db)]
RecordId = Annotated[int, Path(gt=0, le=2147483647)]
Window = Annotated[schema.Period, Query(alias="range")]


@router.get("/stats", response_model=schema.Stats)
def stats(db: Database, period: Window = "24h"):
    """Đếm các bản ghi security_events trong khoảng đã chọn."""
    return admin_service.summary(db, period)


@router.get("/stats/timeseries", response_model=schema.Series)
def timeseries(db: Database, period: Window = "24h", interval: schema.Interval = "1h"):
    return admin_service.series(db, period, interval)


@router.get("/stats/top-ips", response_model=schema.TopIPs)
def top_ips(db: Database, period: Window = "24h"):
    """10 IP có nhiều sự kiện nhất. blocked cho biết IP đang trong danh sách chặn."""
    return admin_service.top_ips(db, period)


@router.get("/events", response_model=schema.Events)
def events(
    db: Database,
    kind: schema.EventType | None = Query(None, alias="type"),
    ip: IPvAnyAddress | None = None,
    min_risk: int | None = Query(None, ge=0, le=100),
    action: schema.Action | None = None,
    start: AwareDatetime | None = Query(None, alias="from"),
    end: AwareDatetime | None = Query(None, alias="to"),
    page: int = Query(1, ge=1, le=1000000),
    page_size: int = Query(20, ge=1, le=100),
):
    if start and end and start > end:
        raise AuthError(400, "BAD_REQUEST", "Khoảng thời gian không hợp lệ")
    filters = []
    if kind:
        filters.append(Event.type == kind)
    if ip:
        filters.append(Event.ip == str(ip))
    if min_risk is not None:
        filters.append(Event.risk_score >= min_risk)
    if action:
        filters.append(Event.action == action)
    if start:
        filters.append(Event.time >= start.astimezone(timezone.utc))
    if end:
        filters.append(Event.time <= end.astimezone(timezone.utc))
    total = db.scalar(select(func.count()).select_from(Event).where(*filters))
    items = db.scalars(
        select(Event).where(*filters).order_by(Event.time.desc(), Event.id.desc())
        .offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {"items": items, "page": page, "page_size": page_size, "total": total}


@router.get("/events/{id}", response_model=schema.EventDetail)
def event_detail(id: RecordId, db: Database):
    event = db.get(Event, id)
    if event is None:
        raise AuthError(404, "NOT_FOUND", "Không tìm thấy sự kiện")
    return event


@router.get("/blocked", response_model=schema.Blocks)
def blocked(db: Database):
    items = db.scalars(
        select(Block).where(Block.expires_at > datetime.now(timezone.utc))
        .order_by(Block.created_at.desc(), Block.id.desc())
    ).all()
    return {"items": items}


@router.post("/blocked", status_code=201, response_model=schema.BlockItem)
def add_block(data: schema.BlockRequest, request: Request, db: Database,
              admin: User = Depends(require_admin)):
    if data.target_type == "user":
        user = db.scalar(select(User).where(User.username == data.target))
        if user is None:
            raise AuthError(404, "NOT_FOUND", "Không tìm thấy người dùng")
        if user.id == admin.id:
            raise AuthError(400, "BAD_REQUEST", "Không thể tự chặn tài khoản")
    elif request.client and data.target == request.client.host:
        raise AuthError(400, "BAD_REQUEST", "Không thể chặn IP đang dùng để quản trị")

    # Hai quản trị viên có thể gửi lệnh chặn cùng lúc cho một đối tượng.
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
                   {"key": f"block:{data.target_type}:{data.target}"})
    now = datetime.now(timezone.utc)
    if db.scalar(select(Block.id).where(
        Block.target_type == data.target_type, Block.target == data.target,
        Block.expires_at > now,
    )):
        raise AuthError(409, "CONFLICT", "Đối tượng đang bị chặn")
    row = Block(target_type=data.target_type, target=data.target, reason=data.reason,
                created_by=admin.username, created_at=now,
                expires_at=now + timedelta(minutes=data.duration_minutes))
    db.add(row)
    db.commit()
    return row


@router.delete("/blocked/{id}")
def remove_block(id: RecordId, db: Database):
    result = db.execute(delete(Block).where(Block.id == id))
    if result.rowcount == 0:
        raise AuthError(404, "NOT_FOUND", "Không tìm thấy mục chặn")
    db.commit()
    return {"message": "ok"}

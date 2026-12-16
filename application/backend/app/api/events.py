from secrets import compare_digest

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import AuthError
from app.database.connection import get_db
from app.schemas.event import GatewayEvent
from app.services.event_service import build_event

router = APIRouter(prefix="/internal", include_in_schema=False)


def require_gateway(x_gateway_key: str = Header(default="", alias="X-Gateway-Key")):
    key = settings.GATEWAY_KEY
    if key is None:
        raise AuthError(503, "SERVICE_UNAVAILABLE", "Chưa cấu hình khóa Gateway")
    if not compare_digest(x_gateway_key.encode(), key.get_secret_value().encode()):
        raise AuthError(401, "UNAUTHORIZED", "Khóa Gateway không hợp lệ")


@router.post("/events", status_code=202, dependencies=[Depends(require_gateway)])
def ingest_event(data: GatewayEvent, db: Session = Depends(get_db)):
    row = build_event(data)
    db.add(row)
    db.commit()
    return {"id": row.id}

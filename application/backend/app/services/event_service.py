from datetime import timezone
import re

from app.models import SecurityEvent
from app.schemas.event import GatewayEvent
from app.services.risk_scoring import score_gateway


def event_type(data: GatewayEvent) -> str:
    rule = data.rule_id or ""
    if re.fullmatch(r"942[0-9]{3}", rule):
        return "sqli"
    if re.fullmatch(r"941[0-9]{3}", rule):
        return "xss"
    if rule == "demo-bot":
        return "bot"  # Chỉ dùng trong kịch bản demo.
    return "rate_limit" if data.status == 429 else "other"


def build_event(data: GatewayEvent) -> SecurityEvent:
    kind = event_type(data)
    risk = score_gateway(data.action, kind)
    return SecurityEvent(
        time=data.timestamp.astimezone(timezone.utc), ip=str(data.client_ip),
        source="gateway", type=kind, action=data.action, method=data.method,
        path=data.path.split("?", 1)[0], status=data.status, request_id=data.request_id,
        rule_id=data.rule_id, rule_msg=data.rule_msg, user_agent=data.user_agent,
        risk_score=risk.score, reasons=risk.reasons,
        severity=risk.severity, recommendation=risk.recommendation,
    )

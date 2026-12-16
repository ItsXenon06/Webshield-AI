from datetime import timezone
import re

from app.models import SecurityEvent
from app.schemas.event import GatewayEvent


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
    # Điểm minh họa P1. Đây là log của Gateway, không tự tạo lệnh chặn.
    score = {"allowed": 0, "detected": 50, "blocked": 80}[data.action]
    reasons = [{"rule": data.action, "points": score, "detail": "Hành động Gateway"}]
    if kind in {"sqli", "xss", "bot"}:
        score += 10
        reasons.append({"rule": kind, "points": 10, "detail": "Phân loại từ rule_id"})
    return SecurityEvent(
        time=data.timestamp.astimezone(timezone.utc), ip=str(data.client_ip),
        source="gateway", type=kind, action=data.action, method=data.method,
        path=data.path.split("?", 1)[0], status=data.status, request_id=data.request_id,
        rule_id=data.rule_id, rule_msg=data.rule_msg, user_agent=data.user_agent,
        risk_score=score, reasons=reasons,
        severity="high" if score >= 70 else "medium" if score >= 40 else "low",
    )

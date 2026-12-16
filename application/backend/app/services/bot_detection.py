"""Luật demo cho POST /api/registrations. Chỉ dùng thời gian từ server."""
from collections import Counter
from datetime import datetime, timezone
from statistics import pstdev

from sqlalchemy import select

from app.core.dependencies import AuthError
from app.models import SecurityEvent, User
from app.services.risk_scoring import score_registration
from app.models.registration_activity import RegistrationActivity


WINDOW_MS = 10_000
COOLDOWN_SECONDS = 10
MAX_ATTEMPTS = 12
REGISTRATION_LIMIT_SCORE = 70


def detect(attempts):
    """Đầu vào là các cặp [thời điểm mili giây, mã học phần] đã lọc theo cửa sổ."""
    count = len(attempts)
    repeated = max(Counter(course for _, course in attempts).values(), default=0)
    reasons = []

    def add(rule, detail):
        reasons.append(dict(rule=rule, detail=detail))

    if count >= 8:
        add("high_request_rate", f"{count} lần đăng ký trong 10 giây")
    if repeated >= 5:
        add("repeated_course", f"{repeated} lần đăng ký cùng học phần")
    if count >= 6:
        times = [t for t, _ in attempts[-6:]]
        gaps = [b - a for a, b in zip(times, times[1:])]
        if max(gaps) <= 1000 and pstdev(gaps) <= 50:
            add("regular_interval", "6 lần liên tiếp cách đều, độ lệch chuẩn tối đa 50 ms")
    if count >= MAX_ATTEMPTS:
        add("burst_limit", "Đạt giới hạn 12 lần đăng ký trong 10 giây")
    return reasons


def check_registration(db, student, course_id, ip):
    # Commit trước giao dịch giữ chỗ để lỗi 404/409 không xóa lịch sử thử.
    with db.begin():
        # Khóa theo tài khoản, kể cả khi chưa có hàng registration_activity.
        db.execute(select(User.id).where(User.id == student.id).with_for_update()).one()
        state = db.get(RegistrationActivity, student.id, populate_existing=True)
        if state is None:
            state = RegistrationActivity(user_id=student.id, attempts=[], cooldown_until=0)
            db.add(state)

        now = datetime.now(timezone.utc)
        now_ms = int(now.timestamp() * 1000)
        if state.cooldown_until > now_ms:
            raise AuthError(429, "TOO_MANY_REQUESTS", "Vui lòng đợi rồi đăng ký lại")

        recent = [[t, c] for t, c in state.attempts if now_ms - WINDOW_MS < t <= now_ms]
        recent.append([now_ms, course_id])
        risk = score_registration(detect(recent))
        limited = risk.score >= REGISTRATION_LIMIT_SCORE
        # Chỉ ghi một sự kiện khi bắt đầu thời gian chờ.
        if limited:
            state.attempts = []
            state.cooldown_until = now_ms + COOLDOWN_SECONDS * 1000
            db.add(SecurityEvent(
                time=now, username=student.username, ip=ip,
                method="POST", path="/api/registrations", status=429,
                type="bot", action="blocked", source="backend",
                risk_score=risk.score, severity=risk.severity, reasons=risk.reasons,
                rule_id="registration_behavior",
                rule_msg="Nghi ngờ đăng ký tự động, tạm từ chối yêu cầu",
                recommendation=risk.recommendation,
            ))
        else:
            state.attempts = recent

    # Ném lỗi sau commit để vẫn giữ sự kiện và thời gian chờ.
    if limited:
        raise AuthError(429, "TOO_MANY_REQUESTS", "Vui lòng đợi trước khi đăng ký lại")

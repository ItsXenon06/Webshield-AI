"""Chạy python verify_risk.py từ application/backend. Không dùng PostgreSQL thật."""
import os
import secrets


def main():
    os.environ.update(DATABASE_URL="sqlite:///:memory:", SECRET_KEY=secrets.token_hex(32))
    from app.services.risk_scoring import severity_for, score_registration
    from app.services.bot_detection import detect
    from app.services.event_service import build_event
    from app.schemas.event import GatewayEvent
    from app.schemas.admin import EventDetail
    from app.database.connection import Base, SessionLocal, engine
    from app.models import SecurityEvent

    assert engine.url.get_backend_name() == "sqlite"
    for score, expected in [(0, "low"), (39, "low"), (40, "medium"), (69, "medium"),
                            (70, "high"), (85, "high"), (100, "high")]:
        assert severity_for(score) == expected
    assert score_registration([]).score == 0
    signals = detect([[i * 500, 1] for i in range(12)])
    result = score_registration(signals)
    assert result.score == 100 and result.severity == "high"
    assert sum(r["points"] for r in result.reasons) == 130
    assert score_registration([signals[0], signals[0]]).score == 40
    print("Severity boundaries, deduplication and score cap OK")

    Base.metadata.create_all(engine)
    cases = [
        ("allowed", None, 200, "other", 0),
        ("detected", "941100", 200, "xss", 60),
        ("blocked", "942100", 403, "sqli", 90),
        ("blocked", None, 429, "rate_limit", 80),
        ("blocked", "demo-bot", 403, "bot", 90),
    ]
    with SessionLocal.begin() as db:
        for action, rule, status, kind, score in cases:
            data = GatewayEvent(timestamp="2026-12-16T08:00:00Z", client_ip="192.0.2.1",
                                method="GET", path="/api/courses?q=test", status=status,
                                action=action, rule_id=rule)
            db.add(build_event(data))
    with SessionLocal() as db:
        rows = db.query(SecurityEvent).order_by(SecurityEvent.id).all()
        assert len(rows) == len(cases)
        for row, (action, _, _, kind, score) in zip(rows, cases):
            item = EventDetail.model_validate(row)
            assert item.type == kind and item.action == action
            assert item.risk_score == score and item.severity == severity_for(score)
            assert item.source == "gateway" and item.path == "/api/courses"
            assert item.recommendation and sum(r.points for r in item.reasons) == score
            print(kind, action, score, item.severity)
    engine.dispose()
    print("Risk Scoring OK")


if __name__ == "__main__":
    main()

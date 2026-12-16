"""Từ application/backend chạy python verify_bot.py. Chỉ dùng CSDL tạm."""
import os
import secrets
from datetime import datetime, timezone, timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

from starlette.requests import Request


def main():
    with TemporaryDirectory() as tmp:
        os.environ.update(DATABASE_URL="sqlite:///" + Path(tmp, "bot.db").as_posix(),
                          SECRET_KEY=secrets.token_hex(32))
        from app.main import Base, engine
        from app.api.registrations import register
        from app.core.dependencies import AuthError
        from app.database.connection import SessionLocal
        from app.models import Course, Registration, SecurityEvent, User
        from app.models.registration_activity import RegistrationActivity
        from app.schemas.course import RegisterRequest
        from app.services.bot_detection import detect

        assert engine.url.get_backend_name() == "sqlite"
        Base.metadata.create_all(engine)
        try:
            assert not detect([[0, 1], [300, 1], [4000, 2]])
            assert {r["rule"] for r in detect([[500*i, i] for i in range(6)])} == {"regular_interval"}
            assert {r["rule"] for r in detect([[500*i, i] for i in range(12)])} == {
                "regular_interval", "high_request_rate", "burst_limit"}
            print("Rules OK")
            with SessionLocal.begin() as db:
                for name in ("student_a", "student_b"):
                    db.add(User(username=name, full_name=name, role="student", password_hash="unused"))
                db.add(Course(code="TEST", name="Demo", credits=3, capacity=3, schedule="Demo"))

            start = datetime(2026, 1, 1, tzinfo=timezone.utc)
            request = Request({"type": "http", "client": ("192.0.2.3", 8000)})

            def attempt(uid, elapsed, expected):
                with SessionLocal() as db:
                    user = db.get(User, uid)
                    db.commit()
                    with patch("app.services.bot_detection.datetime") as clock:
                        clock.now.return_value = start + timedelta(milliseconds=elapsed)
                        try:
                            register(RegisterRequest(course_id=1), request, user, db)
                            actual = 201
                        except AuthError as exc:
                            actual = exc.status
                            if actual == 429:
                                assert exc.code == "TOO_MANY_REQUESTS"
                        assert actual == expected, (actual, expected)
            attempt(1, 0, 201)
            for t in (110, 430, 712, 1270, 1600, 2010):
                attempt(1, t, 409)
            attempt(1, 2400, 429)
            attempt(1, 2600, 429)
            attempt(2, 2800, 201)
            attempt(1, 12400, 409)
            attempt(1, 25000, 409)
            with SessionLocal() as db:
                event = db.query(SecurityEvent).one()
                assert event.type == "bot" and event.username == "student_a" and event.status == 429
                assert event.risk_score == 70 and event.source == "backend"
                assert db.query(Registration).count() == db.get(Course, 1).registered == 2
                assert len(db.get(RegistrationActivity, 1).attempts) == 1
                print("201, 409, 429, cooldown, same IP, event and capacity OK")
        finally:
            engine.dispose()
    print("Bot Detection OK")


if __name__ == "__main__":
    main()

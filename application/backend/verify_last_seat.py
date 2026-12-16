"""Chạy từ application/backend với python verify_last_seat.py, chỉ trên PostgreSQL dev."""
import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from sqlalchemy import create_engine, func, select
from sqlalchemy.schema import CreateSchema, DropSchema
from starlette.requests import Request


def main():
    from app.core.config import settings
    from sqlalchemy.engine import make_url

    url = make_url(settings.DATABASE_URL)
    if (url.host, url.port, url.database) != ("127.0.0.1", 5432, "webshield_db"):
        raise SystemExit("Test này chỉ dành cho PostgreSQL dev trên máy cá nhân.")
    schema = "test_seat_" + secrets.token_hex(12)
    control = create_engine(url)
    with control.begin() as conn:
        conn.execute(CreateSchema(schema))
    try:
        # Chỉ thay đổi cấu hình trong tiến trình kiểm thử, trước khi import engine.
        settings.DATABASE_URL = url.update_query_dict(
            {"options": f"-csearch_path={schema}"}
        ).render_as_string(hide_password=False)
        from app.database.connection import engine, SessionLocal, Base
        from app.models import Course, Registration, User
        from app.api.registrations import register
        from app.schemas.course import RegisterRequest
        from app.core.dependencies import AuthError

        with engine.connect() as conn:
            if conn.exec_driver_sql("SHOW search_path").scalar_one() != schema:
                raise RuntimeError("Sai schema kiểm thử")
        Base.metadata.create_all(engine)
        try:
            with SessionLocal.begin() as db:
                db.add_all([User(username=name, full_name=name, role="student",
                                 password_hash="disabled") for name in ("test_a", "test_b")])
                db.add(Course(code="TEST", name="Test", capacity=1, registered=0,
                              credits=3, schedule="Test"))
            with SessionLocal() as db:
                students = db.scalars(select(User)).all()
                course_id = db.scalar(select(Course.id))
            gate = Barrier(2, timeout=10)

            def submit(student):
                with SessionLocal() as db:
                    gate.wait()
                    try:
                        request = Request({"type": "http", "client": ("192.0.2.3", 8000)})
                        register(
                            data=RegisterRequest(course_id=course_id),
                            request=request, student=student, db=db,
                        )
                        return "accepted"
                    except AuthError as exc:
                        if exc.status != 409 or "hết chỗ" not in str(exc):
                            raise
                        return "full"

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = sorted(pool.map(submit, students))
            with SessionLocal() as db:
                seats = db.get(Course, course_id).registered
                rows = db.scalar(select(func.count()).select_from(Registration))
            print(outcomes, "registered =", seats, "registrations =", rows)
            if outcomes != ["accepted", "full"] or seats != 1 or rows != 1:
                raise RuntimeError("Sai kết quả đăng ký")
        finally:
            Base.metadata.drop_all(engine)
            engine.dispose()
    finally:
        with control.begin() as conn:
            conn.execute(DropSchema(schema))
        control.dispose()
    print("OK")


if __name__ == "__main__":
    main()

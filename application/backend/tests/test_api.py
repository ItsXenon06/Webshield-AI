import os
import tempfile

# Configure isolated SQLite test DB before importing app modules
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
os.environ["SECRET_KEY"] = "test-secret-key-for-unit-tests"
os.environ["GATEWAY_KEY"] = "test-gateway-key-for-unit-tests"
os.environ["ENABLE_DOCS"] = "true"
os.environ["AUTO_SEED"] = "true"

from fastapi.testclient import TestClient  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.database.connection import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Course  # noqa: E402
from app.seed import seed  # noqa: E402
from app.services.risk_engine import reset_runtime_windows  # noqa: E402


def _setup():
    reset_runtime_windows()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal.begin() as db:
        seed(db, hash_password)


def test_health_and_auth_session_revocation():
    _setup()
    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}

        res = client.post("/api/auth/login", json={"username": "sv001", "password": "Student@123"})
        assert res.status_code == 200
        token = res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        me_res = client.get("/api/auth/me", headers=headers)
        assert me_res.status_code == 200
        assert me_res.json()["username"] == "sv001"

        assert client.post("/api/auth/logout", headers=headers).status_code == 200
        assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_student_courses_and_bot_challenge_flow():
    _setup()
    with TestClient(app) as client:
        token = client.post("/api/auth/login", json={"username": "sv001", "password": "Student@123"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        courses = client.get("/api/courses", headers=headers).json()
        assert courses["total"] >= 6

        # Register normal course (e.g. IT302 -> find one not already registered)
        target_id = next(c["id"] for c in courses["items"] if c["code"] == "IT302")
        reg = client.post(
            "/api/registrations",
            json={"course_id": target_id},
            headers={**headers, "X-Interaction-Telemetry": "human"},
        )
        assert reg.status_code == 201
        reg_id = reg.json()["id"]

        # Duplicate registration returns 409 CONFLICT
        dup = client.post(
            "/api/registrations",
            json={"course_id": target_id},
            headers={**headers, "X-Interaction-Telemetry": "human"},
        )
        assert dup.status_code == 409
        assert dup.json()["error"] == "CONFLICT"

        assert client.delete(f"/api/registrations/{reg_id}", headers=headers).status_code == 200

        # Simulate rapid bot burst without human interaction telemetry -> should hit 429 CHALLENGE_REQUIRED
        hit_challenge = False
        for _ in range(10):
            r = client.post(
                "/api/registrations",
                json={"course_id": target_id},
                headers={**headers, "X-Interaction-Telemetry": "bot"},
            )
            if r.status_code == 429 and r.json().get("error") == "CHALLENGE_REQUIRED":
                hit_challenge = True
                break
        assert hit_challenge

        # Verify challenge and retry
        assert client.post("/api/challenge/verify", json={"selected_ids": [1, 4]}, headers=headers).status_code == 200
        ok = client.post(
            "/api/registrations",
            json={"course_id": target_id},
            headers={**headers, "X-Challenge-Verified": "passed"},
        )
        assert ok.status_code == 201


def test_course_waitlist_is_fifo_and_promotes_first_student():
    _setup()
    with SessionLocal.begin() as db:
        course = db.query(Course).filter(Course.code == "IT302").one()
        # One open seat, then subsequent students must enter the queue.
        course.capacity = course.registered + 1

    with TestClient(app) as client:
        def login(username):
            token = client.post(
                "/api/auth/login", json={"username": username, "password": "Student@123"}
            ).json()["access_token"]
            return {"Authorization": f"Bearer {token}", "X-Interaction-Telemetry": "human"}

        first_headers = login("sv001")
        second_headers = login("sv002")
        third_headers = login("sv003")
        course_id = next(
            item["id"]
            for item in client.get("/api/courses", headers=first_headers).json()["items"]
            if item["code"] == "IT302"
        )
        first = client.post("/api/registrations", json={"course_id": course_id}, headers=first_headers)
        assert first.status_code == 201

        second = client.post("/api/registrations", json={"course_id": course_id}, headers=second_headers)
        third = client.post("/api/registrations", json={"course_id": course_id}, headers=third_headers)
        assert second.status_code == 202 and second.json()["position"] == 1
        assert third.status_code == 202 and third.json()["position"] == 2

        assert client.delete(f"/api/registrations/{first.json()['id']}", headers=first_headers).status_code == 200
        queue = client.get("/api/registrations/waitlist/me", headers=second_headers).json()["items"]
        assert queue == []
        enrolled = client.get("/api/registrations/me", headers=second_headers).json()["items"]
        assert any(item["course"]["id"] == course_id for item in enrolled)
        remaining = client.get("/api/registrations/waitlist/me", headers=third_headers).json()["items"]
        assert len(remaining) == 1 and remaining[0]["position"] == 1


def test_internal_events_and_admin_soc():
    _setup()
    with TestClient(app) as client:
        # Unauthorized internal call rejected
        bad = client.post(
            "/internal/events",
            json={
                "timestamp": "2026-12-16T10:00:00Z",
                "client_ip": "192.168.1.99",
                "method": "GET",
                "path": "/api/courses?q=' OR 1=1--",
                "status": 403,
                "action": "blocked",
                "rule_id": "942100",
                "rule_msg": "SQL Injection Attack Detected",
            },
        )
        assert bad.status_code == 401

        # Authorized internal event ingestion returns 202
        ok = client.post(
            "/internal/events",
            headers={"X-Gateway-Key": os.environ["GATEWAY_KEY"]},
            json={
                "timestamp": "2026-12-16T10:00:00Z",
                "client_ip": "192.168.1.99",
                "method": "GET",
                "path": "/api/courses?q=' OR 1=1--",
                "status": 403,
                "action": "blocked",
                "rule_id": "942100",
                "rule_msg": "SQL Injection Attack Detected",
                "user_agent": "sqlmap/1.7",
                "request_id": "req-sqli-1",
            },
        )
        assert ok.status_code == 202
        ev_id = ok.json()["id"]

        admin_token = client.post("/api/auth/login", json={"username": "admin", "password": "Admin@123"}).json()["access_token"]
        admin_hdr = {"Authorization": f"Bearer {admin_token}"}

        detail = client.get(f"/api/admin/events/{ev_id}", headers=admin_hdr)
        assert detail.status_code == 200
        assert detail.json()["type"] == "sqli"
        assert detail.json()["source"] == "gateway"

        stats = client.get("/api/admin/stats?range=24h", headers=admin_hdr)
        assert stats.status_code == 200
        assert stats.json()["blocked"] >= 1

        # Persist settings update
        put_res = client.put(
            "/api/admin/settings",
            headers=admin_hdr,
            json={
                "rate_limit_per_minute": 45,
                "risk_threshold_delay": 45,
                "risk_threshold_challenge": 70,
                "risk_threshold_block": 90,
                "mode": "blocking",
            },
        )
        assert put_res.status_code == 200
        assert client.get("/api/admin/settings", headers=admin_hdr).json()["rate_limit_per_minute"] == 45

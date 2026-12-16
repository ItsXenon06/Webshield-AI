"""Chạy riêng bằng python verify_admin.py, dùng SQLite tạm và cổng ngẫu nhiên."""
import json
import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from threading import Thread
import time
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request

import uvicorn


def main():
    with TemporaryDirectory() as tmp:
        os.environ.update(
            DATABASE_URL="sqlite:///" + Path(tmp, "test.db").as_posix(),
            SECRET_KEY=secrets.token_hex(32),
        )
        from app.main import app, engine
        from app.database.connection import SessionLocal
        from app.models import User, SecurityEvent
        from app.core.security import hash_password

        assert engine.url.get_backend_name() == "sqlite"
        server = uvicorn.Server(uvicorn.Config(
            app, host="127.0.0.1", port=0, log_level="error", proxy_headers=False
        ))
        worker = Thread(target=server.run, daemon=True)
        worker.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(.05)
            assert server.started, "Uvicorn did not start"
            port = server.servers[0].sockets[0].getsockname()[1]
            with SessionLocal.begin() as db:
                for name in ("a", "b", "admin"):
                    user = User(username=name * 3, full_name=name, password_hash=hash_password("demo1234"),
                                role="admin" if name == "admin" else "student")
                    db.add(user)
                    db.flush()
                for kind, action in zip(
                    ("bot", "bot", "sqli", "rate_limit", "other"),
                    ("detected", "blocked", "delayed", "challenged", "allowed"),
                ):
                    db.add(SecurityEvent(type=kind, ip="192.0.2.8", path="/demo",
                                         risk_score=60, severity="medium",
                                         action=action, source="gateway"))

            client = build_opener(ProxyHandler({}))

            def call(path, token="", status=200, method="GET", data=None):
                req = Request(f"http://127.0.0.1:{port}/api/" + path, method=method)
                if token:
                    req.add_header("Authorization", "Bearer " + token)
                if data:
                    req.add_header("Content-Type", "application/json")
                    req.data = json.dumps(data).encode()
                try:
                    response = client.open(req, timeout=8)
                except HTTPError as exc:
                    response = exc
                with response:
                    print(method, path, response.status)
                    assert response.status == status
                    return json.load(response)

            a, b, admin, other = [
                call("auth/login", method="POST", data={
                    "username": n * 3, "password": "demo1234"
                })["access_token"] for n in ("a", "b", "admin", "a")
            ]
            root = "admin/"
            stats = root + "stats"
            events = root + "events"
            blocks = root + "blocked"
            for path, method in [(stats, "GET"), (stats + "/timeseries", "GET"),
                                 (stats + "/top-ips", "GET"), (events, "GET"),
                                 (events + "/1", "GET"), (blocks, "GET"),
                                 (blocks, "POST"), (blocks + "/1", "DELETE")]:
                call(path, "", 401, method)
                call(path, a, 403, method)

            result = call(stats, admin)
            assert result["total_requests"] == 5 and result["by_type"]["bot"] == 2
            assert (result["allowed"], result["suspicious"], result["blocked"]) == (1, 3, 1)
            call(stats + "?range=30d", admin, 400)
            points = call(stats + "/timeseries?range=1h&interval=5m", admin)["points"]
            assert sum(p["suspicious"] for p in points) == 3
            assert sum(p["blocked"] for p in points) == 1
            assert call(stats + "/top-ips", admin)["items"][0]["events"] == 5
            page = call(events + "?type=bot&min_risk=60&page_size=1&ip=192.0.2.8", admin)
            assert page["total"] == 2 and len(page["items"]) == 1
            assert call(events + "?action=allowed", admin)["total"] == 1
            assert call(events + "?from=2000-01-01T00:00:00Z&to=2001-01-01T00:00:00Z", admin)["total"] == 0
            call(events + "?from=2001-01-01T00:00:00Z&to=2000-01-01T00:00:00Z", admin, 400)
            call(events + "?min_risk=101", admin, 400)
            assert "reasons" in call(events + "/1", admin)
            call(events + "/999", admin, 404)

            def block(kind, target, status=201):
                return call(blocks, admin, status, "POST", dict(
                    target_type=kind, target=target, reason="demo", duration_minutes=30
                ))

            block("user", "admin" * 3, 400)
            block("ip", "127.0.0.1", 400)
            block("ip", "invalid", 400)
            entry = block("user", "aaa")
            block("user", "aaa", 409)
            assert call(blocks, admin)["items"][0]["id"] == entry["id"]
            call("me/sessions", a, 403)
            call("me/sessions", b)
            target = blocks + "/" + str(entry["id"])
            call(target, admin, 200, "DELETE")
            call(target, admin, 404, "DELETE")
            call("me/sessions", a)
            entry = block("ip", "192.0.2.8")
            assert call(stats + "/top-ips", admin)["items"][0]["blocked"]
            call(blocks + "/" + str(entry["id"]), admin, 200, "DELETE")
            assert not call(blocks, admin)["items"]
            print("Admin Dashboard OK")
        finally:
            server.should_exit = True
            worker.join(timeout=10)
            engine.dispose()


if __name__ == "__main__":
    main()


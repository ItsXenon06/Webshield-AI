"""Chạy riêng bằng python verify_me.py, dùng SQLite tạm và cổng ngẫu nhiên."""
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
        from app.models import User, Alert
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
                    db.add(Alert(user_id=user.id, title=name, detail="test",
                                 recommendation="demo", severity="low"))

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
            history, sessions, alerts = "me/login-history", "me/sessions", "me/alerts"
            for path, verb in [(history, "GET"), (sessions, "GET"), (alerts, "GET"),
                               (sessions + "/1", "DELETE"), (alerts + "/1/read", "PATCH")]:
                call(path, "", 401, verb)
                call(path, admin, 403, verb)
            call(history + "?page=0", a, 400)
            page = call(history + "?page_size=1", a)
            assert page["total"] == 2 and len(page["items"]) == 1
            assert page["items"][0]["id"] > call(history + "?page_size=1&page=2", a)["items"][0]["id"]
            assert call(history, b)["total"] == 1
            rows = call(sessions, a)["items"]
            assert len(rows) == 2 and sum(x["is_current"] for x in rows) == 1
            sid = next(x["id"] for x in rows if not x["is_current"])
            target = f"{sessions}/{sid}"
            call(target, b, 404, "DELETE")
            assert len(call(sessions, other)["items"]) == 2
            assert call(target, a, 200, "DELETE") == {"message": "ok"}
            call(sessions, other, 401)
            assert len(call(sessions, a)["items"]) == 1
            unread = alerts + "?unread=true"
            rows = call(unread, a)["items"]
            assert [x["title"] for x in rows] == ["a"]
            target = f"{alerts}/{rows[0]['id']}/read"
            call(target, b, 404, "PATCH")
            assert len(call(unread, a)["items"]) == 1
            assert call(target, a, 200, "PATCH") == {"message": "ok"}
            assert call(unread, a)["items"] == []
            assert call(alerts, a)["items"][0]["is_read"]
            assert [x["title"] for x in call(unread, b)["items"]] == ["b"]
            print("Student Security Center OK")
        finally:
            server.should_exit = True
            worker.join(timeout=10)
            engine.dispose()


if __name__ == "__main__":
    main()

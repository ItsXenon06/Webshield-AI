"""Từ application/backend chạy python -m app.fake_events khi Uvicorn đang bật."""
from datetime import datetime, timezone
import json
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from uuid import uuid4

from app.core.config import settings


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def send_demo(port=8000):
    if settings.GATEWAY_KEY is None:
        raise SystemExit("Thiếu GATEWAY_KEY trong .env")
    client = build_opener(ProxyHandler({}), NoRedirect())
    ids = []
    for rule, label in [("942100", "SQLi"), ("941100", "XSS"), ("demo-bot", "Bot")]:
        data = dict(
            timestamp=datetime.now(timezone.utc).isoformat(), client_ip="192.0.2.10",
            method="POST", path="/api/registrations", status=403, action="blocked",
            rule_id=rule, rule_msg=f"Demo {label}", user_agent="WebShield Demo",
            request_id="sv3-demo-" + uuid4().hex,
        )
        req = Request(f"http://127.0.0.1:{port}/internal/events",
                      data=json.dumps(data).encode(),
                      headers={"Content-Type": "application/json",
                               "X-Gateway-Key": settings.GATEWAY_KEY.get_secret_value()})
        try:
            with client.open(req, timeout=5) as res:
                if res.status != 202:
                    raise RuntimeError(f"HTTP {res.status}")
                event_id = json.load(res)["id"]
                print(label, res.status, "id =", event_id)
                ids.append(event_id)
        except HTTPError as exc:
            raise SystemExit(f"{label}: HTTP {exc.code} - {exc.read().decode()}") from None
    return ids


if __name__ == "__main__":
    send_demo()

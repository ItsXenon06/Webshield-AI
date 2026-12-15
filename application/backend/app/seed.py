"""Dữ liệu demo WebShield AI. Chạy từ application/backend bằng python -m app.seed."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.database.connection import SessionLocal, engine
from app.models import Alert, Course, LoginHistory, SecurityEvent, User


COURSES = [
    "An toàn thông tin", "Mạng máy tính", "Cơ sở dữ liệu", "Lập trình Python",
    "Công nghệ web", "Điện toán đám mây", "Hệ điều hành", "Cấu trúc dữ liệu",
    "Giải thuật", "Trí tuệ nhân tạo", "Học máy", "Khoa học dữ liệu",
    "Kiểm thử phần mềm", "Kỹ thuật phần mềm", "Đồ họa máy tính",
    "Lập trình di động", "Hệ phân tán", "Mật mã học", "Quản trị mạng",
    "Thiết kế giao diện", "Kiến trúc máy tính", "Toán rời rạc",
    "Xác suất thống kê", "Đại số tuyến tính", "Giải tích", "Xử lý ảnh",
    "Lập trình Java", "Internet vạn vật", "Thương mại điện tử", "Đồ án chuyên ngành",
]

# Đây là kết quả mô phỏng cho Dashboard, chưa phải thuật toán tính điểm.
EVENTS = [
    ("sqli", "gateway", "blocked", 403, 95, "942100", "/api/courses"),
    ("xss", "gateway", "detected", 200, 65, "941100", "/api/courses"),
    ("bot", "backend", "challenged", 429, 78, None, "/api/registrations"),
    ("brute_force", "backend", "blocked", 403, 90, None, "/api/auth/login"),
    ("rate_limit", "gateway", "blocked", 429, 55, None, "/api/registrations"),
    ("other", "gateway", "allowed", 200, 0, None, "/api/courses"),
]


def seed(db, hash_password):
    now = datetime.now(timezone.utc)
    users = {u.username: u for u in db.scalars(select(User))}
    for i in range(51):
        name = f"sv{i:03d}" if i else "admin"
        if name in users:
            continue  # Không đổi mật khẩu hoặc quyền của tài khoản đã tồn tại.
        users[name] = User(
            username=name,
            full_name=f"Sinh viên {i:03d}" if i else "Quản trị viên",
            role="student" if i else "admin",
            password_hash=hash_password("Student@123" if i else "Admin@123"),
        )
        db.add(users[name])
    db.flush()  # PostgreSQL cấp ID trước khi thêm lịch sử và cảnh báo.

    codes = set(db.scalars(select(Course.code)))
    for i, title in enumerate(COURSES):
        code = f"IT{301+i}"
        if code not in codes:
            first = 1 + 3 * (i // 6)
            db.add(Course(code=code, name=title, credits=3, capacity=40,
                          registered=0, schedule=f"Thứ {2+i%6}, tiết {first}-{first+2}"))

    # Mỗi bộ dữ liệu mẫu có dấu nhận diện riêng để chạy lại không bị trùng.
    history = set(db.scalars(select(LoginHistory.user_agent).where(
        LoginHistory.user_agent.like("WebShieldDemo/%"))))
    events = set(db.scalars(select(SecurityEvent.request_id).where(
        SecurityEvent.request_id.like("demo-p1-%"))))
    alerts = set(db.scalars(select(Alert.title).where(Alert.title.like("[Demo %"))))
    for i in range(60):
        user = users[f"sv{1+i%50:03d}"]
        ip = f"192.0.2.{i+1}"
        time = now - timedelta(minutes=8*i)
        agent = f"WebShieldDemo/{i+1}"
        if agent not in history:
            db.add(LoginHistory(user_id=user.id, username=user.username, time=time,
                                ip=ip, browser="Chrome", os="Windows", user_agent=agent,
                                success=i%4 != 0, is_new_device=i%4 == 1))
        request_id = f"demo-p1-{i+1}"
        if request_id not in events:
            kind, source, action, status, score, rule, path = EVENTS[i % len(EVENTS)]
            db.add(SecurityEvent(
                time=time, ip=ip, username=user.username if source == "backend" else None,
                type=kind, source=source, action=action, status=status, path=path,
                method="GET" if path == "/api/courses" else "POST",
                risk_score=score, severity="high" if score >= 70 else "medium" if score else "low",
                rule_id=rule, rule_msg=f"Demo {kind}", request_id=request_id,
                reasons=[{"rule": kind, "points": score, "detail": "Dữ liệu mô phỏng"}] if score else [],
            ))
        if i < 20:
            title = f"[Demo {i+1}] Kiểm tra hoạt động đăng nhập"
            if title not in alerts:
                db.add(Alert(user_id=user.id, time=time, title=title, severity="medium",
                             detail=f"Hoạt động đăng nhập mô phỏng từ {ip}.",
                             recommendation="Kiểm tra các phiên đăng nhập.", is_read=i%3 == 2))
    db.flush()
    return {model.__tablename__: db.scalar(select(func.count()).select_from(model))
            for model in (User, Course, LoginHistory, SecurityEvent, Alert)}


if __name__ == "__main__":
    from argon2 import PasswordHasher

    if (engine.url.host, engine.url.port, engine.url.database) != ("127.0.0.1", 5433, "webshield_db"):
        raise SystemExit("Chỉ chạy trên database dev 127.0.0.1:5433/webshield_db.")
    with SessionLocal.begin() as db:
        counts = seed(db, PasswordHasher().hash)
    print("Seed OK", counts)

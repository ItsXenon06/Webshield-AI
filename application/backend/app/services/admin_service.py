from datetime import datetime, timedelta, timezone
from typing import get_args

from sqlalchemy import Integer, cast, func, select

from app.models import BlockedEntity as Block, SecurityEvent as Event
from app.schemas.admin import EventType, Point, Stats


WINDOW = {"1h": timedelta(hours=1), "24h": timedelta(days=1), "7d": timedelta(days=7)}
STEP = {"1m": 60, "5m": 300, "1h": 3600}


def category(action):
    return action if action in ("allowed", "blocked") else "suspicious"


def summary(db, period):
    now = datetime.now(timezone.utc)
    rows = db.execute(
        select(Event.action, Event.type, func.count())
        .where(Event.time.between(now - WINDOW[period], now))
        .group_by(Event.action, Event.type)
    )
    stats = Stats(range=period, total_requests=0, by_type=dict.fromkeys(get_args(EventType), 0))
    for action, kind, count in rows:
        key = category(action)
        setattr(stats, key, getattr(stats, key) + count)
        stats.total_requests += count
        stats.by_type[kind] += count
    return stats


def series(db, period, interval):
    now = datetime.now(timezone.utc)
    start = now - WINDOW[period]
    step = STEP[interval]
    first = int(start.timestamp()) // step
    last = int(now.timestamp()) // step
    # Gom nhóm theo UTC trong SQL. SQLite dùng cho kiểm thử cục bộ.
    if db.get_bind().dialect.name == "sqlite":
        epoch = cast(func.strftime("%s", Event.time), Integer)
    else:
        epoch = func.extract("epoch", Event.time)
    bucket = cast(func.floor(epoch / step), Integer).label("bucket")
    rows = db.execute(
        select(bucket, Event.action, func.count())
        .where(Event.time.between(start, now))
        .group_by("bucket", Event.action)
    )
    points = {i: Point(time=datetime.fromtimestamp(i * step, timezone.utc))
              for i in range(first, last + 1)}
    for index, action, count in rows:
        key = category(action)
        point = points[index]
        setattr(point, key, getattr(point, key) + count)
    return {"points": list(points.values())}


def top_ips(db, period):
    now = datetime.now(timezone.utc)
    active = select(Block.id).where(
        Block.target_type == "ip", Block.target == Event.ip, Block.expires_at > now
    ).exists()
    stmt = (
        select(Event.ip, func.count().label("events"),
               func.max(Event.risk_score).label("max_risk"), active.label("blocked"))
        .where(Event.time.between(now - WINDOW[period], now))
        .group_by(Event.ip).order_by(func.count().desc(), Event.ip).limit(10)
    )
    return {"items": db.execute(stmt).mappings().all()}

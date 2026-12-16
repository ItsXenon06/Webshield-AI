from datetime import datetime
from ipaddress import ip_address
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


Period = Literal["1h", "24h", "7d"]
Interval = Literal["1m", "5m", "1h"]
EventType = Literal["sqli", "xss", "brute_force", "bot", "rate_limit", "other"]
Action = Literal["allowed", "detected", "delayed", "challenged", "blocked"]


class Counts(BaseModel):
    allowed: int = 0
    suspicious: int = 0
    blocked: int = 0


class Stats(Counts):
    range: Period
    total_requests: int
    by_type: dict[EventType, int]


class Point(Counts):
    time: datetime


class Series(BaseModel):
    points: list[Point]


class TopIP(BaseModel):
    ip: str
    events: int
    max_risk: int
    blocked: bool


class TopIPs(BaseModel):
    items: list[TopIP]


class EventItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    time: datetime
    ip: str
    username: str | None
    type: EventType
    path: str
    risk_score: int
    severity: str
    action: Action
    source: str
    rule_msg: str | None


class Reason(BaseModel):
    rule: str
    points: int
    detail: str


class EventDetail(EventItem):
    reasons: list[Reason]
    recommendation: str | None


class Events(BaseModel):
    items: list[EventItem]
    page: int
    page_size: int
    total: int


class BlockRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    target_type: Literal["ip", "user"]
    target: str = Field(min_length=1, max_length=50, pattern=r"^[^\x00]+$")
    reason: str = Field(min_length=1, max_length=1000, pattern=r"^[^\x00]+$")
    duration_minutes: int = Field(strict=True, ge=1, le=43200)

    @model_validator(mode="after")
    def normalize_ip(self):
        if self.target_type == "ip":
            if "%" in self.target:
                raise ValueError("IP không hợp lệ")
            self.target = str(ip_address(self.target))
        return self


class BlockItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    target_type: str
    target: str
    reason: str
    created_at: datetime
    expires_at: datetime
    created_by: str


class Blocks(BaseModel):
    items: list[BlockItem]

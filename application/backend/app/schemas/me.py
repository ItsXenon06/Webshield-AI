from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class Device(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ip: str
    browser: str | None
    os: str | None


class HistoryItem(Device):
    time: datetime
    success: bool
    is_new_device: bool


class HistoryPage(BaseModel):
    items: list[HistoryItem]
    page: int
    page_size: int
    total: int


class SessionItem(Device):
    created_at: datetime
    last_active: datetime
    is_current: bool


class Sessions(BaseModel):
    items: list[SessionItem]


class AlertItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    time: datetime
    severity: Literal["low", "medium", "high"]
    title: str
    detail: str
    recommendation: str
    is_read: bool


class Alerts(BaseModel):
    items: list[AlertItem]


class Success(BaseModel):
    message: Literal["ok"] = "ok"

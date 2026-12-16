from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, IPvAnyAddress, field_validator


class GatewayEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timestamp: AwareDatetime
    client_ip: IPvAnyAddress
    method: str = Field(min_length=1, max_length=20)
    path: str = Field(pattern="^/", max_length=2048)
    status: int = Field(strict=True, ge=100, le=599)
    action: Literal["allowed", "detected", "blocked"]
    rule_id: str | None = Field(None, max_length=64)
    rule_msg: str | None = Field(None, max_length=1024)
    user_agent: str | None = Field(None, max_length=512)
    request_id: str | None = Field(None, max_length=128)

    @field_validator("*", mode="before")
    @classmethod
    def reject_nul(cls, value):
        if isinstance(value, str) and "\x00" in value:
            raise ValueError("Ký tự không hợp lệ")
        return value

    @field_validator("client_ip", mode="before")
    @classmethod
    def check_ip(cls, value):
        if not isinstance(value, str) or "%" in value:
            raise ValueError("IP không hợp lệ")
        return value

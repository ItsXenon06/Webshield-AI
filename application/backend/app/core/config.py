from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    DATABASE_URL: str
    ENABLE_DOCS: bool = True
    GATEWAY_KEY: SecretStr | None = Field(default=None, min_length=32)

    SECRET_KEY: SecretStr = Field(min_length=32)

    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=60,
        gt=0
    )

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
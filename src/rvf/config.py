from __future__ import annotations

from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    env: str = Field(default="dev", alias="ENV")
    port: int = Field(default=8000, alias="PORT")

    db_url: str = Field(default="sqlite:///./rvf.db", alias="DB_URL")
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")

    sofascore_tournament_ids: List[str] = Field(
        default_factory=lambda: ["421", "423", "424"], alias="SOFASCORE_TOURNAMENT_IDS"
    )

    skybet_hub_url: str = Field(
        default="https://www.skybet.com/rugby-union/s-5", alias="SKYBET_HUB_URL"
    )

    cors_origins: List[str] = Field(
        default_factory=lambda: ["http://localhost:5173"], alias="CORS_ORIGINS"
    )

    class Config:
        env_file = ".env"
        case_sensitive = False

    @classmethod
    def _split_csv(cls, raw_value: str | List[str]) -> List[str]:
        if isinstance(raw_value, list):
            return raw_value
        if not raw_value:
            return []
        return [part.strip() for part in raw_value.split(",") if part.strip()]

    @classmethod
    def model_validate_env(cls, env: dict) -> "Settings":
        # pydantic-settings v2 uses standard env parsing; we manually post-process CSV lists
        instance = cls()  # type: ignore[call-arg]
        if isinstance(instance.sofascore_tournament_ids, str):
            instance.sofascore_tournament_ids = cls._split_csv(instance.sofascore_tournament_ids)
        if isinstance(instance.cors_origins, str):
            instance.cors_origins = cls._split_csv(instance.cors_origins)
        return instance


settings = Settings()  # loads from .env if present
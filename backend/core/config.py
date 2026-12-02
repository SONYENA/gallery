from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # 기본값을 두지 않아, 설정 없이 배포되면 서버가 시작되지 않는다.
    jwt_secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = Field(default=60, gt=0)
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str
    db_password: SecretStr
    db_name: str = "gallery"
    cors_origins: list[str] = []


@lru_cache
def get_settings() -> Settings:
    return Settings()

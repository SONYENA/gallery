from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # 기본값을 두지 않아, 설정 없이 배포되면 서버가 시작되지 않는다.
    jwt_secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = Field(default=30, gt=0)
    refresh_token_expire_days: int = Field(default=30, gt=0)
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str
    db_password: SecretStr
    db_name: str = "gallery"
    cors_origins: list[str] = []
    # 업로드 파일 저장 폴더와, 응답에 넣을 파일 주소의 앞부분
    media_dir: str = "media"
    media_base_url: str = "/media"
    # 카카오 개발자센터 > 내 애플리케이션 > 앱 키 > REST API 키 (장소 검색).
    # 없으면 장소 검색만 비활성화된다.
    kakao_rest_api_key: SecretStr | None = None
    # Jamendo 개발자 페이지에서 발급한 Client ID. 배경음악을 고르고 받을 때만 쓴다.
    jamendo_client_id: str | None = None
    # AI 전시 추천 (07, 08). Google AI Studio에서 받은 키와 모델 이름.
    # 둘 중 하나라도 없으면 AI 없이 단어 매칭으로 추천한다.
    gemini_api_key: SecretStr | None = None
    gemini_model: str | None = None
    # 첫 모델이 바쁘거나(429·5xx) 응답이 늦으면 이 모델로 한 번 더 요청한다. 없으면 바로 단어 매칭.
    gemini_fallback_model: str | None = None
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    # 오픈 예약 전시를 열고 D-1 알림을 보내는 백그라운드 작업 (테스트에서는 끈다)
    run_background_jobs: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    HTTP_TIMEOUT_SECONDS: int = 30
    CACHE_TTL_SECONDS: int = 60

    ZENDESK_BASE_URL: str = ""
    ZENDESK_EMAIL: str = ""
    ZENDESK_API_TOKEN: str = ""

    OTHER_API_BASE_URL: str = ""
    OTHER_API_TOKEN: str = ""

    SKYMAIL_BASE_URL: str = "https://api.skymail.net.br/v1"
    SKYMAIL_API_TOKEN: str = ""
    SKYMAIL_USERNAME: str = ""
    SKYMAIL_PASSWORD: str = ""
    SKYMAIL_PRIVATE_KEY_BASE64: str = ""
    SKYMAIL_AUTH_MODE: str = ""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    TELEGRAM_BOT_TOKEN: str
    ALLOWED_USER_IDS: list[int]

    VAULT_API_URL: str = "http://vault-generator:8000"

    @field_validator("ALLOWED_USER_IDS", mode="before")
    @classmethod
    def parse_ids(cls, v):
        if isinstance(v, int):
            return [v]
        if isinstance(v, str):
            return [int(x.strip()) for x in v.split(",") if x.strip()]
        return v


settings = Settings()

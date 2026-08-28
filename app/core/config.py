from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PROJECT_NAME: str = "Daily Expense API"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"

    # Set DATABASE_URL to override the assembled Postgres URL entirely
    # (e.g. sqlite:///./dev.db for quick local dev without Docker).
    DATABASE_URL: str | None = None

    POSTGRES_USER: str = "expense"
    POSTGRES_PASSWORD: str = "expense"
    POSTGRES_DB: str = "expense"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432

    SECRET_KEY: str = "change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    REDIS_URL: str = "redis://localhost:6379/0"
    DUPLICATE_WINDOW_SECONDS: int = 180
    # A re-detected notification whose parse disagrees with an existing
    # unreviewed auto-capture (wrong direction, account-number "merchant")
    # corrects that row in place if it falls within this window. Wider than
    # DUPLICATE_WINDOW_SECONDS because the stale row's date may be its capture
    # time while the corrected parse uses the timestamp from the message body.
    RECONCILE_WINDOW_SECONDS: int = 86_400

    @property
    def database_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

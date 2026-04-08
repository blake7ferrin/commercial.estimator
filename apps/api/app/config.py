from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://estimator:estimator@localhost:5432/estimator"
    database_url_sync: str = "postgresql://estimator:estimator@localhost:5432/estimator"
    storage_path: str = "./storage"
    api_key: str = "dev-insecure-change-me"
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "approval-service"
    database_url: str = "sqlite:///./approval.db"
    test_database_url: str = "sqlite:///./test_approval.db"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

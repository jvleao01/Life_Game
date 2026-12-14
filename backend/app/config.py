from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "mysql+pymysql://root:@localhost/life_game"
    jwt_secret: str = "troque-isto"
    jwt_expire_minutes: int = 10080
    default_timezone: str = "America/Sao_Paulo"
    upload_dir: str = "uploads"
    cors_origins: list[str] = ["http://localhost:5173"]


settings = Settings()

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "mysql+pymysql://root:@localhost/life_game"
    # Em produção defina JWT_SECRET no .env com pelo menos 32 caracteres aleatórios.
    jwt_secret: str = "chave-de-desenvolvimento-troque-em-producao-0123456789"
    jwt_expire_minutes: int = 10080
    bcrypt_rounds: int = 12
    default_timezone: str = "America/Sao_Paulo"
    upload_dir: str = "uploads"
    cors_origins: list[str] = ["http://localhost:5173"]


settings = Settings()

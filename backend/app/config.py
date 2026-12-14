from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

DEV_JWT_SECRET = "chave-de-desenvolvimento-troque-em-producao-0123456789"
LOCAL_HOSTS = {None, "", "localhost", "127.0.0.1", "::1"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "mysql+pymysql://root:@localhost/life_game"
    # Em produção defina JWT_SECRET no .env com pelo menos 32 caracteres aleatórios.
    jwt_secret: str = DEV_JWT_SECRET
    jwt_expire_minutes: int = 10080
    bcrypt_rounds: int = 12
    default_timezone: str = "America/Sao_Paulo"
    upload_dir: str = "uploads"
    cors_origins: list[str] = ["http://localhost:5173"]

    @model_validator(mode="after")
    def _require_secret_outside_local(self):
        host = make_url(self.database_url).host
        if self.jwt_secret == DEV_JWT_SECRET and host not in LOCAL_HOSTS:
            raise ValueError("Defina JWT_SECRET: a chave de desenvolvimento não pode ser usada com banco remoto")
        return self


settings = Settings()

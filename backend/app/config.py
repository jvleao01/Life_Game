from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

DEV_JWT_SECRET = "chave-de-desenvolvimento-troque-em-producao-0123456789"
LOCAL_HOSTS = {None, "", "localhost", "127.0.0.1", "::1"}


def normalize_database_url(url: str) -> str:
    """Neon e similares entregam postgresql://...; o driver instalado aqui é o psycopg 3."""
    url = url.strip()
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    database_url: str = "mysql+pymysql://root:@localhost/life_game"
    # Em produção defina JWT_SECRET no .env com pelo menos 32 caracteres aleatórios.
    jwt_secret: str = DEV_JWT_SECRET
    jwt_expire_minutes: int = 10080
    # Vazio = cadastro aberto (só permitido com banco local).
    invite_code: str = ""
    bcrypt_rounds: int = 12
    default_timezone: str = "America/Sao_Paulo"
    # Só para imagens antigas; as novas ficam no banco.
    upload_dir: str = "uploads"
    cors_origins: list[str] = ["http://localhost:5173"]

    _normalize_url = field_validator("database_url")(normalize_database_url)

    @field_validator("invite_code")
    @classmethod
    def _strip_invite(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def _require_protection_outside_local(self):
        if make_url(self.database_url).host in LOCAL_HOSTS:
            return self
        if self.jwt_secret == DEV_JWT_SECRET or len(self.jwt_secret) < 32:
            raise ValueError("Defina JWT_SECRET com pelo menos 32 caracteres aleatórios para usar banco remoto")
        if not self.invite_code:
            raise ValueError("Defina INVITE_CODE: com banco remoto o cadastro não pode ficar aberto")
        return self


settings = Settings()

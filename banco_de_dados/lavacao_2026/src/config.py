import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


def _get_secret_or_env(key: str, default: str = "") -> str:
    """Busca valor em variáveis de ambiente ou Streamlit secrets se disponível."""
    env_val = os.getenv(key)
    if env_val is not None and env_val != "":
        return env_val

    try:
        import streamlit as st

        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass

    return default


@dataclass(frozen=True)
class DatabaseConfig:
    engine: str
    sqlite_path: str
    mysql_host: str
    mysql_port: int
    mysql_user: str
    mysql_password: str
    mysql_database: str

    @property
    def sqlalchemy_url(self) -> str:
        engine_norm = self.engine.strip().lower()
        if engine_norm == "mysql":
            return (
                f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
                f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
                f"?charset=utf8mb4"
            )
        return f"sqlite:///{self.sqlite_path}"


def get_db_config() -> DatabaseConfig:
    return DatabaseConfig(
        engine=_get_secret_or_env("DB_ENGINE", "sqlite"),
        sqlite_path=_get_secret_or_env("SQLITE_PATH", "lavacao_2026_local.db"),
        mysql_host=_get_secret_or_env("MYSQL_HOST", "localhost"),
        mysql_port=int(_get_secret_or_env("MYSQL_PORT", "3306")),
        mysql_user=_get_secret_or_env("MYSQL_USER", "root"),
        mysql_password=_get_secret_or_env("MYSQL_PASSWORD", ""),
        mysql_database=_get_secret_or_env("MYSQL_DATABASE", "lavacao_2026"),
    )
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from src.config import get_db_config


class Base(DeclarativeBase):
    pass


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    """Garante integridade de chaves estrangeiras no SQLite."""
    if dbapi_connection.__class__.__module__.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()


def build_engine(override_engine: str | None = None):
    cfg = get_db_config()
    selected = (override_engine or cfg.engine).strip().lower()

    if selected == "mysql":
        url = (
            f"mysql+pymysql://{cfg.mysql_user}:{cfg.mysql_password}"
            f"@{cfg.mysql_host}:{cfg.mysql_port}/{cfg.mysql_database}"
            f"?charset=utf8mb4"
        )
        return create_engine(url, pool_pre_ping=True, pool_recycle=3600)

    return create_engine(
        f"sqlite:///{cfg.sqlite_path}",
        connect_args={"check_same_thread": False},
    )


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=build_engine())


def init_db(engine=None) -> None:
    """Cria as tabelas caso ainda não existam (ideal para testes locais em SQLite)."""
    target_engine = engine or SessionLocal.kw["bind"]
    Base.metadata.create_all(bind=target_engine)
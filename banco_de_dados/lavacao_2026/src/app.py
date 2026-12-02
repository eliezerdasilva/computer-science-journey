import streamlit as st
from sqlalchemy.orm import sessionmaker

from src.config import get_db_config
from src.crud import ALL_MODELS
from src.database import build_engine, init_db
from src.views import render_crud_page

st.set_page_config(
    page_title="Lavação 2026 — Gestão Integrada",
    page_icon="🚗",
    layout="wide",
)


@st.cache_resource
def _get_session_factory(engine_mode: str):
    engine = build_engine(override_engine=engine_mode)
    if engine_mode == "sqlite":
        init_db(engine)
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def main() -> None:
    st.title("🚗 Lavação 2026 — Sistema de Gestão")
    st.caption("Controle de Lavação, Pet Shop, Loja/Drive-Thru e Mecânica")

    cfg = get_db_config()
    st.sidebar.header("Configuração do Banco")
    engine_mode = st.sidebar.selectbox(
        "Banco ativo",
        options=["sqlite", "mysql"],
        index=0 if cfg.engine.lower() != "mysql" else 1,
        help="SQLite para testes locais; MySQL para produção via variáveis de ambiente.",
    )

    if engine_mode == "sqlite" and st.sidebar.button("Criar/Verificar Tabelas (SQLite)"):
        eng = build_engine("sqlite")
        init_db(eng)
        st.sidebar.success("Tabelas SQLite verificadas/criadas.")

    st.sidebar.divider()
    st.sidebar.header("Entidades (CRUD)")
    entity_selected = st.sidebar.selectbox("Escolha a entidade", options=list(ALL_MODELS.keys()))

    SessionFactory = _get_session_factory(engine_mode)
    with SessionFactory() as db:
        render_crud_page(entity_selected, db)


if __name__ == "__main__":
    main()
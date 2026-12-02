# Lavação 2026 — Sistema Web de Gestão

Sistema web desenvolvido em **Streamlit** com **SQLAlchemy** para gerenciar uma operação integrada composta por:
- **Lavação de carros** (`Lavacao`, `Carro`, `Cliente`, `Pessoa`, `Tipo_Contato`, `Contato_da_Pessoa`)
- **Pet Shop** (`Animal`, `Atendimento_pet`, `Servico_no_atendimento_pet`, `Funcionario`, `Servico`, `Tipo_servico`)
- **Loja de Conveniência e Drive-Thru** (`Produto`, `Venda`, `Item_de_Venda`, `Local_Venda`, `Abastecimento`)
- **Mecânica** (`OS_Mecanica`, `Produto_Adquirido`, `Servico_Realizado`)

## Tecnologias utilizadas
- **Python 3.11+**
- **uv** (gerenciamento de pacotes e ambiente virtual)
- **Streamlit** (interface web)
- **SQLAlchemy 2.x** (ORM e classes persistentes)
- **SQLite** (testes locais) e **MySQL / PyMySQL** (produção)

## Como executar localmente com `uv`

1. Instale as dependências e crie o ambiente virtual:
   ```bash
   uv sync
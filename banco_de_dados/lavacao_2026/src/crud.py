from typing import Any, Type, TypeVar
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.models import (
    Abastecimento,
    Animal,
    AtendimentoPet,
    Carro,
    Cliente,
    ContatoDaPessoa,
    Funcionario,
    ItemDeVenda,
    Lavacao,
    LocalVenda,
    OSMecanica,
    Pessoa,
    Produto,
    ProdutoAdquirido,
    Servico,
    ServicoNoAtendimentoPet,
    ServicoRealizado,
    TipoContato,
    TipoServico,
    Venda,
)

ModelT = TypeVar("ModelT")


def list_all(db: Session, model: Type[ModelT]) -> list[ModelT]:
    return db.query(model).all()


def get_by_pk(db: Session, model: Type[ModelT], pk_value: Any) -> ModelT | None:
    return db.get(model, pk_value)


def get_composite(db: Session, model: Type[ModelT], pk_tuple: tuple[Any, ...]) -> ModelT | None:
    return db.get(model, pk_tuple)


def create_record(db: Session, model: Type[ModelT], data: dict[str, Any]) -> tuple[bool, str, ModelT | None]:
    try:
        obj = model(**data)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return True, "Registro criado com sucesso.", obj
    except SQLAlchemyError as exc:
        db.rollback()
        return False, f"Erro ao criar registro: {exc}", None


def update_record(db: Session, obj: Any, data: dict[str, Any]) -> tuple[bool, str]:
    try:
        for key, value in data.items():
            setattr(obj, key, value)
        db.commit()
        db.refresh(obj)
        return True, "Registro atualizado com sucesso."
    except SQLAlchemyError as exc:
        db.rollback()
        return False, f"Erro ao atualizar registro: {exc}"


def delete_record(db: Session, obj: Any) -> tuple[bool, str]:
    try:
        db.delete(obj)
        db.commit()
        return True, "Registro excluído com sucesso."
    except SQLAlchemyError as exc:
        db.rollback()
        return False, f"Erro ao excluir registro (verifique vínculos/restrições): {exc}"


ALL_MODELS: dict[str, Type[Any]] = {
    "01. Lavacao": Lavacao,
    "02. Carro": Carro,
    "03. Cliente": Cliente,
    "04. Pessoa": Pessoa,
    "05. Tipo_Contato": TipoContato,
    "06. Contato_da_Pessoa": ContatoDaPessoa,
    "07. Atendimento_pet": AtendimentoPet,
    "08. Servico_no_atendimento_pet": ServicoNoAtendimentoPet,
    "09. Funcionario": Funcionario,
    "10. Servico": Servico,
    "11. Tipo_servico": TipoServico,
    "12. Animal": Animal,
    "13. Produto": Produto,
    "14. Venda": Venda,
    "15. Item_de_Venda": ItemDeVenda,
    "16. Local_Venda": LocalVenda,
    "17. Abastecimento": Abastecimento,
    "18. OS_Mecanica": OSMecanica,
    "19. Produto_Adquirido": ProdutoAdquirido,
    "20. Servico_Realizado": ServicoRealizado,
}
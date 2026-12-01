from datetime import date, datetime, time
from decimal import Decimal
from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class Pessoa(Base):
    __tablename__ = "Pessoa"

    pessoa_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    cpf: Mapped[str] = mapped_column(String(14), nullable=False, unique=True)
    endereco: Mapped[str] = mapped_column(String(200), nullable=False)

    cliente: Mapped["Cliente | None"] = relationship(back_populates="pessoa", uselist=False)
    funcionario: Mapped["Funcionario | None"] = relationship(back_populates="pessoa", uselist=False)
    contatos: Mapped[list["ContatoDaPessoa"]] = relationship(
        back_populates="pessoa", cascade="all, delete-orphan"
    )

    def __str__(self) -> str:
        return f"{self.nome} (CPF: {self.cpf})"


class Cliente(Base):
    __tablename__ = "Cliente"

    cliente_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pessoa_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Pessoa.pessoa_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False, unique=True
    )

    pessoa: Mapped["Pessoa"] = relationship(back_populates="cliente")
    carros: Mapped[list["Carro"]] = relationship(back_populates="cliente")
    lavacoes: Mapped[list["Lavacao"]] = relationship(back_populates="cliente")
    animais: Mapped[list["Animal"]] = relationship(back_populates="cliente")
    atendimentos_pet: Mapped[list["AtendimentoPet"]] = relationship(back_populates="cliente")
    vendas: Mapped[list["Venda"]] = relationship(back_populates="cliente")
    os_mecanicas: Mapped[list["OSMecanica"]] = relationship(back_populates="cliente")

    def __str__(self) -> str:
        nome_pessoa = self.pessoa.nome if self.pessoa else f"Pessoa #{self.pessoa_id}"
        return f"Cliente #{self.cliente_id} - {nome_pessoa}"


class Funcionario(Base):
    __tablename__ = "Funcionario"
    __table_args__ = (CheckConstraint("comissao >= 0.00", name="chk_funcionario_comissao"),)

    funcionario_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pessoa_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Pessoa.pessoa_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False, unique=True
    )
    comissao: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))

    pessoa: Mapped["Pessoa"] = relationship(back_populates="funcionario")
    servicos_pet: Mapped[list["ServicoNoAtendimentoPet"]] = relationship(back_populates="funcionario")
    produtos_os: Mapped[list["ProdutoAdquirido"]] = relationship(back_populates="funcionario")
    servicos_os: Mapped[list["ServicoRealizado"]] = relationship(back_populates="funcionario")

    def __str__(self) -> str:
        nome_pessoa = self.pessoa.nome if self.pessoa else f"Pessoa #{self.pessoa_id}"
        return f"Func #{self.funcionario_id} - {nome_pessoa}"


class TipoContato(Base):
    __tablename__ = "Tipo_Contato"

    tipo_contato_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    descricao: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)

    contatos: Mapped[list["ContatoDaPessoa"]] = relationship(back_populates="tipo_contato")

    def __str__(self) -> str:
        return self.descricao


class ContatoDaPessoa(Base):
    __tablename__ = "Contato_da_Pessoa"

    contato_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pessoa_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Pessoa.pessoa_id", onupdate="CASCADE", ondelete="CASCADE"),
        nullable=False
    )
    tipo_contato_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Tipo_Contato.tipo_contato_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    descricao: Mapped[str] = mapped_column(String(120), nullable=False)

    pessoa: Mapped["Pessoa"] = relationship(back_populates="contatos")
    tipo_contato: Mapped["TipoContato"] = relationship(back_populates="contatos")

    def __str__(self) -> str:
        return f"{self.descricao}"


class Carro(Base):
    __tablename__ = "Carro"

    carro_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cliente_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Cliente.cliente_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    placa: Mapped[str] = mapped_column(String(10), nullable=False, unique=True)
    modelo: Mapped[str] = mapped_column(String(100), nullable=False)
    cor: Mapped[str] = mapped_column(String(40), nullable=False)

    cliente: Mapped["Cliente"] = relationship(back_populates="carros")
    lavacoes: Mapped[list["Lavacao"]] = relationship(back_populates="carro")
    vendas: Mapped[list["Venda"]] = relationship(back_populates="carro")
    os_mecanicas: Mapped[list["OSMecanica"]] = relationship(back_populates="carro")

    def __str__(self) -> str:
        return f"{self.placa} - {self.modelo} ({self.cor})"


class Lavacao(Base):
    __tablename__ = "Lavacao"

    lavacao_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    carro_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Carro.carro_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    cliente_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Cliente.cliente_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    data_hora_entrega: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    carro: Mapped["Carro"] = relationship(back_populates="lavacoes")
    cliente: Mapped["Cliente"] = relationship(back_populates="lavacoes")

    def __str__(self) -> str:
        placa = self.carro.placa if self.carro else f"Carro #{self.carro_id}"
        return f"Lavação #{self.lavacao_id} - {placa}"


class Animal(Base):
    __tablename__ = "Animal"

    animal_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cliente_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Cliente.cliente_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    especie: Mapped[str] = mapped_column(String(50), nullable=False)
    raca: Mapped[str] = mapped_column(String(80), nullable=False)
    sexo: Mapped[str] = mapped_column(String(15), nullable=False)

    cliente: Mapped["Cliente"] = relationship(back_populates="animais")
    atendimentos: Mapped[list["AtendimentoPet"]] = relationship(back_populates="animal")

    def __str__(self) -> str:
        return f"{self.nome} ({self.especie} - {self.raca})"


class AtendimentoPet(Base):
    __tablename__ = "Atendimento_pet"
    __table_args__ = (
        CheckConstraint(
            "hora_retirada IS NULL OR hora_retirada >= hora_chegada",
            name="chk_atendimento_pet_horarios",
        ),
    )

    id_atendimento: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cliente_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Cliente.cliente_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    animal_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Animal.animal_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    hora_chegada: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    hora_retirada: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    cliente: Mapped["Cliente"] = relationship(back_populates="atendimentos_pet")
    animal: Mapped["Animal"] = relationship(back_populates="atendimentos")
    servicos_prestados: Mapped[list["ServicoNoAtendimentoPet"]] = relationship(
        back_populates="atendimento", cascade="all, delete-orphan"
    )

    def __str__(self) -> str:
        pet_nome = self.animal.nome if self.animal else f"Animal #{self.animal_id}"
        return f"Atendimento #{self.id_atendimento} - {pet_nome}"


class TipoServico(Base):
    __tablename__ = "Tipo_servico"

    tipo_servico_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    descricao: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)

    servicos: Mapped[list["Servico"]] = relationship(back_populates="tipo_servico_rel")

    def __str__(self) -> str:
        return self.descricao


class Servico(Base):
    __tablename__ = "Servico"
    __table_args__ = (CheckConstraint("preco >= 0.00", name="chk_servico_preco"),)

    servico_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tipo_servico_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Tipo_servico.tipo_servico_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    nome_servico: Mapped[str] = mapped_column(String(100), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    tipo_servico_rel: Mapped["TipoServico"] = relationship(back_populates="servicos")
    atendimentos_pet: Mapped[list["ServicoNoAtendimentoPet"]] = relationship(back_populates="servico")
    servicos_os: Mapped[list["ServicoRealizado"]] = relationship(back_populates="servico")

    def __str__(self) -> str:
        return f"{self.nome_servico} (R$ {self.preco:.2f})"


class ServicoNoAtendimentoPet(Base):
    __tablename__ = "Servico_no_atendimento_pet"
    __table_args__ = (CheckConstraint("preco_cobrado >= 0.00", name="chk_sap_preco"),)

    id_atendimento: Mapped[int] = mapped_column(
        Integer, ForeignKey("Atendimento_pet.id_atendimento", onupdate="CASCADE", ondelete="CASCADE"),
        primary_key=True
    )
    servico_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Servico.servico_id", onupdate="CASCADE", ondelete="RESTRICT"),
        primary_key=True
    )
    funcionario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Funcionario.funcionario_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    preco_cobrado: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    atendimento: Mapped["AtendimentoPet"] = relationship(back_populates="servicos_prestados")
    servico: Mapped["Servico"] = relationship(back_populates="atendimentos_pet")
    funcionario: Mapped["Funcionario"] = relationship(back_populates="servicos_pet")


class Produto(Base):
    __tablename__ = "Produto"
    __table_args__ = (
        CheckConstraint("preco >= 0.00", name="chk_produto_preco"),
        CheckConstraint("qtd_atual >= 0", name="chk_produto_estoque"),
    )

    id_produto: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    qtd_atual: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    itens_venda: Mapped[list["ItemDeVenda"]] = relationship(back_populates="produto")
    abastecimentos: Mapped[list["Abastecimento"]] = relationship(back_populates="produto")
    produtos_os: Mapped[list["ProdutoAdquirido"]] = relationship(back_populates="produto")

    def __str__(self) -> str:
        return f"{self.nome} (Estoque: {self.qtd_atual} | R$ {self.preco:.2f})"


class LocalVenda(Base):
    __tablename__ = "Local_Venda"

    local_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    descricao: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)

    vendas: Mapped[list["Venda"]] = relationship(back_populates="local_venda")

    def __str__(self) -> str:
        return self.descricao


class Venda(Base):
    __tablename__ = "Venda"

    id_venda: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cliente_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("Cliente.cliente_id", onupdate="CASCADE", ondelete="SET NULL"),
        nullable=True
    )
    carro_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("Carro.carro_id", onupdate="CASCADE", ondelete="SET NULL"),
        nullable=True
    )
    local_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Local_Venda.local_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    data: Mapped[date] = mapped_column(Date, nullable=False)
    hora: Mapped[time] = mapped_column(Time, nullable=False)

    cliente: Mapped["Cliente | None"] = relationship(back_populates="vendas")
    carro: Mapped["Carro | None"] = relationship(back_populates="vendas")
    local_venda: Mapped["LocalVenda"] = relationship(back_populates="vendas")
    itens: Mapped[list["ItemDeVenda"]] = relationship(
        back_populates="venda", cascade="all, delete-orphan"
    )

    def __str__(self) -> str:
        local = self.local_venda.descricao if self.local_venda else f"Local #{self.local_id}"
        return f"Venda #{self.id_venda} - {local} ({self.data})"


class ItemDeVenda(Base):
    __tablename__ = "Item_de_Venda"
    __table_args__ = (
        UniqueConstraint("id_venda", "id_produto", name="uq_item_venda_produto"),
        CheckConstraint("quantidade > 0", name="chk_item_venda_qtd"),
        CheckConstraint("preco_unitario >= 0.00", name="chk_item_venda_preco"),
    )

    id_venda: Mapped[int] = mapped_column(
        Integer, ForeignKey("Venda.id_venda", onupdate="CASCADE", ondelete="CASCADE"),
        primary_key=True
    )
    id_produto: Mapped[int] = mapped_column(
        Integer, ForeignKey("Produto.id_produto", onupdate="CASCADE", ondelete="RESTRICT"),
        primary_key=True
    )
    quantidade: Mapped[int] = mapped_column(Integer, nullable=False)
    preco_unitario: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    venda: Mapped["Venda"] = relationship(back_populates="itens")
    produto: Mapped["Produto"] = relationship(back_populates="itens_venda")


class Abastecimento(Base):
    __tablename__ = "Abastecimento"
    __table_args__ = (CheckConstraint("qtd_produto > 0", name="chk_abastecimento_qtd"),)

    id_entrega: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    produto_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Produto.id_produto", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    qtd_produto: Mapped[int] = mapped_column(Integer, nullable=False)
    data_entrega: Mapped[date] = mapped_column(Date, nullable=False)

    produto: Mapped["Produto"] = relationship(back_populates="abastecimentos")

    def __str__(self) -> str:
        prod = self.produto.nome if self.produto else f"Produto #{self.produto_id}"
        return f"Entrega #{self.id_entrega} - {prod} (+{self.qtd_produto})"


class OSMecanica(Base):
    __tablename__ = "OS_Mecanica"
    __table_args__ = (
        CheckConstraint(
            "hora_saida IS NULL OR hora_saida >= hora_entrada",
            name="chk_osm_horarios",
        ),
    )

    id_osm: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    carro_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Carro.carro_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    cliente_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Cliente.cliente_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    hora_entrada: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    hora_saida: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    carro: Mapped["Carro"] = relationship(back_populates="os_mecanicas")
    cliente: Mapped["Cliente"] = relationship(back_populates="os_mecanicas")
    produtos_adquiridos: Mapped[list["ProdutoAdquirido"]] = relationship(
        back_populates="osm", cascade="all, delete-orphan"
    )
    servicos_realizados: Mapped[list["ServicoRealizado"]] = relationship(
        back_populates="osm", cascade="all, delete-orphan"
    )

    def __str__(self) -> str:
        placa = self.carro.placa if self.carro else f"Carro #{self.carro_id}"
        return f"OSM #{self.id_osm} - {placa}"


class ProdutoAdquirido(Base):
    __tablename__ = "Produto_Adquirido"
    __table_args__ = (
        CheckConstraint("quantidade > 0", name="chk_pa_qtd"),
        CheckConstraint("preco >= 0.00", name="chk_pa_preco"),
    )

    id_produto_adquirido: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_osm: Mapped[int] = mapped_column(
        Integer, ForeignKey("OS_Mecanica.id_osm", onupdate="CASCADE", ondelete="CASCADE"),
        nullable=False
    )
    produto_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Produto.id_produto", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    funcionario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Funcionario.funcionario_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    quantidade: Mapped[int] = mapped_column(Integer, nullable=False)
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    osm: Mapped["OSMecanica"] = relationship(back_populates="produtos_adquiridos")
    produto: Mapped["Produto"] = relationship(back_populates="produtos_os")
    funcionario: Mapped["Funcionario"] = relationship(back_populates="produtos_os")


class ServicoRealizado(Base):
    __tablename__ = "Servico_Realizado"
    __table_args__ = (
        CheckConstraint("preco >= 0.00", name="chk_sr_preco"),
        CheckConstraint(
            "hora_fim IS NULL OR hora_fim >= hora_inicio",
            name="chk_sr_horarios",
        ),
    )

    id_servico_realizado: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_osm: Mapped[int] = mapped_column(
        Integer, ForeignKey("OS_Mecanica.id_osm", onupdate="CASCADE", ondelete="CASCADE"),
        nullable=False
    )
    funcionario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Funcionario.funcionario_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    servico_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Servico.servico_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    hora_inicio: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    hora_fim: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    osm: Mapped["OSMecanica"] = relationship(back_populates="servicos_realizados")
    funcionario: Mapped["Funcionario"] = relationship(back_populates="servicos_os")
    servico: Mapped["Servico"] = relationship(back_populates="servicos_os")
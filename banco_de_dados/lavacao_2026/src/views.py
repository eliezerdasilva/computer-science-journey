from datetime import datetime, time as dt_time
from decimal import Decimal
from typing import Any
import streamlit as st
from sqlalchemy.orm import Session

from src import crud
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


def _select_from_list(label: str, items: list[Any], allow_none: bool = False, key: str = "") -> Any:
    options = [None] + items if allow_none else items
    return st.selectbox(
        label,
        options=options,
        format_func=lambda x: "— Nenhum —" if x is None else str(x),
        key=key or None,
    )


def _to_decimal(val: float) -> Decimal:
    return Decimal(str(round(val, 2)))


def _combine_date_time(d, t: dt_time) -> datetime:
    return datetime.combine(d, t)


def render_crud_page(entity_name: str, db: Session) -> None:
    st.subheader(f"CRUD — {entity_name}")
    tab_list, tab_create, tab_update, tab_delete = st.tabs(
        ["Consultar (Retrieve)", "Cadastrar (Create)", "Editar (Update)", "Excluir (Delete)"]
    )

    with tab_list:
        _render_retrieve(entity_name, db)

    with tab_create:
        _render_create(entity_name, db)

    with tab_update:
        _render_update(entity_name, db)

    with tab_delete:
        _render_delete(entity_name, db)


def _render_retrieve(entity_name: str, db: Session) -> None:
    model = crud.ALL_MODELS[entity_name]
    rows = crud.list_all(db, model)
    if not rows:
        st.info("Nenhum registro encontrado.")
        return

    records = []
    for r in rows:
        item = {
            col.name: getattr(r, col.name)
            for col in model.__table__.columns
        }
        records.append(item)
    st.dataframe(records, use_container_width=True)


def _render_delete(entity_name: str, db: Session) -> None:
    model = crud.ALL_MODELS[entity_name]
    rows = crud.list_all(db, model)
    if not rows:
        st.info("Nenhum registro disponível para exclusão.")
        return

    if entity_name == "08. Servico_no_atendimento_pet":
        selected = st.selectbox(
            "Selecione o vínculo Atendimento x Serviço",
            rows,
            format_func=lambda r: f"Atendimento #{r.id_atendimento} | Serviço #{r.servico_id} (R$ {r.preco_cobrado})",
        )
    elif entity_name == "15. Item_de_Venda":
        selected = st.selectbox(
            "Selecione o item de venda",
            rows,
            format_func=lambda r: f"Venda #{r.id_venda} | Produto #{r.id_produto} (Qtd: {r.quantidade})",
        )
    else:
        selected = st.selectbox("Selecione o registro para excluir", rows, format_func=str)

    if st.button("Confirmar exclusão", type="primary"):
        ok, msg = crud.delete_record(db, selected)
        if ok:
            st.success(msg)
            st.rerun()
        else:
            st.error(msg)


def _render_create(entity_name: str, db: Session) -> None:
    if entity_name == "04. Pessoa":
        with st.form("create_pessoa"):
            nome = st.text_input("Nome")
            cpf = st.text_input("CPF")
            endereco = st.text_input("Endereço")
            if st.form_submit_button("Salvar"):
                ok, msg, _ = crud.create_record(db, Pessoa, {"nome": nome, "cpf": cpf, "endereco": endereco})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "03. Cliente":
        pessoas = crud.list_all(db, Pessoa)
        with st.form("create_cliente"):
            pessoa = _select_from_list("Pessoa", pessoas)
            if st.form_submit_button("Salvar") and pessoa:
                ok, msg, _ = crud.create_record(db, Cliente, {"pessoa_id": pessoa.pessoa_id})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "09. Funcionario":
        pessoas = crud.list_all(db, Pessoa)
        with st.form("create_funcionario"):
            pessoa = _select_from_list("Pessoa", pessoas)
            comissao = st.number_input("Comissão (%)", min_value=0.0, value=0.0, step=0.5)
            if st.form_submit_button("Salvar") and pessoa:
                ok, msg, _ = crud.create_record(
                    db, Funcionario, {"pessoa_id": pessoa.pessoa_id, "comissao": _to_decimal(comissao)}
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "05. Tipo_Contato":
        with st.form("create_tipo_contato"):
            descricao = st.text_input("Descrição (ex: telefone, email)")
            if st.form_submit_button("Salvar"):
                ok, msg, _ = crud.create_record(db, TipoContato, {"descricao": descricao})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "06. Contato_da_Pessoa":
        pessoas = crud.list_all(db, Pessoa)
        tipos = crud.list_all(db, TipoContato)
        with st.form("create_contato"):
            pessoa = _select_from_list("Pessoa", pessoas)
            tipo = _select_from_list("Tipo de Contato", tipos)
            descricao = st.text_input("Contato (telefone ou email)")
            if st.form_submit_button("Salvar") and pessoa and tipo:
                ok, msg, _ = crud.create_record(
                    db,
                    ContatoDaPessoa,
                    {"pessoa_id": pessoa.pessoa_id, "tipo_contato_id": tipo.tipo_contato_id, "descricao": descricao},
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "02. Carro":
        clientes = crud.list_all(db, Cliente)
        with st.form("create_carro"):
            cliente = _select_from_list("Cliente responsável", clientes)
            placa = st.text_input("Placa")
            modelo = st.text_input("Modelo")
            cor = st.text_input("Cor")
            if st.form_submit_button("Salvar") and cliente:
                ok, msg, _ = crud.create_record(
                    db, Carro, {"cliente_id": cliente.cliente_id, "placa": placa, "modelo": modelo, "cor": cor}
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "01. Lavacao":
        carros = crud.list_all(db, Carro)
        clientes = crud.list_all(db, Cliente)
        with st.form("create_lavacao"):
            carro = _select_from_list("Carro", carros)
            cliente = _select_from_list("Cliente", clientes)
            possui_entrega = st.checkbox("Informar previsão/hora de entrega", value=True)
            data_ent = st.date_input("Data de entrega")
            hora_ent = st.time_input("Hora de entrega", value=dt_time(14, 0))
            if st.form_submit_button("Salvar") and carro and cliente:
                dt_entrega = _combine_date_time(data_ent, hora_ent) if possui_entrega else None
                ok, msg, _ = crud.create_record(
                    db, Lavacao, {"carro_id": carro.carro_id, "cliente_id": cliente.cliente_id, "data_hora_entrega": dt_entrega}
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "12. Animal":
        clientes = crud.list_all(db, Cliente)
        with st.form("create_animal"):
            cliente = _select_from_list("Dono (Cliente)", clientes)
            nome = st.text_input("Nome do animal")
            especie = st.text_input("Espécie")
            raca = st.text_input("Raça")
            sexo = st.text_input("Sexo")
            if st.form_submit_button("Salvar") and cliente:
                ok, msg, _ = crud.create_record(
                    db,
                    Animal,
                    {"cliente_id": cliente.cliente_id, "nome": nome, "especie": especie, "raca": raca, "sexo": sexo},
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "07. Atendimento_pet":
        clientes = crud.list_all(db, Cliente)
        animais = crud.list_all(db, Animal)
        with st.form("create_atendimento_pet"):
            cliente = _select_from_list("Cliente que trouxe", clientes)
            animal = _select_from_list("Animal", animais)
            d_cheg = st.date_input("Data de chegada")
            h_cheg = st.time_input("Hora de chegada", value=dt_time(9, 0))
            finalizado = st.checkbox("Já finalizado (informar retirada)")
            d_ret = st.date_input("Data de retirada")
            h_ret = st.time_input("Hora de retirada", value=dt_time(11, 0))
            if st.form_submit_button("Salvar") and cliente and animal:
                dt_ret = _combine_date_time(d_ret, h_ret) if finalizado else None
                ok, msg, _ = crud.create_record(
                    db,
                    AtendimentoPet,
                    {
                        "cliente_id": cliente.cliente_id,
                        "animal_id": animal.animal_id,
                        "hora_chegada": _combine_date_time(d_cheg, h_cheg),
                        "hora_retirada": dt_ret,
                    },
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "11. Tipo_servico":
        with st.form("create_tipo_servico"):
            descricao = st.text_input("Descrição (ex: mecânico, pet shop)")
            if st.form_submit_button("Salvar"):
                ok, msg, _ = crud.create_record(db, TipoServico, {"descricao": descricao})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "10. Servico":
        tipos = crud.list_all(db, TipoServico)
        with st.form("create_servico"):
            tipo = _select_from_list("Tipo de Serviço", tipos)
            nome_servico = st.text_input("Nome do serviço")
            descricao = st.text_area("Descrição")
            preco = st.number_input("Preço (R$)", min_value=0.0, value=0.0, step=1.0)
            if st.form_submit_button("Salvar") and tipo:
                ok, msg, _ = crud.create_record(
                    db,
                    Servico,
                    {
                        "tipo_servico_id": tipo.tipo_servico_id,
                        "nome_servico": nome_servico,
                        "descricao": descricao,
                        "preco": _to_decimal(preco),
                    },
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "08. Servico_no_atendimento_pet":
        atendimentos = crud.list_all(db, AtendimentoPet)
        servicos = crud.list_all(db, Servico)
        funcionarios = crud.list_all(db, Funcionario)
        with st.form("create_sap"):
            atend = _select_from_list("Atendimento Pet", atendimentos)
            serv = _select_from_list("Serviço", servicos)
            func = _select_from_list("Funcionário", funcionarios)
            preco_cobrado = st.number_input("Preço cobrado (R$)", min_value=0.0, value=0.0, step=1.0)
            if st.form_submit_button("Salvar") and atend and serv and func:
                ok, msg, _ = crud.create_record(
                    db,
                    ServicoNoAtendimentoPet,
                    {
                        "id_atendimento": atend.id_atendimento,
                        "servico_id": serv.servico_id,
                        "funcionario_id": func.funcionario_id,
                        "preco_cobrado": _to_decimal(preco_cobrado),
                    },
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "13. Produto":
        with st.form("create_produto"):
            nome = st.text_input("Nome do produto")
            preco = st.number_input("Preço (R$)", min_value=0.0, value=0.0, step=0.5)
            qtd_atual = st.number_input("Quantidade inicial em estoque", min_value=0, value=0, step=1)
            if st.form_submit_button("Salvar"):
                ok, msg, _ = crud.create_record(
                    db, Produto, {"nome": nome, "preco": _to_decimal(preco), "qtd_atual": int(qtd_atual)}
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "16. Local_Venda":
        with st.form("create_local_venda"):
            descricao = st.text_input("Descrição (ex: Loja de Conveniência, Drive Thru)")
            if st.form_submit_button("Salvar"):
                ok, msg, _ = crud.create_record(db, LocalVenda, {"descricao": descricao})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "14. Venda":
        clientes = crud.list_all(db, Cliente)
        carros = crud.list_all(db, Carro)
        locais = crud.list_all(db, LocalVenda)
        with st.form("create_venda"):
            cliente = _select_from_list("Cliente (opcional)", clientes, allow_none=True)
            carro = _select_from_list("Carro (opcional)", carros, allow_none=True)
            local = _select_from_list("Local da venda", locais)
            data_v = st.date_input("Data")
            hora_v = st.time_input("Hora")
            if st.form_submit_button("Salvar") and local:
                ok, msg, _ = crud.create_record(
                    db,
                    Venda,
                    {
                        "cliente_id": cliente.cliente_id if cliente else None,
                        "carro_id": carro.carro_id if carro else None,
                        "local_id": local.local_id,
                        "data": data_v,
                        "hora": hora_v,
                    },
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "15. Item_de_Venda":
        vendas = crud.list_all(db, Venda)
        produtos = crud.list_all(db, Produto)
        with st.form("create_item_venda"):
            venda = _select_from_list("Venda", vendas)
            produto = _select_from_list("Produto", produtos)
            quantidade = st.number_input("Quantidade", min_value=1, value=1, step=1)
            preco_unit = st.number_input("Preço unitário (R$)", min_value=0.0, value=0.0, step=0.5)
            if st.form_submit_button("Salvar") and venda and produto:
                ok, msg, _ = crud.create_record(
                    db,
                    ItemDeVenda,
                    {
                        "id_venda": venda.id_venda,
                        "id_produto": produto.id_produto,
                        "quantidade": int(quantidade),
                        "preco_unitario": _to_decimal(preco_unit),
                    },
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "17. Abastecimento":
        produtos = crud.list_all(db, Produto)
        with st.form("create_abastecimento"):
            produto = _select_from_list("Produto", produtos)
            qtd = st.number_input("Quantidade entregue", min_value=1, value=1, step=1)
            data_ent = st.date_input("Data da entrega")
            if st.form_submit_button("Salvar") and produto:
                ok, msg, _ = crud.create_record(
                    db,
                    Abastecimento,
                    {"produto_id": produto.id_produto, "qtd_produto": int(qtd), "data_entrega": data_ent},
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "18. OS_Mecanica":
        carros = crud.list_all(db, Carro)
        clientes = crud.list_all(db, Cliente)
        with st.form("create_osm"):
            carro = _select_from_list("Veículo (Carro)", carros)
            cliente = _select_from_list("Cliente", clientes)
            d_ent = st.date_input("Data de entrada")
            h_ent = st.time_input("Hora de entrada", value=dt_time(8, 30))
            finalizada = st.checkbox("OS finalizada (informar hora de saída)")
            d_sai = st.date_input("Data de saída")
            h_sai = st.time_input("Hora de saída", value=dt_time(12, 0))
            if st.form_submit_button("Salvar") and carro and cliente:
                dt_sai = _combine_date_time(d_sai, h_sai) if finalizada else None
                ok, msg, _ = crud.create_record(
                    db,
                    OSMecanica,
                    {
                        "carro_id": carro.carro_id,
                        "cliente_id": cliente.cliente_id,
                        "hora_entrada": _combine_date_time(d_ent, h_ent),
                        "hora_saida": dt_sai,
                    },
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "19. Produto_Adquirido":
        osms = crud.list_all(db, OSMecanica)
        produtos = crud.list_all(db, Produto)
        funcionarios = crud.list_all(db, Funcionario)
        with st.form("create_pa"):
            osm = _select_from_list("OS Mecânica", osms)
            produto = _select_from_list("Produto", produtos)
            func = _select_from_list("Funcionário", funcionarios)
            qtd = st.number_input("Quantidade", min_value=1, value=1, step=1)
            preco = st.number_input("Preço (R$)", min_value=0.0, value=0.0, step=1.0)
            if st.form_submit_button("Salvar") and osm and produto and func:
                ok, msg, _ = crud.create_record(
                    db,
                    ProdutoAdquirido,
                    {
                        "id_osm": osm.id_osm,
                        "produto_id": produto.id_produto,
                        "funcionario_id": func.funcionario_id,
                        "quantidade": int(qtd),
                        "preco": _to_decimal(preco),
                    },
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "20. Servico_Realizado":
        osms = crud.list_all(db, OSMecanica)
        funcionarios = crud.list_all(db, Funcionario)
        servicos = crud.list_all(db, Servico)
        with st.form("create_sr"):
            osm = _select_from_list("OS Mecânica", osms)
            func = _select_from_list("Funcionário", funcionarios)
            serv = _select_from_list("Serviço", servicos)
            preco = st.number_input("Preço (R$)", min_value=0.0, value=0.0, step=1.0)
            d_ini = st.date_input("Data de início")
            h_ini = st.time_input("Hora de início", value=dt_time(9, 0))
            concluido = st.checkbox("Serviço concluído (informar fim)")
            d_fim = st.date_input("Data de fim")
            h_fim = st.time_input("Hora de fim", value=dt_time(10, 0))
            if st.form_submit_button("Salvar") and osm and func and serv:
                dt_fim = _combine_date_time(d_fim, h_fim) if concluido else None
                ok, msg, _ = crud.create_record(
                    db,
                    ServicoRealizado,
                    {
                        "id_osm": osm.id_osm,
                        "funcionario_id": func.funcionario_id,
                        "servico_id": serv.servico_id,
                        "preco": _to_decimal(preco),
                        "hora_inicio": _combine_date_time(d_ini, h_ini),
                        "hora_fim": dt_fim,
                    },
                )
                st.success(msg) if ok else st.error(msg)


def _render_update(entity_name: str, db: Session) -> None:
    model = crud.ALL_MODELS[entity_name]
    rows = crud.list_all(db, model)
    if not rows:
        st.info("Nenhum registro disponível para edição.")
        return

    if entity_name == "04. Pessoa":
        obj = st.selectbox("Pessoa", rows, format_func=str, key="upd_pessoa")
        with st.form("update_pessoa"):
            nome = st.text_input("Nome", value=obj.nome)
            cpf = st.text_input("CPF", value=obj.cpf)
            endereco = st.text_input("Endereço", value=obj.endereco)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(db, obj, {"nome": nome, "cpf": cpf, "endereco": endereco})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "03. Cliente":
        pessoas = crud.list_all(db, Pessoa)
        obj = st.selectbox("Cliente", rows, format_func=str, key="upd_cliente")
        with st.form("update_cliente"):
            pessoa = _select_from_list("Pessoa", pessoas)
            if st.form_submit_button("Atualizar") and pessoa:
                ok, msg = crud.update_record(db, obj, {"pessoa_id": pessoa.pessoa_id})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "09. Funcionario":
        obj = st.selectbox("Funcionário", rows, format_func=str, key="upd_func")
        with st.form("update_func"):
            comissao = st.number_input("Comissão (%)", min_value=0.0, value=float(obj.comissao), step=0.5)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(db, obj, {"comissao": _to_decimal(comissao)})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "05. Tipo_Contato":
        obj = st.selectbox("Tipo de Contato", rows, format_func=str, key="upd_tcontato")
        with st.form("update_tcontato"):
            descricao = st.text_input("Descrição", value=obj.descricao)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(db, obj, {"descricao": descricao})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "06. Contato_da_Pessoa":
        tipos = crud.list_all(db, TipoContato)
        obj = st.selectbox("Contato", rows, format_func=str, key="upd_contato")
        with st.form("update_contato"):
            tipo = _select_from_list("Tipo de Contato", tipos)
            descricao = st.text_input("Contato", value=obj.descricao)
            if st.form_submit_button("Atualizar") and tipo:
                ok, msg = crud.update_record(db, obj, {"tipo_contato_id": tipo.tipo_contato_id, "descricao": descricao})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "02. Carro":
        clientes = crud.list_all(db, Cliente)
        obj = st.selectbox("Carro", rows, format_func=str, key="upd_carro")
        with st.form("update_carro"):
            cliente = _select_from_list("Cliente responsável", clientes)
            placa = st.text_input("Placa", value=obj.placa)
            modelo = st.text_input("Modelo", value=obj.modelo)
            cor = st.text_input("Cor", value=obj.cor)
            if st.form_submit_button("Atualizar") and cliente:
                ok, msg = crud.update_record(
                    db, obj, {"cliente_id": cliente.cliente_id, "placa": placa, "modelo": modelo, "cor": cor}
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "01. Lavacao":
        obj = st.selectbox("Lavação", rows, format_func=str, key="upd_lavacao")
        with st.form("update_lavacao"):
            possui_entrega = st.checkbox("Definir/atualizar data e hora de entrega", value=obj.data_hora_entrega is not None)
            base_dt = obj.data_hora_entrega or datetime.now()
            d_ent = st.date_input("Data de entrega", value=base_dt.date())
            h_ent = st.time_input("Hora de entrega", value=base_dt.time())
            if st.form_submit_button("Atualizar"):
                dt_entrega = _combine_date_time(d_ent, h_ent) if possui_entrega else None
                ok, msg = crud.update_record(db, obj, {"data_hora_entrega": dt_entrega})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "12. Animal":
        obj = st.selectbox("Animal", rows, format_func=str, key="upd_animal")
        with st.form("update_animal"):
            nome = st.text_input("Nome", value=obj.nome)
            especie = st.text_input("Espécie", value=obj.especie)
            raca = st.text_input("Raça", value=obj.raca)
            sexo = st.text_input("Sexo", value=obj.sexo)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(db, obj, {"nome": nome, "especie": especie, "raca": raca, "sexo": sexo})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "07. Atendimento_pet":
        obj = st.selectbox("Atendimento Pet", rows, format_func=str, key="upd_atend_pet")
        with st.form("update_atend_pet"):
            retirado = st.checkbox("Animal liberado (hora de retirada)", value=obj.hora_retirada is not None)
            base_ret = obj.hora_retirada or datetime.now()
            d_ret = st.date_input("Data de retirada", value=base_ret.date())
            h_ret = st.time_input("Hora de retirada", value=base_ret.time())
            if st.form_submit_button("Atualizar"):
                dt_ret = _combine_date_time(d_ret, h_ret) if retirado else None
                ok, msg = crud.update_record(db, obj, {"hora_retirada": dt_ret})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "11. Tipo_servico":
        obj = st.selectbox("Tipo de Serviço", rows, format_func=str, key="upd_tserv")
        with st.form("update_tserv"):
            descricao = st.text_input("Descrição", value=obj.descricao)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(db, obj, {"descricao": descricao})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "10. Servico":
        obj = st.selectbox("Serviço", rows, format_func=str, key="upd_serv")
        with st.form("update_serv"):
            nome_servico = st.text_input("Nome do serviço", value=obj.nome_servico)
            descricao = st.text_area("Descrição", value=obj.descricao)
            preco = st.number_input("Preço (R$)", min_value=0.0, value=float(obj.preco), step=1.0)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(
                    db, obj, {"nome_servico": nome_servico, "descricao": descricao, "preco": _to_decimal(preco)}
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "08. Servico_no_atendimento_pet":
        obj = st.selectbox(
            "Serviço no Atendimento",
            rows,
            format_func=lambda r: f"Atend #{r.id_atendimento} | Serv #{r.servico_id} (R$ {r.preco_cobrado})",
            key="upd_sap",
        )
        with st.form("update_sap"):
            preco_cobrado = st.number_input("Preço cobrado (R$)", min_value=0.0, value=float(obj.preco_cobrado), step=1.0)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(db, obj, {"preco_cobrado": _to_decimal(preco_cobrado)})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "13. Produto":
        obj = st.selectbox("Produto", rows, format_func=str, key="upd_prod")
        with st.form("update_prod"):
            nome = st.text_input("Nome", value=obj.nome)
            preco = st.number_input("Preço (R$)", min_value=0.0, value=float(obj.preco), step=0.5)
            qtd_atual = st.number_input("Quantidade em estoque", min_value=0, value=int(obj.qtd_atual), step=1)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(
                    db, obj, {"nome": nome, "preco": _to_decimal(preco), "qtd_atual": int(qtd_atual)}
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "16. Local_Venda":
        obj = st.selectbox("Local de Venda", rows, format_func=str, key="upd_local")
        with st.form("update_local"):
            descricao = st.text_input("Descrição", value=obj.descricao)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(db, obj, {"descricao": descricao})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "14. Venda":
        locais = crud.list_all(db, LocalVenda)
        obj = st.selectbox("Venda", rows, format_func=str, key="upd_venda")
        with st.form("update_venda"):
            local = _select_from_list("Local da venda", locais)
            data_v = st.date_input("Data", value=obj.data)
            hora_v = st.time_input("Hora", value=obj.hora)
            if st.form_submit_button("Atualizar") and local:
                ok, msg = crud.update_record(db, obj, {"local_id": local.local_id, "data": data_v, "hora": hora_v})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "15. Item_de_Venda":
        obj = st.selectbox(
            "Item de Venda",
            rows,
            format_func=lambda r: f"Venda #{r.id_venda} | Prod #{r.id_produto} (Qtd: {r.quantidade})",
            key="upd_item_venda",
        )
        with st.form("update_item_venda"):
            quantidade = st.number_input("Quantidade", min_value=1, value=int(obj.quantidade), step=1)
            preco_unit = st.number_input("Preço unitário (R$)", min_value=0.0, value=float(obj.preco_unitario), step=0.5)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(
                    db, obj, {"quantidade": int(quantidade), "preco_unitario": _to_decimal(preco_unit)}
                )
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "17. Abastecimento":
        obj = st.selectbox("Abastecimento", rows, format_func=str, key="upd_abast")
        with st.form("update_abast"):
            qtd = st.number_input("Quantidade entregue", min_value=1, value=int(obj.qtd_produto), step=1)
            data_ent = st.date_input("Data da entrega", value=obj.data_entrega)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(db, obj, {"qtd_produto": int(qtd), "data_entrega": data_ent})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "18. OS_Mecanica":
        obj = st.selectbox("OS Mecânica", rows, format_func=str, key="upd_osm")
        with st.form("update_osm"):
            finalizada = st.checkbox("OS finalizada (hora de saída)", value=obj.hora_saida is not None)
            base_sai = obj.hora_saida or datetime.now()
            d_sai = st.date_input("Data de saída", value=base_sai.date())
            h_sai = st.time_input("Hora de saída", value=base_sai.time())
            if st.form_submit_button("Atualizar"):
                dt_sai = _combine_date_time(d_sai, h_sai) if finalizada else None
                ok, msg = crud.update_record(db, obj, {"hora_saida": dt_sai})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "19. Produto_Adquirido":
        obj = st.selectbox(
            "Produto Adquirido na OS",
            rows,
            format_func=lambda r: f"PA #{r.id_produto_adquirido} | OSM #{r.id_osm} (Qtd: {r.quantidade})",
            key="upd_pa",
        )
        with st.form("update_pa"):
            qtd = st.number_input("Quantidade", min_value=1, value=int(obj.quantidade), step=1)
            preco = st.number_input("Preço (R$)", min_value=0.0, value=float(obj.preco), step=1.0)
            if st.form_submit_button("Atualizar"):
                ok, msg = crud.update_record(db, obj, {"quantidade": int(qtd), "preco": _to_decimal(preco)})
                st.success(msg) if ok else st.error(msg)

    elif entity_name == "20. Servico_Realizado":
        obj = st.selectbox(
            "Serviço Realizado na OS",
            rows,
            format_func=lambda r: f"SR #{r.id_servico_realizado} | OSM #{r.id_osm} (R$ {r.preco})",
            key="upd_sr",
        )
        with st.form("update_sr"):
            preco = st.number_input("Preço (R$)", min_value=0.0, value=float(obj.preco), step=1.0)
            concluido = st.checkbox("Serviço concluído (hora de fim)", value=obj.hora_fim is not None)
            base_fim = obj.hora_fim or datetime.now()
            d_fim = st.date_input("Data de fim", value=base_fim.date())
            h_fim = st.time_input("Hora de fim", value=base_fim.time())
            if st.form_submit_button("Atualizar"):
                dt_fim = _combine_date_time(d_fim, h_fim) if concluido else None
                ok, msg = crud.update_record(db, obj, {"preco": _to_decimal(preco), "hora_fim": dt_fim})
                st.success(msg) if ok else st.error(msg)
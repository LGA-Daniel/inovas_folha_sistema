from datetime import date
import pandas as pd
import streamlit as st
from services.core import (
    atualizar_atividade,
    atualizar_movimentacao,
    buscar_atividade_por_titulo,
    estornar_movimentacao,
    excluir_atividade,
    excluir_movimentacao,
    lancar_atividade,
    lancar_movimentacao,
    listar_atividades,
    listar_competencias,
    listar_movimentacoes,
    listar_unidades,
)

TIPOS_ATIVIDADE = ["Campanha", "Evento", "Ação de Saúde", "Mutirão"]


def _fmt_brl(val) -> str:
    try:
        v = float(val or 0.0)
    except Exception:
        v = 0.0
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _render_table_header(col_specs, headers):
    cols = st.columns(col_specs)
    for col, label in zip(cols, headers):
        col.markdown(f"**{label}**")
    st.markdown("<hr style='margin:0.25rem 0 0.45rem 0;'>", unsafe_allow_html=True)


def _render_row_divider():
    st.markdown("<hr style='margin:0.2rem 0 0.35rem 0; opacity:0.45;'>", unsafe_allow_html=True)


# --- Modais: Movimentações Financeiras ---

@st.dialog("Movimentação Financeira", width="large")
def _modal_movimentacao(contrato_atual: dict, comp_atual: dict, ref=None):
    with st.form(f"form_modal_mov_{ref['id'] if ref else 'novo'}"):
        c1, c2, c3, c4 = st.columns([1.2, 1.0, 1.8, 2.0])
        data_mov = c1.text_input("Data (AAAA-MM-DD)", value=(ref.get("data_mov") or str(date.today())) if ref else str(date.today()))
        tipos = ["Entrada", "Saida"]
        t_idx = tipos.index(ref["tipo_mov"]) if ref and ref.get("tipo_mov") in tipos else 1
        tipo_mov = c2.selectbox("Tipo", tipos, index=t_idx)
        categoria = c3.text_input("Categoria / Bloco", value=(ref.get("categoria_bloco") or "Custos Operacionais") if ref else "Custos Operacionais")
        rubrica = c4.text_input("Rubrica / Descrição *", value=(ref.get("rubrica") or "") if ref else "")

        c5, c6, c7 = st.columns([2, 1.4, 1.4])
        favorecido = c5.text_input("Favorecido / Fornecedor", value=(ref.get("favorecido_fornecedor") or "") if ref else "")
        cpf_cnpj = c6.text_input("CPF / CNPJ", value=(ref.get("cpf_cnpj") or "") if ref else "")
        doc_nf = c7.text_input("Nº Documento / NF", value=(ref.get("num_documento_nf") or "") if ref else "")

        c8, c9, c10, c11 = st.columns([1.3, 1.3, 1.3, 1.0])
        bruto = c8.number_input("Valor Bruto (R$)", min_value=0.0, step=50.0, value=float(ref.get("valor_bruto") or 0.0) if ref else 0.0)
        imp = c9.number_input("Imposto Retido (R$)", min_value=0.0, step=10.0, value=float(ref.get("valor_imposto_retido") or 0.0) if ref else 0.0)
        liq = c10.number_input("Valor Líquido (R$)", min_value=0.0, step=50.0, value=float(ref.get("valor_liquido") or 0.0) if ref else 0.0)
        anexo_opts = ["Sim", "Não"]
        a_idx = anexo_opts.index(ref["comprovante_anexo"]) if ref and ref.get("comprovante_anexo") in anexo_opts else 0
        anexo = c11.selectbox("Comprovante?", anexo_opts, index=a_idx)

        obs = st.text_area("Observação", value=(ref.get("observacao") or "") if ref else "")

        c_ok, c_cancel = st.columns(2)
        salvar = c_ok.form_submit_button("Salvar Movimentação", type="primary", use_container_width=True)
        cancelar = c_cancel.form_submit_button("Cancelar", use_container_width=True)

        if cancelar:
            st.rerun()
        if salvar:
            if not rubrica.strip():
                st.error("Informe a Rubrica / Descrição.")
            else:
                dados = {
                    "data_mov": data_mov.strip() or str(date.today()),
                    "tipo_mov": tipo_mov,
                    "categoria_bloco": categoria,
                    "rubrica": rubrica,
                    "favorecido_fornecedor": favorecido,
                    "cpf_cnpj": cpf_cnpj,
                    "num_documento_nf": doc_nf,
                    "valor_bruto": bruto,
                    "valor_imposto_retido": imp,
                    "valor_liquido": liq if liq > 0 else round(bruto - imp, 2),
                    "comprovante_anexo": anexo,
                    "observacao": obs,
                }
                try:
                    if ref:
                        atualizar_movimentacao(ref["id"], dados)
                    else:
                        lancar_movimentacao(comp_atual["id"], contrato_atual["id"], dados)
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))


@st.dialog("Detalhes da Movimentação", width="large")
def _modal_detalhe_movimentacao(ref):
    st.markdown(f"**{ref.get('rubrica') or '—'}** (`{ref.get('tipo_mov')}`)")
    c1, c2, c3 = st.columns(3)
    c1.write(f"**Data:** {ref.get('data_mov') or '—'}")
    c2.write(f"**Categoria:** {ref.get('categoria_bloco') or '—'}")
    c3.write(f"**Documento:** {ref.get('num_documento_nf') or '—'}")
    c4, c5, c6 = st.columns(3)
    c4.write(f"**Bruto:** {_fmt_brl(ref.get('valor_bruto'))}")
    c5.write(f"**Imposto:** {_fmt_brl(ref.get('valor_imposto_retido'))}")
    c6.write(f"**Líquido:** {_fmt_brl(ref.get('valor_liquido'))}")
    st.write(f"**Favorecido:** {ref.get('favorecido_fornecedor') or '—'} ({ref.get('cpf_cnpj') or 'sem doc.'})")
    if ref.get("origem_ref"):
        st.caption(f"Origem automática (bloqueada para edição/exclusão): `{ref['origem_ref']}`")
    st.text_area("Observações", value=ref.get("observacao") or "", disabled=True, height=130)
    if st.button("Fechar", use_container_width=True):
        st.rerun()


@st.dialog("Estornar Movimentação da Folha")
def _modal_estornar_movimentacao(ref):
    st.warning(
        f"Deseja realmente estornar **{ref.get('rubrica') or ''}** ({_fmt_brl(ref.get('valor_liquido'))})?  \n"
        "A movimentação será removida e **todos os lançamentos vinculados na folha voltarão para o status `Pendente`**."
    )
    with st.form(f"form_estorno_mov_{ref['id']}"):
        motivo = st.text_input("Motivo do Estorno (opcional)")
        c1, c2 = st.columns(2)
        confirmar = c1.form_submit_button("Confirmar Estorno", type="primary", use_container_width=True)
        cancelar = c2.form_submit_button("Cancelar", use_container_width=True)
        if cancelar:
            st.rerun()
        if confirmar:
            try:
                qtd = estornar_movimentacao(ref["id"], motivo)
                st.toast(f"Estorno realizado: {qtd} lançamento(s) retornado(s) para Pendente.", icon="↩️")
                st.rerun()
            except ValueError as err:
                st.error(str(err))


@st.dialog("Confirmar Exclusão")
def _modal_excluir_movimentacao(ref):
    st.warning(f"Deseja realmente excluir a movimentação **{ref.get('rubrica') or ''}** ({_fmt_brl(ref.get('valor_liquido'))})?")
    c1, c2 = st.columns(2)
    if c1.button("Confirmar Exclusão", type="primary", use_container_width=True, key=f"conf_del_mov_{ref['id']}"):
        try:
            excluir_movimentacao(ref["id"])
            st.rerun()
        except ValueError as err:
            st.error(str(err))
    if c2.button("Cancelar", use_container_width=True, key=f"canc_del_mov_{ref['id']}"):
        st.rerun()


def render_financeiro(contrato_atual, comp_atual):
    fechada = comp_atual.get("status_fechamento") == "Fechada"
    st.subheader(f"Movimentações Financeiras ({comp_atual['competencia_str']})")
    st.caption("Entradas, saídas operacionais, impostos e pagamentos automáticos das folhas.")

    if fechada:
        st.warning("Esta competência está **Fechada**. Novos lançamentos, edições e exclusões estão bloqueados.", icon="🔒")

    movs = listar_movimentacoes(comp_atual["id"])
    is_taxa = lambda m: (m.get("categoria_bloco") or "").strip().lower() == "taxa de operacionalização"
    tot_ent = sum(float(m.get("valor_liquido") or 0.0) for m in movs if m.get("tipo_mov") == "Entrada")
    tot_taxa_op = sum(float(m.get("valor_liquido") or 0.0) for m in movs if m.get("tipo_mov") == "Saida" and is_taxa(m))
    tot_sai_contrato = sum(float(m.get("valor_liquido") or 0.0) for m in movs if m.get("tipo_mov") == "Saida" and not is_taxa(m))
    saldo = round(tot_ent - tot_taxa_op - tot_sai_contrato, 2)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Entradas", _fmt_brl(tot_ent))
    m2.metric("Taxa de Operacionalização", _fmt_brl(tot_taxa_op))
    m3.metric("Saídas do Contrato", _fmt_brl(tot_sai_contrato))
    m4.metric("Saldo", _fmt_brl(saldo))

    if not fechada:
        with st.container(border=True):
            _sp, b_new = st.columns([5.2, 1.3], vertical_alignment="center")
            with b_new:
                if st.button("+ Nova Movimentação", type="primary", use_container_width=True, key="btn_nova_mov"):
                    _modal_movimentacao(contrato_atual, comp_atual, None)

    st.divider()
    if not movs:
        st.info("Nenhuma movimentação financeira lançada nesta competência.")
        return

    col_specs = [1.0, 0.8, 1.5, 2.0, 1.5, 1.1, 1.1, 1.2]
    _render_table_header(col_specs, ["Data", "Tipo", "Categoria", "Rubrica", "Favorecido", "Doc./NF", "Líquido", "Ações"])

    for m in movs:
        oref = (m.get("origem_ref") or "").strip()
        is_folha_auto = oref.startswith("FOLHA_")
        is_taxa_auto = oref.startswith("TAXA_OP_REPASSE:")
        cols = st.columns(col_specs, vertical_alignment="center")
        cols[0].write(m.get("data_mov") or "—")
        cols[1].write(m.get("tipo_mov") or "—")
        cols[2].write(m.get("categoria_bloco") or "—")
        cols[3].write(m.get("rubrica") or "—")
        cols[4].write(m.get("favorecido_fornecedor") or "—")
        cols[5].write(m.get("num_documento_nf") or "—")
        cols[6].write(_fmt_brl(m.get("valor_liquido")))
        with cols[7]:
            a1, a2, a3 = st.columns(3)
            if a1.button("📄", key=f"ver_mov_{m['id']}", help="Ver detalhes / observações", use_container_width=True):
                _modal_detalhe_movimentacao(m)
            if is_folha_auto:
                if a2.button("↩️", key=f"est_mov_{m['id']}", help="Estornar pagamento (volta itens da folha para Pendente)", disabled=fechada, use_container_width=True):
                    _modal_estornar_movimentacao(m)
            elif is_taxa_auto:
                a2.button("🔒", key=f"lock_mov_{m['id']}", help="Taxa vinculada ao repasse (edite/exclua em Repasses)", disabled=True, use_container_width=True)
            else:
                if a2.button("✏️", key=f"edit_mov_{m['id']}", help="Editar movimentação", disabled=fechada, use_container_width=True):
                    _modal_movimentacao(contrato_atual, comp_atual, m)
                if a3.button("🗑️", key=f"del_mov_{m['id']}", help="Excluir movimentação", disabled=fechada, use_container_width=True):
                    _modal_excluir_movimentacao(m)
        _render_row_divider()


# --- Modais: Atividades de Saúde ---

def _comparar_atividades(existente: dict, novos: dict, uni_name_new: str = "", comp_str_new: str = "") -> list[dict]:
    campos = [
        ("Tipo de Atividade", "tipo_atividade", "text"),
        ("Título da Ação", "titulo", "text"),
        ("Local de Trabalho (Unidade)", "nome_unidade", "unit"),
        ("Competência", "competencia_str", "comp"),
        ("Data Realização", "data_realizacao", "text"),
        ("Público Atendido", "publico_atendido", "int"),
        ("Valor Repasse", "valor_repasse", "brl"),
        ("% Operacionalização", "percentual_operacionalizacao", "pct"),
        ("Custo Execução", "custo_execucao", "brl"),
        ("Descrição Detalhada", "descricao_detalhada", "text"),
    ]
    diffs = []
    for label, key, kind in campos:
        v_old = existente.get(key)
        if kind == "unit":
            v_new = uni_name_new
        elif kind == "comp":
            v_new = comp_str_new
        else:
            v_new = novos.get(key)
        if kind in ("brl", "pct"):
            n_old = round(float(v_old or 0.0), 2)
            n_new = round(float(v_new or 0.0), 2)
            if n_old != n_new:
                if kind == "pct":
                    diffs.append({"Campo": label, "Cadastro Existente": f"{n_old:.2f}%", "Novo Cadastro": f"{n_new:.2f}%"})
                else:
                    diffs.append({"Campo": label, "Cadastro Existente": _fmt_brl(n_old), "Novo Cadastro": _fmt_brl(n_new)})
        elif kind == "int":
            i_old = int(v_old or 0)
            i_new = int(v_new or 0)
            if i_old != i_new:
                diffs.append({"Campo": label, "Cadastro Existente": str(i_old), "Novo Cadastro": str(i_new)})
        else:
            s_old = str(v_old or "").strip()
            s_new = str(v_new or "").strip()
            if s_old != s_new:
                diffs.append({"Campo": label, "Cadastro Existente": s_old or "—", "Novo Cadastro": s_new or "—"})
    return diffs


@st.dialog("Atividade de Saúde Duplicada — Confirmar Cadastro", width="large")
def _modal_confirmar_duplicidade_atividade(contrato_id: int, dup_key: str, prefill_key: str, err_key: str, reopen_key: str):
    pend = st.session_state.get(dup_key)
    if not pend:
        st.rerun()
        return

    existente = pend["existente"]
    diffs = pend["diffs"]
    st.warning(
        f"Já existe uma atividade com este título no contrato: **{existente.get('contrato_origem') or 'outro contrato'}** ({existente['titulo']}).",
        icon="⚠️",
    )
    if diffs:
        st.markdown("##### Diferenças identificadas")
        st.dataframe(pd.DataFrame(diffs), use_container_width=True, hide_index=True)
    else:
        st.info("Os dados informados são idênticos ao cadastro já existente na base.")

    c_ok, c_back = st.columns(2)
    if c_ok.button("Confirmar e Salvar Atividade", type="primary", use_container_width=True, key=f"conf_dup_{dup_key}"):
        lancar_atividade(contrato_id, pend["comp_id"], pend["dados"])
        st.session_state.pop(dup_key, None)
        st.session_state.pop(prefill_key, None)
        st.session_state.pop(err_key, None)
        st.session_state.pop(reopen_key, None)
        st.rerun()
    if c_back.button("Voltar ao Formulário", use_container_width=True, key=f"back_dup_{dup_key}"):
        st.session_state[prefill_key] = pend["dados"]
        st.session_state.pop(dup_key, None)
        st.session_state[reopen_key] = True
        st.rerun()


@st.dialog("Atividade de Saúde", width="large")
def _modal_atividade(contrato_atual: dict, unidades: list, competencias: list, comp_atual=None, ref=None):
    scope_id = f"ativ_{ref['id'] if ref else 'novo'}"
    prefill_key = f"ativ_prefill_{scope_id}"
    err_key = f"ativ_lookup_err_{scope_id}"
    dup_key = f"ativ_dup_confirm_{scope_id}"

    uni_map = {u["nome_unidade"]: u["id"] for u in unidades}
    uni_list = ["(Geral / Rede)"] + list(uni_map.keys())
    comp_map = {"(Geral do Contrato)": None}
    for c in competencias:
        comp_map[c["competencia_str"]] = c["id"]
    comp_list = list(comp_map.keys())

    if ref is None:
        s_col1, s_col2 = st.columns([4.2, 0.8], vertical_alignment="bottom")
        titulo_busca = s_col1.text_input(
            "Buscar atividade em outros contratos (Título)",
            key=f"titulo_busca_{scope_id}",
            placeholder="Digite o título exato e clique na lupa",
        )
        if s_col2.button("🔍", key=f"btn_lupa_{scope_id}", help="Buscar atividade na base", use_container_width=True):
            if not (titulo_busca or "").strip():
                st.session_state[err_key] = "Informe um título válido para pesquisar."
                st.session_state.pop(prefill_key, None)
            else:
                encontrado = buscar_atividade_por_titulo(titulo_busca)
                if encontrado:
                    st.session_state[prefill_key] = encontrado
                    st.session_state.pop(err_key, None)
                else:
                    st.session_state.pop(prefill_key, None)
                    st.session_state[err_key] = "Nenhuma atividade encontrada para o título informado."
                    st.toast("Registro não encontrado na base!", icon="❌")

        if st.session_state.get(err_key):
            st.error(st.session_state[err_key], icon="🚨")
        elif st.session_state.get(prefill_key):
            st.success("Dados preenchidos automaticamente.", icon="✅")

    base = ref if ref else st.session_state.get(prefill_key)
    tipo_idx = TIPOS_ATIVIDADE.index(base["tipo_atividade"]) if base and base.get("tipo_atividade") in TIPOS_ATIVIDADE else 0
    u_idx = uni_list.index(ref["nome_unidade"]) if ref and ref.get("nome_unidade") in uni_list else 0
    if ref and ref.get("competencia_str") in comp_list:
        c_idx = comp_list.index(ref["competencia_str"])
    elif comp_atual and comp_atual.get("competencia_str") in comp_list:
        c_idx = comp_list.index(comp_atual["competencia_str"])
    else:
        c_idx = 0
    pct_default = float(base["percentual_operacionalizacao"]) if base else float(contrato_atual.get("percentual_operacionalizacao_padrao") or 10.0)
    form_key = f"form_modal_ativ_{scope_id}_{base.get('id', 0) if base else 0}"

    with st.form(form_key):
        c1, c2, c3, c4 = st.columns([1.2, 2, 1.5, 1.3])
        tipo = c1.selectbox("Tipo de Atividade", TIPOS_ATIVIDADE, index=tipo_idx)
        titulo = c2.text_input("Título da Ação *", value=base.get("titulo", "") if base else "")
        uni_sel = c3.selectbox("Local de Trabalho (Unidade)", uni_list, index=u_idx)
        comp_sel = c4.selectbox("Competência (Opcional)", comp_list, index=c_idx)

        c5, c6, c7, c8, c9 = st.columns(5)
        data_real = c5.text_input("Data (AAAA-MM-DD)", value=(base.get("data_realizacao") or str(date.today())) if base else str(date.today()))
        publico = c6.number_input("Público Atendido", min_value=0, step=10, value=int(base.get("publico_atendido") or 0) if base else 0)
        repasse = c7.number_input("Valor Repasse (R$)", min_value=0.0, step=100.0, value=float(base.get("valor_repasse") or 0.0) if base else 0.0)
        pct_op = c8.number_input("% Operac.", min_value=0.0, max_value=100.0, value=pct_default)
        custo = c9.number_input("Custo Execução (R$)", min_value=0.0, step=100.0, value=float(base.get("custo_execucao") or 0.0) if base else 0.0)

        desc = st.text_area("Descrição Detalhada", value=(base.get("descricao_detalhada") or "") if base else "")

        col_ok, col_cancel = st.columns(2)
        salvar = col_ok.form_submit_button("Salvar Atividade", type="primary", use_container_width=True)
        cancelar = col_cancel.form_submit_button("Cancelar", use_container_width=True)

        if cancelar:
            st.session_state.pop(dup_key, None)
            st.session_state.pop(prefill_key, None)
            st.session_state.pop(err_key, None)
            st.rerun()
        if salvar:
            if not titulo.strip():
                st.error("Informe o Título da Ação.")
            else:
                dados = {
                    "unidade_id": uni_map.get(uni_sel),
                    "tipo_atividade": tipo,
                    "titulo": titulo,
                    "data_realizacao": data_real,
                    "publico_atendido": publico,
                    "valor_repasse": repasse,
                    "percentual_operacionalizacao": pct_op,
                    "custo_execucao": custo,
                    "descricao_detalhada": desc,
                }
                sel_comp_id = comp_map[comp_sel]
                if ref is None:
                    existente = buscar_atividade_por_titulo(titulo)
                    if existente:
                        uni_name_new = "" if uni_sel == "(Geral / Rede)" else uni_sel
                        comp_str_new = "" if comp_sel == "(Geral do Contrato)" else comp_sel
                        st.session_state[dup_key] = {
                            "existente": existente,
                            "dados": dados,
                            "comp_id": sel_comp_id,
                            "diffs": _comparar_atividades(existente, dados, uni_name_new, comp_str_new),
                        }
                        st.rerun()
                    lancar_atividade(contrato_atual["id"], sel_comp_id, dados)
                else:
                    atualizar_atividade(ref["id"], sel_comp_id, dados)
                st.session_state.pop(dup_key, None)
                st.session_state.pop(prefill_key, None)
                st.session_state.pop(err_key, None)
                st.rerun()


@st.dialog("Estornar Movimentação da Folha")
def _modal_estornar_movimentacao(ref):
    st.warning(
        f"Deseja realmente estornar **{ref.get('rubrica') or ''}** ({_fmt_brl(ref.get('valor_liquido'))})?  \n"
        "A movimentação será removida e **todos os lançamentos vinculados na folha voltarão para o status `Pendente`**."
    )
    with st.form(f"form_estorno_mov_{ref['id']}"):
        motivo = st.text_input("Motivo do Estorno (opcional)")
        c1, c2 = st.columns(2)
        confirmar = c1.form_submit_button("Confirmar Estorno", type="primary", use_container_width=True)
        cancelar = c2.form_submit_button("Cancelar", use_container_width=True)
        if cancelar:
            st.rerun()
        if confirmar:
            try:
                qtd = estornar_movimentacao(ref["id"], motivo)
                st.toast(f"Estorno realizado: {qtd} lançamento(s) retornado(s) para Pendente.", icon="↩️")
                st.rerun()
            except ValueError as err:
                st.error(str(err))


@st.dialog("Confirmar Exclusão")
def _modal_excluir_atividade(ref):
    st.warning(f"Deseja realmente excluir a atividade **{ref['titulo']}** ({ref['tipo_atividade']})?")
    c1, c2 = st.columns(2)
    if c1.button("Confirmar Exclusão", type="primary", use_container_width=True, key=f"conf_del_a_{ref['id']}"):
        excluir_atividade(ref["id"])
        st.rerun()
    if c2.button("Cancelar", use_container_width=True, key=f"canc_del_a_{ref['id']}"):
        st.rerun()


def render_atividades(contrato_atual, comp_atual=None):
    unidades = listar_unidades(contrato_atual["id"])
    competencias = listar_competencias(contrato_atual["id"])
    scope_id = "ativ_novo"
    prefill_key = f"ativ_prefill_{scope_id}"
    err_key = f"ativ_lookup_err_{scope_id}"
    dup_key = f"ativ_dup_confirm_{scope_id}"
    reopen_key = f"ativ_reopen_{scope_id}"

    if st.session_state.get(dup_key):
        _modal_confirmar_duplicidade_atividade(contrato_atual["id"], dup_key, prefill_key, err_key, reopen_key)
    elif st.session_state.pop(reopen_key, False):
        _modal_atividade(contrato_atual, unidades, competencias, comp_atual, None)

    h_left, h_right = st.columns([3.5, 1.3], vertical_alignment="center")
    with h_left:
        st.subheader("Atividades de Saúde")
        st.caption("Campanhas, Eventos, Ações de Saúde e Mutirões vinculados ao contrato ativo.")
    with h_right:
        if st.button("+ Nova Atividade", type="primary", use_container_width=True, key="btn_nova_atividade"):
            st.session_state.pop(dup_key, None)
            st.session_state.pop(prefill_key, None)
            st.session_state.pop(err_key, None)
            _modal_atividade(contrato_atual, unidades, competencias, comp_atual, None)

    ativs = listar_atividades(contrato_atual["id"], None)
    if not ativs:
        st.info("Nenhuma atividade de saúde registrada para este contrato.")
        return

    col_specs = [1.2, 2.5, 1.6, 1.1, 1.2, 1.2, 1.0]
    _render_table_header(col_specs, ["Tipo", "Título", "Unidade", "Data", "Repasse", "Custo", "Ações"])

    for a in ativs:
        cols = st.columns(col_specs, vertical_alignment="center")
        cols[0].write(a["tipo_atividade"])
        cols[1].write(a["titulo"])
        cols[2].write(a.get("nome_unidade") or "Geral / Rede")
        cols[3].write(a.get("data_realizacao") or "—")
        cols[4].write(_fmt_brl(a["valor_repasse"]))
        cols[5].write(_fmt_brl(a["custo_execucao"]))
        with cols[6]:
            b1, b2 = st.columns(2)
            if b1.button("✏️", key=f"edit_a_{a['id']}", help="Editar atividade", use_container_width=True):
                _modal_atividade(contrato_atual, unidades, competencias, comp_atual, a)
            if b2.button("🗑️", key=f"del_a_{a['id']}", help="Excluir atividade", use_container_width=True):
                _modal_excluir_atividade(a)
        _render_row_divider()

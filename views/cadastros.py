from datetime import date
import pandas as pd
import streamlit as st
from services.core import (
    adicionar_unidade,
    atualizar_unidade,
    buscar_profissional_por_documento,
    buscar_unidade_por_cnes,
    excluir_contratante,
    excluir_contrato,
    excluir_profissional,
    excluir_unidade,
    listar_contratantes,
    listar_contratos,
    listar_profissionais,
    listar_unidades,
    registrar_demissao,
    salvar_contratante,
    salvar_contrato,
    salvar_dados_pessoais_profissional,
    salvar_profissional,
    salvar_vinculo_contratual,
)
from views.financeiro import render_atividades

TIPOS_CONTRATO_PF_CLT = ["CLT", "Temporário"]
TIPOS_CONTRATO_PF_PRESTADOR = ["RPA / Autônomo", "Prestador PF (Não CLT)", "Credenciado PF"]
TIPOS_CONTRATO_PJ = ["PJ / Prestação de Serviços", "Credenciado"]

TIPOS_CONTRATO_TRABALHO = TIPOS_CONTRATO_PF_CLT + TIPOS_CONTRATO_PF_PRESTADOR + TIPOS_CONTRATO_PJ


def _categoria_meta(categoria: str) -> dict:
    if categoria in ("PF", "PF_CLT", "PF_PREST"):
        return {
            "tipo_vinculo": "PF",
            "titulo": "Profissionais / Prestadores (PF)",
            "btn": "+ Novo Cadastro (PF)",
            "vinculo_desc": "Pessoa Física (PF)",
            "doc_label": "CPF *",
            "doc_col": "CPF",
            "nome_label": "Nome Completo *",
            "nome_col": "Nome",
            "tipos_ct": TIPOS_CONTRATO_PF_CLT + TIPOS_CONTRATO_PF_PRESTADOR,
            "empty_msg": "Nenhuma pessoa física (PF) cadastrada neste contrato.",
        }
    return {
        "tipo_vinculo": "PJ",
        "titulo": "Prestadores de Serviço (PJ)",
        "btn": "+ Novo Prestador (PJ)",
        "vinculo_desc": "Pessoa Jurídica (PJ)",
        "doc_label": "CNPJ *",
        "doc_col": "CNPJ",
        "nome_label": "Razão Social / Nome do Prestador *",
        "nome_col": "Razão Social / Nome",
        "tipos_ct": TIPOS_CONTRATO_PJ,
        "empty_msg": "Nenhum prestador de serviço PJ cadastrado neste contrato.",
    }


def _filtrar_por_categoria(profs: list, categoria: str) -> list:
    if categoria in ("PF", "PF_CLT", "PF_PREST"):
        return [p for p in profs if p["tipo_vinculo"] == "PF"]
    return [p for p in profs if p["tipo_vinculo"] == "PJ"]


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


# --- Modais: Contratantes ---

@st.dialog("Cadastro de Contratante", width="large")
def _modal_contratante(ref=None):
    with st.form("form_modal_contratante"):
        c1, c2, c3, c4 = st.columns([2, 1.5, 1.5, 0.7])
        nome = c1.text_input("Nome / Órgão Contratante *", value=ref["nome"] if ref else "")
        cnpj = c2.text_input("CNPJ", value=(ref["cnpj"] or "") if ref else "")
        municipio = c3.text_input("Município *", value=ref["municipio"] if ref else "")
        uf = c4.text_input("UF", value=ref["uf"] if ref else "PE")

        c5, c6, c7, c8 = st.columns(4)
        endereco = c5.text_input("Endereço", value=(ref["endereco"] or "") if ref else "")
        resp = c6.text_input("Responsável Legal", value=(ref["responsavel_legal"] or "") if ref else "")
        email = c7.text_input("E-mail", value=(ref["email"] or "") if ref else "")
        telefone = c8.text_input("Telefone", value=(ref["telefone"] or "") if ref else "")

        obs = st.text_input("Observações", value=(ref["observacoes"] or "") if ref else "")

        col_ok, col_cancel = st.columns(2)
        salvar = col_ok.form_submit_button("Salvar Contratante", type="primary", use_container_width=True)
        cancelar = col_cancel.form_submit_button("Cancelar", use_container_width=True)

        if cancelar:
            st.rerun()
        if salvar:
            if not nome.strip() or not municipio.strip():
                st.error("Informe ao menos o Nome e o Município do contratante.")
            else:
                salvar_contratante(
                    {
                        "nome": nome,
                        "cnpj": cnpj,
                        "municipio": municipio,
                        "uf": uf,
                        "endereco": endereco,
                        "responsavel_legal": resp,
                        "email": email,
                        "telefone": telefone,
                        "observacoes": obs,
                    },
                    contratante_id=ref["id"] if ref else None,
                )
                st.rerun()


@st.dialog("Confirmar Exclusão")
def _modal_excluir_contratante(ref):
    st.warning(f"Deseja realmente excluir o contratante **{ref['nome']}** ({ref['municipio']}/{ref['uf']})?")
    st.caption("Contratos já vinculados manterão uma cópia dos dados do contratante.")
    c1, c2 = st.columns(2)
    if c1.button("Confirmar Exclusão", type="primary", use_container_width=True, key=f"conf_del_ct_{ref['id']}"):
        excluir_contratante(ref["id"])
        st.rerun()
    if c2.button("Cancelar", use_container_width=True, key=f"canc_del_ct_{ref['id']}"):
        st.rerun()


def render_contratantes():
    h_left, h_right = st.columns([3.5, 1.2], vertical_alignment="center")
    with h_left:
        st.subheader("Cadastro de Contratantes")
        st.caption("Cadastre os contratantes para facilitar a criação de novos contratos. Os dados podem ser ajustados individualmente em cada contrato.")
    with h_right:
        if st.button("+ Novo Contratante", type="primary", use_container_width=True, key="btn_novo_contratante"):
            _modal_contratante(None)

    contratantes = listar_contratantes()
    if not contratantes:
        st.info("Nenhum contratante cadastrado ainda.")
        return

    col_specs = [2.6, 1.6, 1.4, 1.8, 1.3, 1.0]
    _render_table_header(col_specs, ["Nome / Órgão", "CNPJ", "Município/UF", "Responsável Legal", "Telefone", "Ações"])

    for ct in contratantes:
        cols = st.columns(col_specs, vertical_alignment="center")
        cols[0].write(ct["nome"])
        cols[1].write(ct["cnpj"] or "—")
        cols[2].write(f"{ct['municipio']}/{ct['uf']}")
        cols[3].write(ct["responsavel_legal"] or "—")
        cols[4].write(ct["telefone"] or "—")
        with cols[5]:
            a1, a2 = st.columns(2)
            if a1.button("✏️", key=f"edit_ct_{ct['id']}", help="Editar contratante", use_container_width=True):
                _modal_contratante(ct)
            if a2.button("🗑️", key=f"del_ct_{ct['id']}", help="Excluir contratante", use_container_width=True):
                _modal_excluir_contratante(ct)
        _render_row_divider()


# --- Modais: Contratos ---

@st.dialog("Cadastro de Contrato", width="large")
def _modal_contrato(ref=None):
    contratantes = listar_contratantes()
    ct_options = {"(Preenchimento manual)": None}
    for ct in contratantes:
        ct_options[f"{ct['nome']} — {ct['municipio']}/{ct['uf']} ({ct['cnpj'] or 'sem CNPJ'})"] = ct

    default_ct_idx = 0
    if ref and ref.get("contratante_id"):
        for idx, ct in enumerate(ct_options.values()):
            if ct and ct["id"] == ref["contratante_id"]:
                default_ct_idx = idx
                break

    sel_base_label = st.selectbox(
        "Selecionar Contratante (preenchimento automático editável)",
        list(ct_options.keys()),
        index=default_ct_idx,
        key=f"modal_sel_base_ct_{ref['id'] if ref else 'novo'}",
    )
    ct_sugerido = ct_options[sel_base_label]

    if ref and (not ct_sugerido or ct_sugerido["id"] == ref.get("contratante_id")):
        init_ct_nome = ref["contratante_nome"]
        init_ct_cnpj = ref["cnpj_contratante"] or ""
        init_mun = ref["municipio"]
        init_uf = ref["uf"]
        init_ct_id = ref.get("contratante_id")
    elif ct_sugerido:
        init_ct_nome = ct_sugerido["nome"]
        init_ct_cnpj = ct_sugerido["cnpj"] or ""
        init_mun = ct_sugerido["municipio"]
        init_uf = ct_sugerido["uf"] or "PE"
        init_ct_id = ct_sugerido["id"]
    else:
        init_ct_nome = ref["contratante_nome"] if ref else ""
        init_ct_cnpj = (ref["cnpj_contratante"] or "") if ref else ""
        init_mun = ref["municipio"] if ref else ""
        init_uf = ref["uf"] if ref else "PE"
        init_ct_id = ref.get("contratante_id") if ref else None

    with st.form("form_modal_contrato"):
        c1, c2, c3 = st.columns([2, 1, 0.7])
        titulo_contrato = c1.text_input(
            "Identificação / Título do Contrato *",
            value=ref["titulo_contrato"] if ref else (f"Contrato — {init_mun}/{init_uf}" if init_mun else ""),
            placeholder="Ex: Contrato nº 014/2026 — Toritama/PE",
        )
        status_ct = c2.selectbox(
            "Status",
            ["Ativo", "Suspenso", "Encerrado"],
            index=["Ativo", "Suspenso", "Encerrado"].index(ref["status"]) if ref and ref.get("status") in ["Ativo", "Suspenso", "Encerrado"] else 0,
        )
        uf = c3.text_input("UF *", value=init_uf)

        c4, c5, c6 = st.columns([2, 1.5, 1.5])
        contratante_nome = c4.text_input("Órgão Contratante (neste contrato) *", value=init_ct_nome)
        cnpj_cont = c5.text_input("CNPJ Contratante (neste contrato)", value=init_ct_cnpj)
        municipio = c6.text_input("Município *", value=init_mun)

        c7, c8 = st.columns([2, 1])
        executora = c7.text_input("Entidade Executora", value=ref["executora"] if ref else "INOVAS PE - Instituto de Inovação e Assistência em Saúde de Pernambuco")
        cnpj_exec = c8.text_input("CNPJ Executora", value=ref["cnpj_executora"] if ref else "05.391.279/0001-03")

        c9, c10, c11 = st.columns(3)
        instrumento = c9.text_input("Instrumento / Nº Contrato", value=(ref["instrumento_contrato"] or "") if ref else "")
        processo = c10.text_input("Processo Licitatório", value=(ref["processo_licitatorio"] or "") if ref else "")
        credenc = c11.text_input("Credenciamento", value=(ref["credenciamento"] or "") if ref else "")

        c12, c13, c14, c15 = st.columns(4)
        vig_ini = c12.text_input("Vigência Início", value=(ref["vigencia_inicio"] or "") if ref else "")
        vig_fim = c13.text_input("Vigência Fim", value=(ref["vigencia_fim"] or "") if ref else "")
        val_global = c14.number_input("Valor Global (R$)", min_value=0.0, value=float(ref["valor_global"]) if ref else 0.0)
        pct_padrao = c15.number_input("% Operac. Padrão", min_value=0.0, max_value=100.0, value=float(ref["percentual_operacionalizacao_padrao"]) if ref else 10.0)

        c16, c17, c18, c19 = st.columns(4)
        cc = c16.text_input("Conta Corrente", value=(ref["conta_corrente"] or "") if ref else "")
        ca = c17.text_input("Conta Aplicação", value=(ref["conta_aplicacao"] or "") if ref else "")
        resp_tec = c18.text_input("Responsável Técnico", value=(ref["responsavel_tecnico"] or "") if ref else "")
        reg_prof = c19.text_input("Registro Profissional", value=(ref["registro_profissional"] or "") if ref else "")

        col_ok, col_cancel = st.columns(2)
        salvar = col_ok.form_submit_button("Salvar Contrato", type="primary", use_container_width=True)
        cancelar = col_cancel.form_submit_button("Cancelar", use_container_width=True)

        if cancelar:
            st.rerun()
        if salvar:
            if not titulo_contrato.strip() or not contratante_nome.strip() or not municipio.strip():
                st.error("Preencha Título do Contrato, Órgão Contratante e Município.")
            else:
                salvar_contrato(
                    {
                        "contratante_id": init_ct_id,
                        "titulo_contrato": titulo_contrato,
                        "contratante_nome": contratante_nome,
                        "cnpj_contratante": cnpj_cont,
                        "municipio": municipio,
                        "uf": uf,
                        "executora": executora,
                        "cnpj_executora": cnpj_exec,
                        "instrumento_contrato": instrumento,
                        "processo_licitatorio": processo,
                        "credenciamento": credenc,
                        "vigencia_inicio": vig_ini,
                        "vigencia_fim": vig_fim,
                        "valor_global": val_global,
                        "percentual_operacionalizacao_padrao": pct_padrao,
                        "conta_corrente": cc,
                        "conta_aplicacao": ca,
                        "responsavel_tecnico": resp_tec,
                        "registro_profissional": reg_prof,
                        "status": status_ct,
                    },
                    contrato_id=ref["id"] if ref else None,
                )
                st.rerun()


@st.dialog("Confirmar Exclusão")
def _modal_excluir_contrato(ref):
    st.warning(f"Deseja realmente excluir o contrato **{ref['titulo_contrato']}**?")
    st.caption("Todas as unidades, profissionais, competências, folhas e movimentações vinculadas a este contrato serão removidas.")
    c1, c2 = st.columns(2)
    if c1.button("Confirmar Exclusão", type="primary", use_container_width=True, key=f"conf_del_c_{ref['id']}"):
        excluir_contrato(ref["id"])
        if st.session_state.get("contrato_id") == ref["id"]:
            st.session_state.pop("contrato_id", None)
            st.session_state.pop("comp_id", None)
        st.rerun()
    if c2.button("Cancelar", use_container_width=True, key=f"canc_del_c_{ref['id']}"):
        st.rerun()


def render_contratos(contrato_atual):
    h_left, h_right = st.columns([3.5, 1.2], vertical_alignment="center")
    with h_left:
        st.subheader("Gestão de Contratos")
        st.caption("Um mesmo contratante pode possuir vários contratos. Ao criar ou editar, selecione um contratante cadastrado e ajuste os dados conforme necessário.")
    with h_right:
        if st.button("+ Novo Contrato", type="primary", use_container_width=True, key="btn_novo_contrato"):
            _modal_contrato(None)

    contratos = listar_contratos()
    if not contratos:
        st.info("Nenhum contrato cadastrado ainda.")
        return

    col_specs = [2.4, 2.3, 1.3, 1.6, 1.3, 0.9, 1.0]
    _render_table_header(col_specs, ["Título do Contrato", "Contratante", "Município/UF", "Vigência", "Valor Global", "Status", "Ações"])

    for c in contratos:
        cols = st.columns(col_specs, vertical_alignment="center")
        cols[0].write(c["titulo_contrato"])
        cols[1].write(c["contratante_nome"])
        cols[2].write(f"{c['municipio']}/{c['uf']}")
        vig = f"{c['vigencia_inicio'] or '—'} a {c['vigencia_fim'] or '—'}"
        cols[3].write(vig)
        cols[4].write(_fmt_brl(c["valor_global"]))
        cols[5].write(c["status"])
        with cols[6]:
            a1, a2 = st.columns(2)
            if a1.button("✏️", key=f"edit_c_{c['id']}", help="Editar contrato", use_container_width=True):
                _modal_contrato(c)
            if a2.button("🗑️", key=f"del_c_{c['id']}", help="Excluir contrato", use_container_width=True):
                _modal_excluir_contrato(c)
        _render_row_divider()


# --- Modais: Unidades / Locais de Trabalho ---

def _comparar_unidades(existente: dict, novos: dict) -> list[dict]:
    campos = [
        ("Código Unidade", "cod_unidade"),
        ("Nome da Unidade", "nome_unidade"),
        ("Nível de Atenção", "nivel_atencao"),
        ("CNES", "cnes"),
        ("Endereço / Bairro", "endereco_bairro"),
        ("Responsável Local", "responsavel_local"),
        ("Status", "status"),
    ]
    diffs = []
    for label, key in campos:
        s_old = str(existente.get(key) or "").strip()
        s_new = str(novos.get(key) or "").strip()
        if s_old != s_new:
            diffs.append({"Campo": label, "Cadastro Existente": s_old or "—", "Novo Cadastro": s_new or "—"})
    return diffs


@st.dialog("Local de Trabalho Duplicado — Confirmar Cadastro", width="large")
def _modal_confirmar_duplicidade_unidade(contrato_id: int, dup_key: str, prefill_key: str, err_key: str, reopen_key: str):
    pend = st.session_state.get(dup_key)
    if not pend:
        st.rerun()
        return

    existente = pend["existente"]
    diffs = pend["diffs"]
    st.warning(
        f"Este CNES já está cadastrado no contrato: **{existente.get('contrato_origem') or 'outro contrato'}** ({existente['nome_unidade']}).",
        icon="⚠️",
    )
    if diffs:
        st.markdown("##### Diferenças identificadas")
        st.dataframe(pd.DataFrame(diffs), use_container_width=True, hide_index=True)
    else:
        st.info("Os dados informados são idênticos ao cadastro já existente na base.")

    c_ok, c_back = st.columns(2)
    if c_ok.button("Confirmar e Salvar Unidade", type="primary", use_container_width=True, key=f"conf_dup_{dup_key}"):
        adicionar_unidade(contrato_id, pend["dados"])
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


@st.dialog("Local de Trabalho (Unidade Assistencial)", width="large")
def _modal_unidade(contrato_id: int, ref=None):
    scope_id = f"uni_{ref['id'] if ref else 'novo'}"
    prefill_key = f"uni_prefill_{scope_id}"
    err_key = f"uni_lookup_err_{scope_id}"
    dup_key = f"uni_dup_confirm_{scope_id}"

    if ref is None:
        s_col1, s_col2 = st.columns([4.2, 0.8], vertical_alignment="bottom")
        cnes_busca = s_col1.text_input(
            "Buscar dados em outros contratos (CNES)",
            key=f"cnes_busca_{scope_id}",
            placeholder="Digite o CNES e clique na lupa",
        )
        if s_col2.button("🔍", key=f"btn_lupa_{scope_id}", help="Buscar CNES na base", use_container_width=True):
            digits = "".join(ch for ch in (cnes_busca or "") if ch.isdigit())
            if not digits:
                st.session_state[err_key] = "Informe um CNES válido para pesquisar."
                st.session_state.pop(prefill_key, None)
            else:
                encontrado = buscar_unidade_por_cnes(cnes_busca)
                if encontrado:
                    st.session_state[prefill_key] = encontrado
                    st.session_state.pop(err_key, None)
                else:
                    st.session_state.pop(prefill_key, None)
                    st.session_state[err_key] = "Nenhuma unidade encontrada para o CNES informado."
                    st.toast("Registro não encontrado na base!", icon="❌")

        if st.session_state.get(err_key):
            st.error(st.session_state[err_key], icon="🚨")
        elif st.session_state.get(prefill_key):
            st.success("Dados preenchidos automaticamente.", icon="✅")

    base = ref if ref else st.session_state.get(prefill_key)
    form_key = f"form_modal_unidade_{scope_id}_{base.get('id', 0) if base else 0}"

    with st.form(form_key):
        c1, c2, c3 = st.columns(3)
        cod = c1.text_input("Código Unidade", value=(base.get("cod_unidade") or "") if base else "")
        nome_u = c2.text_input("Nome da Unidade *", value=base.get("nome_unidade", "") if base else "")
        nivel = c3.text_input("Nível de Atenção", value=(base.get("nivel_atencao") or "") if base else "")
        c4, c5, c6, c7 = st.columns([1.2, 2, 1.6, 1])
        cnes = c4.text_input("CNES", value=(base.get("cnes") or "") if base else "")
        end = c5.text_input("Endereço / Bairro", value=(base.get("endereco_bairro") or "") if base else "")
        resp = c6.text_input("Responsável Local", value=(base.get("responsavel_local") or "") if base else "")
        status_u = c7.selectbox("Status", ["Ativa", "Inativa"], index=0 if not base or base.get("status", "Ativa") == "Ativa" else 1)

        col_ok, col_cancel = st.columns(2)
        salvar = col_ok.form_submit_button("Salvar Unidade", type="primary", use_container_width=True)
        cancelar = col_cancel.form_submit_button("Cancelar", use_container_width=True)

        if cancelar:
            st.session_state.pop(dup_key, None)
            st.session_state.pop(prefill_key, None)
            st.session_state.pop(err_key, None)
            st.rerun()
        if salvar:
            if not nome_u.strip():
                st.error("Informe o nome da unidade.")
            else:
                dados = {
                    "cod_unidade": cod,
                    "nome_unidade": nome_u,
                    "nivel_atencao": nivel,
                    "cnes": cnes,
                    "endereco_bairro": end,
                    "responsavel_local": resp,
                    "status": status_u,
                }
                if ref is None:
                    existente = buscar_unidade_por_cnes(cnes)
                    if existente:
                        st.session_state[dup_key] = {
                            "existente": existente,
                            "dados": dados,
                            "diffs": _comparar_unidades(existente, dados),
                        }
                        st.rerun()
                    adicionar_unidade(contrato_id, dados)
                else:
                    atualizar_unidade(ref["id"], dados)
                st.session_state.pop(dup_key, None)
                st.session_state.pop(prefill_key, None)
                st.session_state.pop(err_key, None)
                st.rerun()


@st.dialog("Confirmar Exclusão")
def _modal_excluir_unidade(ref):
    st.warning(f"Deseja realmente excluir a unidade **{ref['nome_unidade']}**?")
    c1, c2 = st.columns(2)
    if c1.button("Confirmar Exclusão", type="primary", use_container_width=True, key=f"conf_del_u_{ref['id']}"):
        excluir_unidade(ref["id"])
        st.rerun()
    if c2.button("Cancelar", use_container_width=True, key=f"canc_del_u_{ref['id']}"):
        st.rerun()


def render_unidades_contrato(contrato_atual):
    scope_id = "uni_novo"
    prefill_key = f"uni_prefill_{scope_id}"
    err_key = f"uni_lookup_err_{scope_id}"
    dup_key = f"uni_dup_confirm_{scope_id}"
    reopen_key = f"uni_reopen_{scope_id}"

    if st.session_state.get(dup_key):
        _modal_confirmar_duplicidade_unidade(contrato_atual["id"], dup_key, prefill_key, err_key, reopen_key)
    elif st.session_state.pop(reopen_key, False):
        _modal_unidade(contrato_atual["id"], None)

    h_left, h_right = st.columns([3.5, 1.2], vertical_alignment="center")
    with h_left:
        st.subheader("Locais de Trabalho")
        st.caption("Unidades assistenciais vinculadas ao contrato ativo.")
    with h_right:
        if st.button("+ Nova Unidade", type="primary", use_container_width=True, key="btn_nova_unidade"):
            st.session_state.pop(dup_key, None)
            st.session_state.pop(prefill_key, None)
            st.session_state.pop(err_key, None)
            _modal_unidade(contrato_atual["id"], None)

    unidades = listar_unidades(contrato_atual["id"])
    if not unidades:
        st.info("Nenhum local de trabalho cadastrado para este contrato.")
        return

    col_specs = [1.0, 2.6, 1.8, 1.1, 1.6, 0.9, 1.0]
    _render_table_header(col_specs, ["Código", "Nome da Unidade", "Nível de Atenção", "CNES", "Responsável", "Status", "Ações"])

    for u in unidades:
        cols = st.columns(col_specs, vertical_alignment="center")
        cols[0].write(u["cod_unidade"] or "—")
        cols[1].write(u["nome_unidade"])
        cols[2].write(u["nivel_atencao"] or "—")
        cols[3].write(u["cnes"] or "—")
        cols[4].write(u["responsavel_local"] or "—")
        cols[5].write(u["status"] or "Ativa")
        with cols[6]:
            a1, a2 = st.columns(2)
            if a1.button("✏️", key=f"edit_u_{u['id']}", help="Editar unidade", use_container_width=True):
                _modal_unidade(contrato_atual["id"], u)
            if a2.button("🗑️", key=f"del_u_{u['id']}", help="Excluir unidade", use_container_width=True):
                _modal_excluir_unidade(u)
        _render_row_divider()


# --- Modais: Profissionais (PF) e Prestadores de Serviço (PJ) ---

def _comparar_profissionais(existente: dict, novos: dict) -> list[dict]:
    """Compara todos os campos pessoais, profissionais e bancários entre o cadastro existente e o novo."""
    campos = [
        ("Nome / Razão Social", "nome_completo"),
        ("CPF / CNPJ", "cpf_cnpj"),
        ("Conselho / UF", "conselho_uf"),
        ("Telefone", "telefone"),
        ("E-mail", "email"),
        ("Endereço", "endereco"),
        ("Banco", "banco"),
        ("Agência", "agencia"),
        ("Conta", "conta"),
        ("Tipo de Conta", "tipo_conta"),
        ("Chave PIX", "chave_pix"),
        ("Observações", "observacoes_pessoais"),
    ]
    diffs = []
    for label, key in campos:
        s_old = str(existente.get(key) or "").strip()
        s_new = str(novos.get(key) or "").strip()
        if s_old != s_new:
            diffs.append({"Campo": label, "Cadastro Existente": s_old or "—", "Novo Cadastro": s_new or "—"})
    return diffs


@st.dialog("Cadastro Duplicado — Confirmar Alterações", width="large")
def _modal_confirmar_duplicidade(contrato_id: int, categoria: str, dup_key: str, prefill_key: str, err_key: str, reopen_key: str):
    meta = _categoria_meta(categoria)
    pend = st.session_state.get(dup_key)
    if not pend:
        st.rerun()
        return

    existente = pend["existente"]
    diffs = pend["diffs"]
    st.warning(
        f"Este {meta['doc_col'].replace(' *', '')} já está cadastrado no contrato: "
        f"**{existente.get('contrato_origem') or 'outro contrato'}** ({existente['nome_completo']}).",
        icon="⚠️",
    )
    if diffs:
        st.markdown("##### Diferenças identificadas")
        st.dataframe(pd.DataFrame(diffs), use_container_width=True, hide_index=True)
    else:
        st.info("Os dados informados são idênticos ao cadastro já existente na base.")

    c_ok, c_back = st.columns(2)
    if c_ok.button("Confirmar e Salvar Cadastro", type="primary", use_container_width=True, key=f"conf_dup_{dup_key}"):
        salvar_dados_pessoais_profissional(contrato_id, pend["dados"], prof_id=None)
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


@st.dialog("Cadastro de Profissional / Prestador", width="large")
def _modal_profissional(contrato_id: int, categoria: str, ref=None, key_prefix: str = ""):
    meta = _categoria_meta(categoria)
    scope_id = f"{key_prefix}_{categoria}_{ref['id'] if ref else 'novo'}"
    prefill_key = f"prof_prefill_{scope_id}"
    err_key = f"prof_lookup_err_{scope_id}"
    dup_key = f"prof_dup_confirm_{scope_id}"

    st.caption(f"Categoria: **{meta['vinculo_desc']}** — _Dados pessoais e profissionais._")

    if ref is None:
        s_col1, s_col2 = st.columns([4.2, 0.8], vertical_alignment="bottom")
        doc_busca = s_col1.text_input(
            f"Buscar dados em outros contratos ({meta['doc_col'].replace(' *', '')})",
            key=f"doc_busca_{scope_id}",
            placeholder="Digite o CPF ou CNPJ e clique na lupa",
        )
        if s_col2.button("🔍", key=f"btn_lupa_{scope_id}", help="Buscar CPF/CNPJ na base", use_container_width=True):
            digits = "".join(ch for ch in (doc_busca or "") if ch.isdigit())
            if not digits:
                st.session_state[err_key] = "Informe um CPF ou CNPJ válido para pesquisar."
                st.session_state.pop(prefill_key, None)
            else:
                encontrado = buscar_profissional_por_documento(doc_busca)
                if encontrado:
                    st.session_state[prefill_key] = encontrado
                    st.session_state.pop(err_key, None)
                else:
                    st.session_state.pop(prefill_key, None)
                    st.session_state[err_key] = f"Nenhum registro encontrado para o {meta['doc_col'].replace(' *', '')} informado."
                    st.toast("Registro não encontrado na base!", icon="❌")

        if st.session_state.get(err_key):
            st.error(st.session_state[err_key], icon="🚨")
        elif st.session_state.get(prefill_key):
            st.success("Dados preenchidos automaticamente.", icon="✅")

    base = ref if ref else st.session_state.get(prefill_key)
    form_key = f"form_modal_prof_{scope_id}_{base.get('id', 0) if base else 0}"

    with st.form(form_key):
        c1, c2, c3 = st.columns([2, 1.3, 1.3])
        nome = c1.text_input(meta["nome_label"], value=base.get("nome_completo", "") if base else "")
        cpf_cnpj = c2.text_input(meta["doc_label"], value=(base.get("cpf_cnpj") or "") if base else "")
        conselho = c3.text_input("Conselho / UF (ex: CRM-PE 0000)", value=(base.get("conselho_uf") or "") if base else "")

        c4, c5 = st.columns(2)
        telefone = c4.text_input("Telefone", value=(base.get("telefone") or "") if base else "")
        email = c5.text_input("E-mail", value=(base.get("email") or "") if base else "")

        endereco = st.text_input("Endereço", value=(base.get("endereco") or "") if base else "")

        st.markdown("##### Dados Bancários")
        tipos_conta = ["", "Corrente", "Poupança", "Salário", "Pagamento"]
        tc_val = (base.get("tipo_conta") or "") if base else ""
        tc_idx = tipos_conta.index(tc_val) if tc_val in tipos_conta else 0
        b1, b2, b3, b4 = st.columns([1.8, 1.0, 1.2, 1.2])
        banco = b1.text_input("Banco", value=(base.get("banco") or "") if base else "")
        agencia = b2.text_input("Agência", value=(base.get("agencia") or "") if base else "")
        conta = b3.text_input("Conta", value=(base.get("conta") or "") if base else "")
        tipo_conta = b4.selectbox("Tipo de Conta", tipos_conta, index=tc_idx)
        chave_pix = st.text_input("Chave PIX", value=(base.get("chave_pix") or "") if base else "")

        obs_pessoais = st.text_area("Observações Pessoais / Profissionais", value=(base.get("observacoes_pessoais") or "") if base else "")

        col_ok, col_cancel = st.columns(2)
        salvar = col_ok.form_submit_button("Salvar", type="primary", use_container_width=True)
        cancelar = col_cancel.form_submit_button("Cancelar", use_container_width=True)

        if cancelar:
            st.session_state.pop(dup_key, None)
            st.session_state.pop(prefill_key, None)
            st.session_state.pop(err_key, None)
            st.rerun()
        if salvar:
            if not nome.strip():
                st.error("Informe o Nome / Razão Social.")
            else:
                dados = {
                    "nome_completo": nome,
                    "cpf_cnpj": cpf_cnpj,
                    "conselho_uf": conselho,
                    "telefone": telefone,
                    "email": email,
                    "endereco": endereco,
                    "banco": banco,
                    "agencia": agencia,
                    "conta": conta,
                    "tipo_conta": tipo_conta,
                    "chave_pix": chave_pix,
                    "observacoes_pessoais": obs_pessoais,
                    "tipo_vinculo": meta["tipo_vinculo"],
                }
                if ref is None:
                    existente = buscar_profissional_por_documento(cpf_cnpj)
                    if existente:
                        st.session_state[dup_key] = {
                            "existente": existente,
                            "dados": dados,
                            "diffs": _comparar_profissionais(existente, dados),
                        }
                        st.rerun()
                salvar_dados_pessoais_profissional(contrato_id, dados, prof_id=ref["id"] if ref else None)
                st.session_state.pop(dup_key, None)
                st.session_state.pop(prefill_key, None)
                st.session_state.pop(err_key, None)
                st.rerun()


@st.dialog("Confirmar Exclusão")
def _modal_excluir_profissional(ref):
    st.warning(f"Deseja realmente excluir **{ref['nome_completo']}** ({ref.get('cpf_cnpj') or 'sem doc.'})?")
    st.caption("Lançamentos de folha vinculados a este registro também serão removidos.")
    c1, c2 = st.columns(2)
    if c1.button("Confirmar Exclusão", type="primary", use_container_width=True, key=f"conf_del_p_{ref['id']}"):
        excluir_profissional(ref["id"])
        st.rerun()
    if c2.button("Cancelar", use_container_width=True, key=f"canc_del_p_{ref['id']}"):
        st.rerun()


def render_profissionais_vinculo(contrato_atual, categoria: str, key_prefix: str):
    meta = _categoria_meta(categoria)

    if not contrato_atual:
        st.info("Selecione um contrato ativo na página **Início** para gerenciar este cadastro.")
        return

    scope_id = f"{key_prefix}_{categoria}_novo"
    prefill_key = f"prof_prefill_{scope_id}"
    err_key = f"prof_lookup_err_{scope_id}"
    dup_key = f"prof_dup_confirm_{scope_id}"
    reopen_key = f"prof_reopen_{scope_id}"

    if st.session_state.get(dup_key):
        _modal_confirmar_duplicidade(contrato_atual["id"], categoria, dup_key, prefill_key, err_key, reopen_key)
    elif st.session_state.pop(reopen_key, False):
        _modal_profissional(contrato_atual["id"], categoria, None, key_prefix=key_prefix)

    h_left, h_right = st.columns([3.5, 1.4], vertical_alignment="center")
    with h_left:
        st.markdown(f"#### {meta['titulo']}")
        st.caption("Informações pessoais e profissionais. Dados de função, local de trabalho, salário e contrato são definidos em **Admissões & Demissões**.")
    with h_right:
        if st.button(meta["btn"], type="primary", use_container_width=True, key=f"btn_novo_{key_prefix}"):
            st.session_state.pop(dup_key, None)
            st.session_state.pop(prefill_key, None)
            st.session_state.pop(err_key, None)
            _modal_profissional(contrato_atual["id"], categoria, None, key_prefix=key_prefix)

    profs = _filtrar_por_categoria(listar_profissionais(contrato_atual["id"]), categoria)
    if not profs:
        st.info(meta["empty_msg"])
        return

    col_specs = [2.6, 1.5, 1.4, 1.4, 2.0, 1.0]
    _render_table_header(
        col_specs,
        [meta["nome_col"], meta["doc_col"], "Conselho / UF", "Telefone", "E-mail", "Ações"],
    )

    for p in profs:
        cols = st.columns(col_specs, vertical_alignment="center")
        cols[0].write(p["nome_completo"])
        cols[1].write(p.get("cpf_cnpj") or "—")
        cols[2].write(p.get("conselho_uf") or "—")
        cols[3].write(p.get("telefone") or "—")
        cols[4].write(p.get("email") or "—")
        with cols[5]:
            a1, a2 = st.columns(2)
            if a1.button("✏️", key=f"edit_{key_prefix}_{p['id']}", help="Editar", use_container_width=True):
                _modal_profissional(contrato_atual["id"], categoria, p, key_prefix=key_prefix)
            if a2.button("🗑️", key=f"del_{key_prefix}_{p['id']}", help="Excluir", use_container_width=True):
                _modal_excluir_profissional(p)
        _render_row_divider()


def render_menu_cadastros(contrato_atual):
    st.subheader("Central de Cadastros")

    if contrato_atual:
        st.caption("Cadastros vinculados ao contrato ativo. Para gerenciar contratantes e contratos, clique em **Sair do Contrato**.")
        tab_uni, tab_ativ, tab_pf, tab_pj = st.tabs([
            "Locais de Trabalho",
            "Atividades de Saúde",
            "Pessoa Física (PF)",
            "Pessoa Jurídica (PJ)",
        ])
        with tab_uni:
            render_unidades_contrato(contrato_atual)
        with tab_ativ:
            render_atividades(contrato_atual)
        with tab_pf:
            render_profissionais_vinculo(contrato_atual, "PF", "cad_pf")
        with tab_pj:
            render_profissionais_vinculo(contrato_atual, "PJ", "cad_pj")
    else:
        st.caption("Gerencie contratantes e contratos. Para acessar os cadastros operacionais, entre em um contrato na página **Início**.")
        tab_ct, tab_contratos = st.tabs([
            "Contratantes",
            "Contratos",
        ])
        with tab_ct:
            render_contratantes()
        with tab_contratos:
            render_contratos(None)


def render_profissionais(contrato_atual):
    st.subheader("Recursos Humanos & Contratos de Trabalho")
    tab_pf, tab_pj = st.tabs([
        "Pessoa Física (PF)",
        "Pessoa Jurídica (PJ)",
    ])
    with tab_pf:
        render_profissionais_vinculo(contrato_atual, "PF", "rh_pf")
    with tab_pj:
        render_profissionais_vinculo(contrato_atual, "PJ", "rh_pj")


def _rh_meta(modo: str) -> dict:
    if modo == "CLT":
        return {
            "titulo": "Contratos CLT",
            "subtitulo": "Admissões, contratos de trabalho CLT / temporários e demissões.",
            "btn": "+ Nova Admissão CLT",
            "tipo_vinculo": "PF",
            "tipos_ct": TIPOS_CONTRATO_PF_CLT,
            "pct_padrao": 11.0,
            "is_clt": True,
            "is_pf": True,
            "val_col": "Salário Base",
            "dt_col": "Admissão",
            "empty_msg": "Nenhum contrato CLT / temporário registrado neste contrato.",
            "no_people_msg": "Nenhuma Pessoa Física (PF) cadastrada. Cadastre primeiro em **Cadastros → Pessoa Física (PF)**.",
        }
    if modo == "PF_PREST":
        return {
            "titulo": "Contratos PF",
            "subtitulo": "Contratos de prestação de serviço Pessoa Física (não CLT / autônomo / RPA) e encerramentos.",
            "btn": "+ Novo Contrato PF",
            "tipo_vinculo": "PF",
            "tipos_ct": TIPOS_CONTRATO_PF_PRESTADOR,
            "pct_padrao": 11.0,
            "is_clt": False,
            "is_pf": True,
            "val_col": "Valor Base",
            "dt_col": "Início",
            "empty_msg": "Nenhum contrato de prestação de serviço PF registrado neste contrato.",
            "no_people_msg": "Nenhuma Pessoa Física (PF) cadastrada. Cadastre primeiro em **Cadastros → Pessoa Física (PF)**.",
        }
    return {
        "titulo": "Contratos PJ",
        "subtitulo": "Contratos de prestação de serviço Pessoa Jurídica (PJ) e encerramentos.",
        "btn": "+ Novo Contrato PJ",
        "tipo_vinculo": "PJ",
        "tipos_ct": TIPOS_CONTRATO_PJ,
        "pct_padrao": 15.0,
        "is_clt": False,
        "is_pf": False,
        "val_col": "Valor Base",
        "dt_col": "Início",
        "empty_msg": "Nenhum contrato PJ registrado neste contrato.",
        "no_people_msg": "Nenhuma Pessoa Jurídica (PJ) cadastrada. Cadastre primeiro em **Cadastros → Pessoa Jurídica (PJ)**.",
    }


def _tem_contrato_registrado(p: dict) -> bool:
    tipo_ct = (p.get("tipo_contrato_trabalho") or "").strip()
    func = (p.get("funcao") or "").strip()
    return bool(tipo_ct) and (bool(p.get("data_admissao")) or (bool(func) and func != "A definir"))


def _filtrar_contratos_rh(profs: list, modo: str) -> list:
    if modo == "CLT":
        return [
            p for p in profs
            if p["tipo_vinculo"] == "PF" and _tem_contrato_registrado(p) and p.get("tipo_contrato_trabalho") in TIPOS_CONTRATO_PF_CLT
        ]
    if modo == "PF_PREST":
        return [
            p for p in profs
            if p["tipo_vinculo"] == "PF" and _tem_contrato_registrado(p) and p.get("tipo_contrato_trabalho") in TIPOS_CONTRATO_PF_PRESTADOR
        ]
    return [
        p for p in profs
        if p["tipo_vinculo"] == "PJ" and _tem_contrato_registrado(p)
    ]


@st.dialog("Admissão / Contrato de Trabalho ou Prestação de Serviços", width="large")
def _modal_admissao_contrato(contrato_id: int, modo: str, profs_disponiveis: list, unidades: list, ref=None):
    meta = _rh_meta(modo)
    uni_map = {u["nome_unidade"]: u["id"] for u in unidades}
    uni_list = ["(Sem unidade)"] + list(uni_map.keys())
    ordenados = sorted(profs_disponiveis, key=lambda p: (1 if _tem_contrato_registrado(p) else 0, p["nome_completo"]))
    p_map = {}
    for p in ordenados:
        tag = f"Atual: {p['tipo_contrato_trabalho']}" if _tem_contrato_registrado(p) else "Sem contrato"
        p_map[f"{p['nome_completo']} ({p.get('cpf_cnpj') or 'sem doc.'}) — {tag}"] = p
    p_labels = list(p_map.keys())

    if ref:
        sel_prof = ref
        st.markdown(f"**{meta['titulo']}:** {ref['nome_completo']}")
    else:
        p_sel = st.selectbox("Profissional / Prestador *", p_labels, key=f"modal_adm_prof_sel_{modo}")
        sel_prof = p_map[p_sel]

    tipos_ct = meta["tipos_ct"]
    u_idx = uni_list.index(sel_prof["nome_unidade"]) if sel_prof.get("nome_unidade") in uni_list else 0
    ct_idx = tipos_ct.index(sel_prof["tipo_contrato_trabalho"]) if sel_prof.get("tipo_contrato_trabalho") in tipos_ct else 0
    st_list = ["Ativo", "Afastado", "Demitido"]
    st_idx = st_list.index(sel_prof["status_vinculo"]) if sel_prof.get("status_vinculo") in st_list else 0
    pct_default = float(sel_prof["percentual_imposto"]) if sel_prof.get("percentual_imposto") is not None else meta["pct_padrao"]

    with st.form(f"form_modal_adm_{modo}_{sel_prof['id']}"):
        c1, c2, c3 = st.columns([2, 1.8, 1])
        funcao = c1.text_input("Função / Especialidade *", value="" if sel_prof.get("funcao") == "A definir" else (sel_prof.get("funcao") or ""))
        uni_sel = c2.selectbox("Local de Trabalho (Unidade)", uni_list, index=u_idx)
        pct_imp = c3.number_input("% Imposto Retido", min_value=0.0, max_value=100.0, value=pct_default)

        c4, c5, c6, c7 = st.columns(4)
        tipo_ct_trab = c4.selectbox("Tipo de Contrato", tipos_ct, index=ct_idx)
        num_ct_trab = c5.text_input("Nº Contrato", value=sel_prof.get("numero_contrato_trabalho") or "")
        carga_h = c6.text_input("Carga Horária / Escala", value=sel_prof.get("carga_horaria") or "")
        status_vinc = c7.selectbox("Status do Vínculo", st_list, index=st_idx)

        c8, c9, c10 = st.columns(3)
        sal_base = c8.number_input(f"{meta['val_col']} (R$)", min_value=0.0, step=100.0, value=float(sel_prof.get("salario_base_bruto") or 0.0))
        val_pl = c9.number_input("Valor Unit. Plantão (R$)", min_value=0.0, step=50.0, value=float(sel_prof.get("valor_plantao_unitario") or 0.0))
        if meta["is_clt"]:
            piso = c10.number_input("Piso Enfermagem (R$)", min_value=0.0, step=50.0, value=float(sel_prof.get("complemento_piso_enfermagem") or 0.0))
        elif meta["is_pf"]:
            c10.text_input("Regime Tributário", value="PF — Não CLT (11% padrão)", disabled=True)
            piso = 0.0
        else:
            c10.text_input("Regime Tributário", value="PJ (15% padrão)", disabled=True)
            piso = 0.0

        c11, c12, c13, c14 = st.columns(4)
        data_adm = c11.text_input("Data Admissão / Início", value=sel_prof.get("data_admissao") or str(date.today()))
        data_fim_ct = c12.text_input("Fim Previsto Contrato", value=sel_prof.get("data_fim_contrato") or "")
        custo_adm = c13.number_input("Custo Admissão / Contratação (R$)", min_value=0.0, step=50.0, value=float(sel_prof.get("custo_admissao") or 0.0))
        obs_adm = c14.text_input("Observações", value=sel_prof.get("obs_admissao") or "")

        col_ok, col_cancel = st.columns(2)
        salvar = col_ok.form_submit_button("Salvar", type="primary", use_container_width=True)
        cancelar = col_cancel.form_submit_button("Cancelar", use_container_width=True)

        if cancelar:
            st.rerun()
        if salvar:
            if not funcao.strip():
                st.error("Informe a Função / Especialidade.")
            else:
                salvar_vinculo_contratual(
                    sel_prof["id"],
                    {
                        "unidade_id": uni_map.get(uni_sel),
                        "funcao": funcao,
                        "tipo_contrato_trabalho": tipo_ct_trab,
                        "numero_contrato_trabalho": num_ct_trab,
                        "carga_horaria": carga_h,
                        "percentual_imposto": pct_imp,
                        "salario_base_bruto": sal_base,
                        "valor_plantao_unitario": val_pl,
                        "complemento_piso_enfermagem": piso,
                        "data_admissao": data_adm,
                        "data_fim_contrato": data_fim_ct,
                        "custo_admissao": custo_adm,
                        "obs_admissao": obs_adm,
                        "status_vinculo": status_vinc,
                    },
                )
                st.rerun()


@st.dialog("Registrar Demissão / Encerramento")
def _modal_demissao(ref):
    st.markdown(f"**{ref['nome_completo']}** — {ref.get('funcao') or '—'} (`{ref.get('tipo_contrato_trabalho') or '—'}`)")
    with st.form(f"form_modal_dem_{ref['id']}"):
        c1, c2 = st.columns(2)
        data_dem = c1.text_input("Data Demissão / Encerramento (AAAA-MM-DD)", value=str(date.today()))
        custo_dem = c2.number_input("Custo Rescisório / Encerramento (R$)", min_value=0.0, step=100.0)
        motivo = st.text_input("Motivo da Demissão / Encerramento")

        col_ok, col_cancel = st.columns(2)
        confirmar = col_ok.form_submit_button("Confirmar Encerramento", type="primary", use_container_width=True)
        cancelar = col_cancel.form_submit_button("Cancelar", use_container_width=True)
        if cancelar:
            st.rerun()
        if confirmar:
            registrar_demissao(ref["id"], data_dem, custo_dem, motivo)
            st.rerun()


def render_contratos_rh(contrato_atual, modo: str):
    meta = _rh_meta(modo)
    todos = listar_profissionais(contrato_atual["id"])
    disponiveis = [p for p in todos if p["tipo_vinculo"] == meta["tipo_vinculo"]]
    unidades = listar_unidades(contrato_atual["id"])

    h_left, h_right = st.columns([3.5, 1.4], vertical_alignment="center")
    with h_left:
        st.subheader(meta["titulo"])
        st.caption(meta["subtitulo"])
    with h_right:
        if disponiveis and st.button(meta["btn"], type="primary", use_container_width=True, key=f"btn_nova_adm_{modo}"):
            _modal_admissao_contrato(contrato_atual["id"], modo, disponiveis, unidades, None)

    if not disponiveis:
        st.info(meta["no_people_msg"])
        return

    registros = _filtrar_contratos_rh(todos, modo)
    if not registros:
        st.info(meta["empty_msg"])
        return

    col_specs = [2.0, 1.5, 1.5, 1.3, 1.1, 1.1, 0.9, 1.0]
    _render_table_header(
        col_specs,
        ["Nome / Razão Social", "Função", "Unidade", "Tipo Contrato", meta["val_col"], meta["dt_col"], "Status", "Ações"],
    )

    for p in registros:
        cols = st.columns(col_specs, vertical_alignment="center")
        cols[0].write(p["nome_completo"])
        cols[1].write(p.get("funcao") or "—")
        cols[2].write(p.get("nome_unidade") or "—")
        cols[3].write(p.get("tipo_contrato_trabalho") or "—")
        cols[4].write(_fmt_brl(p.get("salario_base_bruto")))
        cols[5].write(p.get("data_admissao") or "—")
        cols[6].write(p.get("status_vinculo") or "Ativo")
        with cols[7]:
            a1, a2 = st.columns(2)
            if a1.button("✏️", key=f"edit_adm_{modo}_{p['id']}", help="Editar contrato", use_container_width=True):
                _modal_admissao_contrato(contrato_atual["id"], modo, disponiveis, unidades, p)
            if p.get("status_vinculo") == "Ativo":
                if a2.button("🚪", key=f"dem_adm_{modo}_{p['id']}", help="Registrar demissão / encerramento", use_container_width=True):
                    _modal_demissao(p)
        _render_row_divider()


def render_admissoes_demissoes(contrato_atual):
    render_contratos_rh(contrato_atual, "CLT")

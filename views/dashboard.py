from datetime import date
import pandas as pd
import streamlit as st
from reports import calcular_conciliacao, fmt_brl
from services.core import (
    atualizar_repasse_com_taxa,
    excluir_competencia,
    excluir_repasse_com_taxa,
    lancar_repasse_com_taxa,
    listar_competencias,
    listar_movimentacoes,
    reabrir_competencia,
    resumo_blocos_folha,
    resumo_tipos_folha,
    salvar_competencia,
)


def render_home_portal(contratos, contratantes, contrato_atual, page_cadastros, page_contrato_dashboard):
    st.subheader("INOVAS PE — Portal de Gestão de Contratos")

    with st.container(border=True):
        st.markdown("#### Selecionar Contrato:")
        if not contratos:
            st.info("Nenhum contrato cadastrado ainda. Acesse **Cadastros** na barra lateral para criar o primeiro contrato.")
        else:
            ct_map = {f"{c['titulo_contrato']} — {c['contratante_nome']} ({c['status']})": c for c in contratos}
            ct_labels = list(ct_map.keys())
            ct_idx = 0
            if contrato_atual:
                for i, c in enumerate(contratos):
                    if c["id"] == contrato_atual["id"]:
                        ct_idx = i
                        break
            col_sel, col_btn = st.columns([3, 1], vertical_alignment="bottom")
            with col_sel:
                sel_label = st.selectbox("Selecione o Contrato", ct_labels, index=ct_idx, key="home_sel_contrato", label_visibility="collapsed")
            sel_ct = ct_map[sel_label]
            with col_btn:
                if st.button("Selecionar Contrato", type="primary", use_container_width=True, key="btn_enter_contrato"):
                    if st.session_state.get("contrato_id") != sel_ct["id"]:
                        st.session_state.pop("comp_id", None)
                    st.session_state["contrato_id"] = sel_ct["id"]
                    st.session_state["go_to_contrato_dashboard"] = True
                    st.rerun()


def render_dashboard(contrato_atual, comp_atual):
    st.subheader(f"Painel Executivo ({comp_atual['competencia_str']})")
    conc = calcular_conciliacao(comp_atual["id"])
    if not conc:
        st.info("Selecione ou abra uma competência para visualizar os indicadores.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Repasse Folha (Bruto)", fmt_brl(conc["repasse_folha"]))
    c2.metric(
        f"Taxa Operacionalização ({conc['pct_operacionalizacao']:.1f}%)",
        fmt_brl(conc["valor_operacionalizacao_folha"]),
    )
    c3.metric("Líquido Pago Profissionais", fmt_brl(conc["total_liquido_profissionais"]))
    c4.metric("Impostos Retidos (11% PF / 15% PJ)", fmt_brl(conc["total_impostos_retidos"]))

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Líquido Pago (Caixa)", fmt_brl(conc.get("total_liquido_pago", 0)))
    c6.metric("Líquido Pendente (A Pagar)", fmt_brl(conc.get("total_liquido_pendente", 0)))
    c7.metric("Encargos Patronais", fmt_brl(conc.get("total_encargos_patronais", 0)))
    c8.metric("Provisões (Férias + 13º)", fmt_brl(conc.get("total_provisoes", 0)))

    c9, c10, c11, c12 = st.columns(4)
    c9.metric("Repasse Líquido Disponível", fmt_brl(conc["repasse_liquido_disponivel_folha"]))
    c10.metric("Saldo Pós-Folha + Retenções", fmt_brl(conc["saldo_pos_folha_e_impostos"]))
    c11.metric("Saldo Bancário Real", fmt_brl(conc["saldo_final_real_banco"]))
    c12.metric("Diferença Bancária", fmt_brl(conc["diferenca_bancaria"]))

    st.divider()
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("#### Resumo da Folha por Bloco")
        blocos = resumo_blocos_folha(comp_atual["id"])
        if blocos:
            df_b = pd.DataFrame(blocos)
            st.dataframe(df_b, use_container_width=True, hide_index=True)
        else:
            st.info("Nenhum lançamento na folha para esta competência.")
    with col_b:
        st.markdown("#### Resumo por Tipo de Entrada e Vínculo")
        tipos = resumo_tipos_folha(comp_atual["id"])
        if tipos:
            df_t = pd.DataFrame(tipos)
            st.dataframe(df_t, use_container_width=True, hide_index=True)
        else:
            st.info("Sem dados agrupados.")


def render_relatorios_blocos(comp_atual):
    st.subheader(f"Relatórios por Bloco — Competência {comp_atual['competencia_str']}")
    blocos = resumo_blocos_folha(comp_atual["id"])
    tipos = resumo_tipos_folha(comp_atual["id"])

    st.markdown("#### Consolidação por Bloco Assistencial")
    if blocos:
        st.dataframe(pd.DataFrame(blocos), use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum lançamento encontrado.")

    st.markdown("#### Consolidação por Tipo de Entrada e Vínculo (PF / PJ)")
    if tipos:
        st.dataframe(pd.DataFrame(tipos), use_container_width=True, hide_index=True)


@st.dialog("Cadastro de Competência", width="large")
def _modal_competencia(contrato_atual: dict, ref=None):
    with st.form(f"form_modal_comp_{ref['id'] if ref else 'novo'}"):
        col1, col2, col3 = st.columns([1, 1, 1.3])
        ano = col1.number_input("Ano", min_value=2020, max_value=2035, value=int(ref["ano"]) if ref else 2026, disabled=bool(ref))
        mes = col2.number_input("Mês", min_value=1, max_value=12, value=int(ref["mes"]) if ref else 9, disabled=bool(ref))
        status_opts = ["Aberta", "Fechada"]
        st_idx = status_opts.index(ref["status_fechamento"]) if ref and ref.get("status_fechamento") in status_opts else 0
        status_f = col3.selectbox("Status", status_opts, index=st_idx)

        obs = st.text_area("Observações", value=(ref["observacoes_gerais"] or "") if ref else "")
        st.caption("As entradas e saídas desta competência são apuradas automaticamente pelas **Folhas (CLT/PF/PJ)** e **Movimentações Financeiras**.")

        c_ok, c_cancel = st.columns(2)
        salvar = c_ok.form_submit_button("Salvar Competência", type="primary", use_container_width=True)
        cancelar = c_cancel.form_submit_button("Cancelar", use_container_width=True)

        if cancelar:
            st.rerun()
        if salvar:
            comp_id, _ = salvar_competencia(
                contrato_atual["id"],
                int(ano),
                int(mes),
                {
                    "valor_repasse_folha": float(ref["valor_repasse_folha"]) if ref else 0.0,
                    "percentual_operacionalizacao": (
                        float(ref["percentual_operacionalizacao"])
                        if ref
                        else float(contrato_atual.get("percentual_operacionalizacao_padrao") or 0.0)
                    ),
                    "saldo_anterior_cc": float(ref["saldo_anterior_cc"]) if ref else 0.0,
                    "saldo_anterior_aplicacao": float(ref["saldo_anterior_aplicacao"]) if ref else 0.0,
                    "rendimentos_aplicacao": float(ref["rendimentos_aplicacao"]) if ref else 0.0,
                    "tarifas_bancarias": float(ref["tarifas_bancarias"]) if ref else 0.0,
                    "saldo_final_real_cc": float(ref["saldo_final_real_cc"]) if ref else 0.0,
                    "saldo_final_real_aplicacao": float(ref["saldo_final_real_aplicacao"]) if ref else 0.0,
                    "status_fechamento": status_f,
                    "observacoes_gerais": obs,
                },
            )
            if not ref:
                st.session_state["comp_id"] = comp_id
            st.rerun()


@st.dialog("Reabrir Competência")
def _modal_reabrir_competencia(ref):
    st.warning(f"Deseja realmente reabrir a competência **{ref['competencia_str']}**?")
    st.caption("Ao reabrir, novos lançamentos, edições, confirmações de pagamento e estornos voltarão a ser permitidos.")
    c1, c2 = st.columns(2)
    if c1.button("Confirmar Reabertura", type="primary", use_container_width=True, key=f"conf_reopen_comp_{ref['id']}"):
        reabrir_competencia(ref["id"])
        st.toast(f"Competência {ref['competencia_str']} reaberta.", icon="🔓")
        st.rerun()
    if c2.button("Cancelar", use_container_width=True, key=f"canc_reopen_comp_{ref['id']}"):
        st.rerun()


@st.dialog("Confirmar Exclusão")
def _modal_excluir_competencia(ref):
    st.warning(f"Deseja realmente excluir a competência **{ref['competencia_str']}**?")
    st.caption("Todas as folhas, movimentações, produção e visitas vinculadas a esta competência serão removidas.")
    c1, c2 = st.columns(2)
    if c1.button("Confirmar Exclusão", type="primary", use_container_width=True, key=f"conf_del_comp_{ref['id']}"):
        excluir_competencia(ref["id"])
        if st.session_state.get("comp_id") == ref["id"]:
            st.session_state.pop("comp_id", None)
        st.rerun()
    if c2.button("Cancelar", use_container_width=True, key=f"canc_del_comp_{ref['id']}"):
        st.rerun()


def render_competencias(contrato_atual, comp_atual=None):
    h_left, h_right = st.columns([3.5, 1.4], vertical_alignment="center")
    with h_left:
        st.subheader("Gestão de Competências")
        st.caption("Entradas e saídas calculadas automaticamente pelas Folhas e Movimentações Financeiras.")
    with h_right:
        if st.button("+ Nova Competência", type="primary", use_container_width=True, key="btn_nova_comp"):
            _modal_competencia(contrato_atual, None)

    competencias = listar_competencias(contrato_atual["id"])
    if not competencias:
        st.info("Nenhuma competência cadastrada para este contrato.")
        return

    col_specs = [1.4, 1.6, 1.6, 1.6, 1.0, 1.5]
    cols_h = st.columns(col_specs)
    for col, label in zip(cols_h, ["Competência", "Entradas", "Saídas", "Saldo", "Status", "Ações"]):
        col.markdown(f"**{label}**")
    st.markdown("<hr style='margin:0.25rem 0 0.45rem 0;'>", unsafe_allow_html=True)

    active_id = comp_atual["id"] if comp_atual else st.session_state.get("comp_id")
    for c in competencias:
        is_active = c["id"] == active_id
        is_fechada = c.get("status_fechamento") == "Fechada"
        conc = calcular_conciliacao(c["id"])
        entradas = float(conc.get("total_entradas_extras") or 0.0)
        saidas = round(
            float(conc.get("total_saidas_extras") or 0.0)
            + float(conc.get("total_liquido_profissionais") or 0.0)
            + float(conc.get("total_impostos_retidos") or 0.0),
            2,
        )
        saldo = round(entradas - saidas, 2)
        cols = st.columns(col_specs, vertical_alignment="center")
        cols[0].markdown(f"**{c['competencia_str']}**" + (" ✓" if is_active else ""))
        cols[1].write(fmt_brl(entradas))
        cols[2].write(fmt_brl(saidas))
        cols[3].write(fmt_brl(saldo))
        cols[4].write(c.get("status_fechamento") or "Aberta")
        with cols[5]:
            a1, a2, a3 = st.columns(3)
            if a1.button("📌", key=f"sel_comp_{c['id']}", help="Abrir competência para visualização" if is_fechada else "Definir como competência ativa", disabled=is_active, use_container_width=True):
                st.session_state["comp_id"] = c["id"]
                st.rerun()
            if is_fechada:
                if a2.button("🔓", key=f"reopen_comp_{c['id']}", help="Reabrir competência", use_container_width=True):
                    _modal_reabrir_competencia(c)
                a3.button("🗑️", key=f"del_comp_{c['id']}", help="Competência fechada (reabra para excluir)", disabled=True, use_container_width=True)
            else:
                if a2.button("✏️", key=f"edit_comp_{c['id']}", help="Editar competência", use_container_width=True):
                    _modal_competencia(contrato_atual, c)
                if a3.button("🗑️", key=f"del_comp_{c['id']}", help="Excluir competência", use_container_width=True):
                    _modal_excluir_competencia(c)
        st.markdown("<hr style='margin:0.2rem 0 0.35rem 0; opacity:0.45;'>", unsafe_allow_html=True)


@st.dialog("Cadastro de Repasse", width="large")
def _modal_repasse(contrato_atual: dict, comp_atual: dict, ref=None, pct_taxa_atual: float | None = None):
    pct_padrao = (
        float(pct_taxa_atual)
        if pct_taxa_atual is not None
        else float(contrato_atual.get("percentual_operacionalizacao_padrao") or 0.0)
    )
    with st.form(f"form_modal_repasse_{ref['id'] if ref else 'novo'}"):
        c1, c2, c3 = st.columns([1.2, 2.2, 1.4])
        data_mov = c1.text_input("Data (AAAA-MM-DD)", value=(ref.get("data_mov") or str(date.today())) if ref else str(date.today()))
        rubrica = c2.text_input(
            "Descrição / Rubrica *",
            value=(ref.get("rubrica") or f"Repasse Contratual ({comp_atual['competencia_str']})") if ref else f"Repasse Contratual ({comp_atual['competencia_str']})",
        )
        doc_nf = c3.text_input("Nº OB / Documento", value=(ref.get("num_documento_nf") or "") if ref else "")

        c4, c5, c6, c7 = st.columns([2.0, 1.3, 1.2, 1.0])
        origem = c4.text_input(
            "Contratante / Origem",
            value=(ref.get("favorecido_fornecedor") or contrato_atual.get("contratante_nome") or "") if ref else (contrato_atual.get("contratante_nome") or ""),
        )
        cnpj = c5.text_input(
            "CNPJ Origem",
            value=(ref.get("cpf_cnpj") or contrato_atual.get("cnpj_contratante") or "") if ref else (contrato_atual.get("cnpj_contratante") or ""),
        )
        valor = c6.number_input(
            "Valor Bruto (R$) *",
            min_value=0.0,
            step=100.0,
            value=float(ref.get("valor_liquido") or 0.0) if ref else 0.0,
        )
        pct_taxa = c7.number_input(
            "% Taxa Op.",
            min_value=0.0,
            max_value=100.0,
            step=0.5,
            value=pct_padrao,
        )

        val_taxa = round(valor * (pct_taxa / 100.0), 2)
        val_liq = round(valor - val_taxa, 2)
        st.info(
            f"**Taxa de Operacionalização (Caixa da Empresa):** {fmt_brl(val_taxa)} ({pct_taxa:.2f}%)  \n"
            f"**Líquido Disponível no Contrato:** {fmt_brl(val_liq)}"
        )

        obs = st.text_area("Observações", value=(ref.get("observacao") or "") if ref else "")

        c_ok, c_cancel = st.columns(2)
        salvar = c_ok.form_submit_button("Salvar Repasse", type="primary", use_container_width=True)
        cancelar = c_cancel.form_submit_button("Cancelar", use_container_width=True)

        if cancelar:
            st.rerun()
        if salvar:
            if not rubrica.strip() or valor <= 0:
                st.error("Informe a Descrição e um Valor maior que zero.")
            else:
                dados = {
                    "data_mov": data_mov.strip() or str(date.today()),
                    "tipo_mov": "Entrada",
                    "categoria_bloco": "Repasses Contratuais",
                    "rubrica": rubrica,
                    "favorecido_fornecedor": origem,
                    "cpf_cnpj": cnpj,
                    "num_documento_nf": doc_nf,
                    "valor_bruto": valor,
                    "valor_imposto_retido": 0.0,
                    "valor_liquido": valor,
                    "comprovante_anexo": "Sim",
                    "observacao": obs,
                }
                try:
                    if ref:
                        atualizar_repasse_com_taxa(ref["id"], dados, pct_taxa)
                    else:
                        lancar_repasse_com_taxa(comp_atual["id"], contrato_atual["id"], dados, pct_taxa)
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))


@st.dialog("Confirmar Exclusão")
def _modal_excluir_repasse(ref):
    st.warning(f"Deseja realmente excluir o repasse **{ref.get('rubrica') or ''}** ({fmt_brl(ref.get('valor_liquido'))})?")
    st.caption("A saída automática de Taxa de Operacionalização vinculada a este repasse também será removida.")
    c1, c2 = st.columns(2)
    if c1.button("Confirmar Exclusão", type="primary", use_container_width=True, key=f"conf_del_rep_{ref['id']}"):
        try:
            excluir_repasse_com_taxa(ref["id"])
            st.rerun()
        except ValueError as err:
            st.error(str(err))
    if c2.button("Cancelar", use_container_width=True, key=f"canc_del_rep_{ref['id']}"):
        st.rerun()


def render_conciliacao(contrato_atual, comp_atual):
    if not comp_atual:
        st.info("Cadastre ou selecione uma competência em **Gestão Financeira → Competências** para registrar repasses.")
        return

    fechada = comp_atual.get("status_fechamento") == "Fechada"
    st.subheader(f"Repasses ({comp_atual['competencia_str']})")
    st.caption("Entradas do contrato no instituto. A **Taxa de Operacionalização** é registrada separadamente como saída para o caixa da empresa (fora do contrato).")

    if fechada:
        st.warning("Esta competência está **Fechada**. Novos repasses, edições e exclusões estão bloqueados.", icon="🔒")

    movs = listar_movimentacoes(comp_atual["id"])
    repasses = [
        m for m in movs
        if m.get("tipo_mov") == "Entrada" and (m.get("categoria_bloco") or "").strip().lower() == "repasses contratuais"
    ]
    taxas_map = {}
    tot_taxa_op = 0.0
    for m in movs:
        if (m.get("categoria_bloco") or "").strip().lower() == "taxa de operacionalização":
            tot_taxa_op += float(m.get("valor_liquido") or 0.0)
            oref = m.get("origem_ref") or ""
            if oref.startswith("TAXA_OP_REPASSE:"):
                rid = int(oref.split(":", 1)[1])
                taxas_map[rid] = float(m.get("valor_liquido") or 0.0)

    tot_repasses = sum(float(r.get("valor_liquido") or 0.0) for r in repasses)
    liquido_contrato = round(tot_repasses - tot_taxa_op, 2)

    c1, c2, c3 = st.columns(3)
    c1.metric("Repasses (Bruto)", fmt_brl(tot_repasses))
    c2.metric("Taxa de Operacionalização (Instituto)", fmt_brl(tot_taxa_op))
    c3.metric("Líquido para o Contrato", fmt_brl(liquido_contrato))

    if not fechada:
        with st.container(border=True):
            _sp, b_new = st.columns([5.2, 1.3], vertical_alignment="center")
            with b_new:
                if st.button("+ Novo Repasse", type="primary", use_container_width=True, key="btn_novo_repasse"):
                    _modal_repasse(contrato_atual, comp_atual, None)

    st.divider()
    if not repasses:
        st.info("Nenhum repasse registrado nesta competência.")
        return

    col_specs = [1.0, 2.2, 1.9, 1.2, 1.2, 1.1, 1.0]
    cols_h = st.columns(col_specs)
    for col, label in zip(cols_h, ["Data", "Descrição", "Contratante", "Nº OB / Doc.", "Valor Bruto", "Taxa Op.", "Ações"]):
        col.markdown(f"**{label}**")
    st.markdown("<hr style='margin:0.25rem 0 0.45rem 0;'>", unsafe_allow_html=True)

    for r in repasses:
        val_bruto_r = float(r.get("valor_liquido") or 0.0)
        val_taxa_r = taxas_map.get(r["id"], 0.0)
        pct_r = round((val_taxa_r / val_bruto_r) * 100.0, 2) if val_bruto_r > 0 and r["id"] in taxas_map else None
        cols = st.columns(col_specs, vertical_alignment="center")
        cols[0].write(r.get("data_mov") or "—")
        cols[1].write(r.get("rubrica") or "—")
        cols[2].write(r.get("favorecido_fornecedor") or "—")
        cols[3].write(r.get("num_documento_nf") or "—")
        cols[4].write(fmt_brl(val_bruto_r))
        cols[5].write(fmt_brl(val_taxa_r))
        with cols[6]:
            a1, a2 = st.columns(2)
            if a1.button("✏️", key=f"edit_rep_{r['id']}", help="Editar repasse", disabled=fechada, use_container_width=True):
                _modal_repasse(contrato_atual, comp_atual, r, pct_r)
            if a2.button("🗑️", key=f"del_rep_{r['id']}", help="Excluir repasse", disabled=fechada, use_container_width=True):
                _modal_excluir_repasse(r)
        st.markdown("<hr style='margin:0.2rem 0 0.35rem 0; opacity:0.45;'>", unsafe_allow_html=True)


import pandas as pd
import streamlit as st
from reports import calcular_conciliacao, fmt_brl
from services.core import (
    resumo_blocos_folha,
    resumo_tipos_folha,
    salvar_competencia,
)


def render_dashboard(mun_atual, comp_atual):
    st.subheader(f"Painel Executivo — {mun_atual['nome']}/{mun_atual['uf']} ({comp_atual['competencia_str']})")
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
    c5.metric("Repasse Líquido Disponível", fmt_brl(conc["repasse_liquido_disponivel_folha"]))
    c6.metric("Saldo Pós-Folha + Impostos", fmt_brl(conc["saldo_pos_folha_e_impostos"]))
    c7.metric("Saldo Bancário Real", fmt_brl(conc["saldo_final_real_banco"]))
    c8.metric("Diferença Bancária", fmt_brl(conc["diferenca_bancaria"]))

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


def render_conciliacao(mun_atual, comp_atual):
    st.subheader(f"Conciliação Bancária & Repasses — {mun_atual['nome']}/{mun_atual['uf']}")
    if comp_atual:
        conc = calcular_conciliacao(comp_atual["id"])
        c1, c2, c3 = st.columns(3)
        c1.metric("Saldo Final Calculado", fmt_brl(conc.get("saldo_final_calculado_banco", 0)))
        c2.metric("Saldo Final Real (CC + Aplic.)", fmt_brl(conc.get("saldo_final_real_banco", 0)))
        c3.metric("Diferença Bancária", fmt_brl(conc.get("diferenca_bancaria", 0)))
        st.divider()

    with st.form("form_competencia"):
        st.markdown("#### Abrir ou Atualizar Parâmetros da Competência")
        col1, col2, col3, col4 = st.columns(4)
        ano = col1.number_input("Ano", min_value=2020, max_value=2035, value=int(comp_atual["ano"]) if comp_atual else 2026)
        mes = col2.number_input("Mês", min_value=1, max_value=12, value=int(comp_atual["mes"]) if comp_atual else 9)
        repasse = col3.number_input(
            "Valor Repasse Folha (R$)",
            min_value=0.0,
            step=100.0,
            value=float(comp_atual["valor_repasse_folha"]) if comp_atual else 0.0,
        )
        pct_op = col4.number_input(
            "% Taxa Operacionalização",
            min_value=0.0,
            max_value=100.0,
            step=0.5,
            value=float(comp_atual["percentual_operacionalizacao"]) if comp_atual else float(mun_atual["percentual_operacionalizacao_padrao"] or 10.0),
        )

        col5, col6, col7, col8 = st.columns(4)
        s_ant_cc = col5.number_input("Saldo Anterior C/C", value=float(comp_atual["saldo_anterior_cc"]) if comp_atual else 0.0)
        s_ant_ap = col6.number_input("Saldo Anterior Aplicação", value=float(comp_atual["saldo_anterior_aplicacao"]) if comp_atual else 0.0)
        rend = col7.number_input("Rendimentos Aplicação", value=float(comp_atual["rendimentos_aplicacao"]) if comp_atual else 0.0)
        tar = col8.number_input("Tarifas Bancárias", value=float(comp_atual["tarifas_bancarias"]) if comp_atual else 0.0)

        col9, col10 = st.columns(2)
        s_fim_cc = col9.number_input("Saldo Final Real C/C", value=float(comp_atual["saldo_final_real_cc"]) if comp_atual else 0.0)
        s_fim_ap = col10.number_input("Saldo Final Real Aplicação", value=float(comp_atual["saldo_final_real_aplicacao"]) if comp_atual else 0.0)
        obs = st.text_area("Observações Gerais", value=(comp_atual["observacoes_gerais"] or "") if comp_atual else "")

        if st.form_submit_button("Salvar Competência", type="primary"):
            comp_id, atualizado = salvar_competencia(
                mun_atual["id"],
                int(ano),
                int(mes),
                {
                    "valor_repasse_folha": repasse,
                    "percentual_operacionalizacao": pct_op,
                    "saldo_anterior_cc": s_ant_cc,
                    "saldo_anterior_aplicacao": s_ant_ap,
                    "rendimentos_aplicacao": rend,
                    "tarifas_bancarias": tar,
                    "saldo_final_real_cc": s_fim_cc,
                    "saldo_final_real_aplicacao": s_fim_ap,
                    "observacoes_gerais": obs,
                },
            )
            st.session_state["comp_id"] = comp_id
            st.success("Parâmetros da competência atualizados!" if atualizado else "Nova competência aberta!")
            st.rerun()


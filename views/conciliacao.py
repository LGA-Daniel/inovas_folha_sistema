import pandas as pd
import streamlit as st
from reports import fmt_brl
from services.core import resumo_conciliacao_rubricas


def render_conciliacao_rubricas(contrato_atual, comp_atual=None):
    st.subheader("Conciliação por Rubrica")
    st.caption(
        "Balanço consolidado de entradas, **Taxa de Operacionalização** (remuneração do instituto — saída para o caixa da empresa, fora do contrato), saídas operacionais e folha pendente."
    )

    opcoes_escopo = ["Todo o Contrato"]
    if comp_atual:
        opcoes_escopo.insert(0, f"Competência Ativa ({comp_atual['competencia_str']})")

    escopo = st.radio(
        "Escopo da Conciliação",
        opcoes_escopo,
        horizontal=True,
        key="conc_rub_escopo",
    )
    comp_id_filtro = comp_atual["id"] if (comp_atual and escopo.startswith("Competência Ativa")) else None

    dados = resumo_conciliacao_rubricas(contrato_atual["id"], comp_id_filtro)

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Entradas (Bruto)", fmt_brl(dados["total_entradas"]))
    m2.metric("Taxa de Operacionalização", fmt_brl(dados["total_taxa_operacionalizacao"]))
    m3.metric("Saídas do Contrato", fmt_brl(dados["total_saidas_contrato"]))
    m4.metric("Saldo Realizado", fmt_brl(dados["saldo_caixa"]))
    m5.metric("Saldo Projetado", fmt_brl(dados["saldo_projetado"]))

    st.divider()
    tab_cat, tab_rub, tab_taxa, tab_pend = st.tabs([
        "Balanço por Categoria",
        "Balanço por Rubrica",
        "Taxa de Operacionalização (Instituto)",
        "Folha Pendente (A Pagar)",
    ])

    with tab_cat:
        cats = dados["categorias"]
        if not cats:
            st.info("Nenhuma movimentação operacional registrada neste escopo.")
        else:
            rows = [
                {
                    "Categoria / Bloco": c["categoria_bloco"] or "Sem categoria",
                    "Qtd.": int(c["qtd"] or 0),
                    "Entradas": fmt_brl(c["entradas"]),
                    "Saídas": fmt_brl(c["saidas"]),
                    "Saldo": fmt_brl(float(c["entradas"] or 0.0) - float(c["saidas"] or 0.0)),
                    "Impostos Retidos": fmt_brl(c["impostos"]),
                }
                for c in cats
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with tab_rub:
        rubs = dados["rubricas"]
        if not rubs:
            st.info("Nenhuma rubrica operacional registrada neste escopo.")
        else:
            rows = [
                {
                    "Tipo": r["tipo_mov"],
                    "Origem": r["origem"],
                    "Categoria / Bloco": r["categoria_bloco"] or "—",
                    "Rubrica": r["rubrica"] or "—",
                    "Qtd.": int(r["qtd"] or 0),
                    "Entradas": fmt_brl(r["entradas"]),
                    "Saídas": fmt_brl(r["saidas"]),
                    "Impostos Retidos": fmt_brl(r["impostos"]),
                }
                for r in rubs
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with tab_taxa:
        st.caption("Saídas destinadas ao caixa da própria empresa (INOVAS PE) — fora da execução do contrato.")
        taxas = dados["rubricas_taxa_op"]
        if not taxas:
            st.info("Nenhuma Taxa de Operacionalização registrada neste escopo.")
        else:
            rows = [
                {
                    "Origem": r["origem"],
                    "Rubrica": r["rubrica"] or "—",
                    "Qtd.": int(r["qtd"] or 0),
                    "Valor Transferido": fmt_brl(r["saidas"]),
                }
                for r in taxas
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with tab_pend:
        pends = dados["folha_pendente"]
        if not pends:
            st.success("Nenhum lançamento pendente na folha neste escopo.")
        else:
            rows = [
                {
                    "Folha": p["tipo_folha"] or "—",
                    "Bloco": p["bloco_relatorio"] or "—",
                    "Qtd. Itens": int(p["qtd"] or 0),
                    "Bruto Trib.": fmt_brl(p["bruto"]),
                    "Retenções": fmt_brl(p["retencoes"]),
                    "Líquido Pendente": fmt_brl(p["liquido_pendente"]),
                }
                for p in pends
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

import os
import pandas as pd
import streamlit as st
from reports import gerar_docx_prestacao_contas, gerar_excel_prestacao_contas
from services.core import (
    lancar_producao,
    listar_metas,
    listar_producao,
    listar_profissionais,
    listar_unidades,
    listar_visitas,
)

EXPORT_DIR = os.environ.get("EXPORT_DIR", os.path.join(os.path.dirname(os.path.dirname(__file__)), "exports"))


def render_prestacao_contas(contrato_atual, comp_atual):
    st.subheader(f"Prestação de Contas & Exportações ({comp_atual['competencia_str']})")

    col_e1, col_e2 = st.columns(2)
    with col_e1:
        if st.button("Gerar Planilha Excel (Anexo 1)", type="primary"):
            path, fname = gerar_excel_prestacao_contas(comp_atual["id"], EXPORT_DIR)
            with open(path, "rb") as f:
                st.session_state["excel_bytes"] = (f.read(), fname)
        if "excel_bytes" in st.session_state:
            data, fname = st.session_state["excel_bytes"]
            st.download_button(
                label=f"Baixar {fname}",
                data=data,
                file_name=fname,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

    with col_e2:
        if st.button("Gerar Relatório Word (Anexo 2)", type="primary"):
            path, fname = gerar_docx_prestacao_contas(comp_atual["id"], EXPORT_DIR)
            with open(path, "rb") as f:
                st.session_state["docx_bytes"] = (f.read(), fname)
        if "docx_bytes" in st.session_state:
            data, fname = st.session_state["docx_bytes"]
            st.download_button(
                label=f"Baixar {fname}",
                data=data,
                file_name=fname,
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )

    st.divider()
    unidades = listar_unidades(contrato_atual["id"])
    profs = listar_profissionais(contrato_atual["id"])
    metas = listar_metas(contrato_atual["id"])

    with st.expander("Lançar Produção Assistencial (BDP / Atos Consolidados)"):
        with st.form("form_producao"):
            uni_map = {u["nome_unidade"]: u["id"] for u in unidades}
            prof_map = {p["nome_completo"]: p["id"] for p in profs}
            frentes = [m["frente_assistencial"] for m in metas] or ["Cirurgia Geral", "Consultas Especializadas"]

            c1, c2, c3 = st.columns(3)
            frente = c1.selectbox("Frente / Meta", frentes)
            uni_sel = c2.selectbox("Unidade", ["(Não informada)"] + list(uni_map.keys()))
            prof_sel = c3.selectbox("Profissional", ["(Não informado)"] + list(prof_map.keys()))

            c4, c5, c6 = st.columns(3)
            sigtap = c4.text_input("Código SIGTAP")
            desc_proc = c5.text_input("Descrição do Procedimento")
            doc_orig = c6.text_input("Doc. Origem", value="BDP")

            c7, c8, c9 = st.columns(3)
            part = c7.number_input("Qtd. Participações", min_value=0, step=1)
            fator = c8.number_input("Fator Ato Único", min_value=0.0, max_value=1.0, step=0.1, value=1.0)
            obs = c9.text_input("Obs. Auditoria")

            if st.form_submit_button("Lançar Produção"):
                lancar_producao(
                    comp_atual["id"],
                    contrato_atual["id"],
                    {
                        "unidade_id": uni_map.get(uni_sel),
                        "profissional_id": prof_map.get(prof_sel),
                        "frente_meta": frente,
                        "codigo_sigtap": sigtap,
                        "descricao_procedimento": desc_proc,
                        "qtd_participacoes": part,
                        "fator_ato_unico": fator,
                        "doc_origem": doc_orig,
                        "obs_auditoria": obs,
                    },
                )
                st.success("Produção assistencial lançada!")
                st.rerun()

    tab1, tab2, tab3 = st.tabs(["Produção Assistencial", "Metas Contratuais", "Visitas e Pendências"])
    with tab1:
        prods = listar_producao(comp_atual["id"])
        if prods:
            st.dataframe(pd.DataFrame(prods), use_container_width=True, hide_index=True)
        else:
            st.info("Nenhuma produção lançada nesta competência.")
    with tab2:
        if metas:
            st.dataframe(pd.DataFrame(metas), use_container_width=True, hide_index=True)
    with tab3:
        visitas = listar_visitas(comp_atual["id"])
        if visitas:
            st.dataframe(pd.DataFrame(visitas), use_container_width=True, hide_index=True)
        else:
            st.info("Nenhuma visita ou pendência registrada.")


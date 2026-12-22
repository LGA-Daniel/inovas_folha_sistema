from datetime import date
import pandas as pd
import streamlit as st
from services.core import (
    lancar_atividade,
    lancar_movimentacao,
    listar_atividades,
    listar_movimentacoes,
    listar_unidades,
)


def render_financeiro(mun_atual, comp_atual):
    st.subheader(f"Movimentações Financeiras — {mun_atual['nome']} ({comp_atual['competencia_str']})")

    with st.form("form_financeiro"):
        c1, c2, c3, c4 = st.columns(4)
        data_mov = c1.text_input("Data (AAAA-MM-DD)", value=str(date.today()))
        tipo_mov = c2.selectbox("Tipo", ["Entrada", "Saida"])
        categoria = c3.text_input("Categoria / Bloco", value="Custos Operacionais")
        rubrica = c4.text_input("Rubrica / Descrição")

        c5, c6, c7 = st.columns(3)
        favorecido = c5.text_input("Favorecido / Fornecedor")
        cpf_cnpj = c6.text_input("CPF / CNPJ")
        doc_nf = c7.text_input("Nº Documento / NF")

        c8, c9, c10, c11 = st.columns(4)
        bruto = c8.number_input("Valor Bruto (R$)", min_value=0.0, step=50.0)
        imp = c9.number_input("Imposto Retido (R$)", min_value=0.0, step=10.0)
        liq = c10.number_input("Valor Líquido (R$)", min_value=0.0, step=50.0)
        anexo = c11.selectbox("Comprovante Anexo?", ["Sim", "Não"])

        obs = st.text_input("Observação")
        if st.form_submit_button("Registrar Movimentação", type="primary"):
            lancar_movimentacao(
                comp_atual["id"],
                mun_atual["id"],
                {
                    "data_mov": data_mov,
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
                },
            )
            st.success("Movimentação financeira registrada!")
            st.rerun()

    movs = listar_movimentacoes(comp_atual["id"])
    if movs:
        st.dataframe(pd.DataFrame(movs), use_container_width=True, hide_index=True)
    else:
        st.info("Nenhuma movimentação financeira lançada nesta competência.")


def render_atividades(mun_atual, comp_atual):
    st.subheader(f"Campanhas, Eventos e Ações de Saúde — {mun_atual['nome']} ({comp_atual['competencia_str']})")
    unidades = listar_unidades(mun_atual["id"])
    uni_map = {u["nome_unidade"]: u["id"] for u in unidades}

    with st.form("form_atividade"):
        c1, c2, c3 = st.columns(3)
        tipo = c1.selectbox("Tipo de Atividade", ["Campanha", "Evento", "Ação de Saúde", "Mutirão"])
        titulo = c2.text_input("Título da Ação")
        uni_sel = c3.selectbox("Unidade", ["(Geral / Rede)"] + list(uni_map.keys()))

        c4, c5, c6, c7, c8 = st.columns(5)
        data_real = c4.text_input("Data (AAAA-MM-DD)", value=str(date.today()))
        publico = c5.number_input("Público Atendido", min_value=0, step=10)
        repasse = c6.number_input("Valor Repasse (R$)", min_value=0.0, step=100.0)
        pct_op = c7.number_input("% Operacionalização", min_value=0.0, max_value=100.0, value=10.0)
        custo = c8.number_input("Custo Execução (R$)", min_value=0.0, step=100.0)

        desc = st.text_area("Descrição Detalhada")
        if st.form_submit_button("Registrar Atividade", type="primary"):
            lancar_atividade(
                comp_atual["id"],
                mun_atual["id"],
                {
                    "unidade_id": uni_map.get(uni_sel),
                    "tipo_atividade": tipo,
                    "titulo": titulo,
                    "data_realizacao": data_real,
                    "publico_atendido": publico,
                    "valor_repasse": repasse,
                    "percentual_operacionalizacao": pct_op,
                    "custo_execucao": custo,
                    "descricao_detalhada": desc,
                },
            )
            st.success("Campanha / Evento / Ação de Saúde registrada!")
            st.rerun()

    ativs = listar_atividades(comp_atual["id"])
    if ativs:
        st.dataframe(pd.DataFrame(ativs), use_container_width=True, hide_index=True)
    else:
        st.info("Nenhuma atividade registrada nesta competência.")


from datetime import date
import pandas as pd
import streamlit as st
from services.core import (
    adicionar_unidade,
    listar_profissionais,
    listar_unidades,
    registrar_demissao,
    salvar_municipio,
    salvar_profissional,
)


def render_profissionais(mun_atual):
    st.subheader(f"Profissionais — {mun_atual['nome']}/{mun_atual['uf']}")
    unidades = listar_unidades(mun_atual["id"])
    uni_map = {u["nome_unidade"]: u["id"] for u in unidades}

    with st.expander("Cadastrar Novo Profissional"):
        with st.form("form_profissional"):
            c1, c2, c3 = st.columns(3)
            nome = c1.text_input("Nome Completo")
            cpf_cnpj = c2.text_input("CPF / CNPJ")
            conselho = c3.text_input("Conselho / UF (ex: CRM-PE 0000)")

            c4, c5, c6, c7 = st.columns(4)
            funcao = c4.text_input("Função")
            uni_sel = c5.selectbox("Unidade Principal", ["(Sem unidade)"] + list(uni_map.keys()))
            vinc = c6.selectbox("Vínculo", ["PF", "PJ"])
            pct_imp = c7.number_input("% Imposto", min_value=0.0, max_value=100.0, value=11.0 if vinc == "PF" else 15.0)

            c8, c9, c10, c11 = st.columns(4)
            sal_base = c8.number_input("Salário Base Bruto (R$)", min_value=0.0, step=100.0)
            val_pl = c9.number_input("Valor Unit. Plantão (R$)", min_value=0.0, step=50.0)
            piso = c10.number_input("Piso Enfermagem (R$)", min_value=0.0, step=50.0)
            data_adm = c11.text_input("Data Admissão (AAAA-MM-DD)", value=str(date.today()))

            c12, c13 = st.columns(2)
            custo_adm = c12.number_input("Custo Admissão (R$)", min_value=0.0, step=50.0)
            obs_adm = c13.text_input("Obs. Admissão")

            if st.form_submit_button("Cadastrar Profissional", type="primary"):
                salvar_profissional(
                    mun_atual["id"],
                    {
                        "unidade_id": uni_map.get(uni_sel),
                        "nome_completo": nome,
                        "cpf_cnpj": cpf_cnpj,
                        "conselho_uf": conselho,
                        "funcao": funcao,
                        "tipo_vinculo": vinc,
                        "percentual_imposto": pct_imp,
                        "salario_base_bruto": sal_base,
                        "valor_plantao_unitario": val_pl,
                        "complemento_piso_enfermagem": piso,
                        "data_admissao": data_adm,
                        "custo_admissao": custo_adm,
                        "obs_admissao": obs_adm,
                        "status_vinculo": "Ativo",
                    },
                )
                st.success("Profissional cadastrado com sucesso!")
                st.rerun()

    profs = listar_profissionais(mun_atual["id"])
    if profs:
        st.dataframe(pd.DataFrame(profs), use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum profissional cadastrado.")


def render_admissoes_demissoes(mun_atual):
    st.subheader(f"Controle de Admissões e Demissões — {mun_atual['nome']}")
    profs = listar_profissionais(mun_atual["id"])
    ativos = [p for p in profs if p["status_vinculo"] == "Ativo"]

    if ativos:
        with st.form("form_demissao"):
            st.markdown("#### Registrar Demissão / Encerramento de Vínculo")
            p_map = {f"{p['nome_completo']} ({p['funcao']})": p["id"] for p in ativos}
            c1, c2, c3 = st.columns(3)
            p_sel = c1.selectbox("Profissional Ativo", list(p_map.keys()))
            data_dem = c2.text_input("Data Demissão (AAAA-MM-DD)", value=str(date.today()))
            custo_dem = c3.number_input("Custo Rescisório (R$)", min_value=0.0, step=100.0)
            motivo = st.text_input("Motivo da Demissão / Encerramento")
            if st.form_submit_button("Registrar Demissão", type="primary"):
                registrar_demissao(p_map[p_sel], data_dem, custo_dem, motivo)
                st.warning("Demissão e custos rescisórios registrados!")
                st.rerun()

    if profs:
        cols = ["nome_completo", "funcao", "tipo_vinculo", "status_vinculo", "data_admissao", "custo_admissao", "data_demissao", "custo_demissao", "motivo_demissao"]
        st.dataframe(pd.DataFrame(profs)[cols], use_container_width=True, hide_index=True)


def render_cadastro_municipio(mun_atual):
    st.subheader("Cadastro de Município, Instrumento Contratual e Unidades de Saúde")
    modo_novo = st.checkbox("Cadastrar Novo Município")
    ref = None if modo_novo else mun_atual

    with st.form("form_municipio"):
        c1, c2, c3 = st.columns([2, 1, 2])
        nome = c1.text_input("Nome do Município", value=ref["nome"] if ref else "")
        uf = c2.text_input("UF", value=ref["uf"] if ref else "PE")
        cnpj_cont = c3.text_input("CNPJ Contratante", value=(ref["cnpj_contratante"] or "") if ref else "")

        c4, c5 = st.columns(2)
        contratante = c4.text_input("Órgão Contratante", value=(ref["contratante"] or "") if ref else "")
        executora = c5.text_input("Entidade Executora", value=ref["executora"] if ref else "INOVAS PE - Instituto de Inovação e Assistência em Saúde de Pernambuco")

        c6, c7, c8 = st.columns(3)
        cnpj_exec = c6.text_input("CNPJ Executora", value=ref["cnpj_executora"] if ref else "05.391.279/0001-03")
        instrumento = c7.text_input("Instrumento / Contrato", value=(ref["instrumento_contrato"] or "") if ref else "")
        processo = c8.text_input("Processo Licitatório", value=(ref["processo_licitatorio"] or "") if ref else "")

        c9, c10, c11, c12 = st.columns(4)
        credenc = c9.text_input("Credenciamento", value=(ref["credenciamento"] or "") if ref else "")
        vig_ini = c10.text_input("Vigência Início", value=(ref["vigencia_inicio"] or "") if ref else "")
        vig_fim = c11.text_input("Vigência Fim", value=(ref["vigencia_fim"] or "") if ref else "")
        val_global = c12.number_input("Valor Global (R$)", min_value=0.0, value=float(ref["valor_global"]) if ref else 0.0)

        c13, c14, c15 = st.columns(3)
        pct_padrao = c13.number_input("% Operacionalização Padrão", min_value=0.0, max_value=100.0, value=float(ref["percentual_operacionalizacao_padrao"]) if ref else 10.0)
        cc = c14.text_input("Conta Corrente", value=(ref["conta_corrente"] or "") if ref else "")
        ca = c15.text_input("Conta Aplicação", value=(ref["conta_aplicacao"] or "") if ref else "")

        c16, c17 = st.columns(2)
        resp_tec = c16.text_input("Responsável Técnico", value=(ref["responsavel_tecnico"] or "") if ref else "")
        reg_prof = c17.text_input("Registro Profissional", value=(ref["registro_profissional"] or "") if ref else "")

        if st.form_submit_button("Salvar Dados do Município", type="primary"):
            new_id = salvar_municipio(
                {
                    "nome": nome, "uf": uf, "cnpj_contratante": cnpj_cont, "contratante": contratante,
                    "executora": executora, "cnpj_executora": cnpj_exec, "instrumento_contrato": instrumento,
                    "processo_licitatorio": processo, "credenciamento": credenc,
                    "vigencia_inicio": vig_ini, "vigencia_fim": vig_fim, "valor_global": val_global,
                    "percentual_operacionalizacao_padrao": pct_padrao, "conta_corrente": cc,
                    "conta_aplicacao": ca, "responsavel_tecnico": resp_tec, "registro_profissional": reg_prof,
                },
                mun_id=None if modo_novo else (mun_atual["id"] if mun_atual else None),
            )
            st.session_state["mun_id"] = new_id
            st.success("Dados do município salvos com sucesso!")
            st.rerun()

    if mun_atual:
        st.divider()
        st.markdown(f"#### Unidades de Saúde de {mun_atual['nome']}")
        with st.form("form_unidade"):
            c1, c2, c3 = st.columns(3)
            cod = c1.text_input("Código Unidade")
            nome_u = c2.text_input("Nome da Unidade")
            nivel = c3.text_input("Nível de Atenção")
            c4, c5, c6 = st.columns(3)
            cnes = c4.text_input("CNES")
            end = c5.text_input("Endereço / Bairro")
            resp = c6.text_input("Responsável Local")
            if st.form_submit_button("Adicionar Unidade"):
                adicionar_unidade(mun_atual["id"], {
                    "cod_unidade": cod, "nome_unidade": nome_u, "nivel_atencao": nivel,
                    "cnes": cnes, "endereco_bairro": end, "responsavel_local": resp,
                })
                st.success("Unidade de saúde cadastrada!")
                st.rerun()

        unidades = listar_unidades(mun_atual["id"])
        if unidades:
            st.dataframe(pd.DataFrame(unidades), use_container_width=True, hide_index=True)


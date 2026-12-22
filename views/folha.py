import pandas as pd
import streamlit as st
from reports import fmt_brl
from services.core import (
    calcular_valores_folha,
    excluir_folha,
    lancar_folha,
    listar_folha,
    listar_profissionais,
    listar_unidades,
)

BLOCOS_OPCOES = [
    "Bloco 01 - Atenção Hospitalar",
    "Bloco 02 - Atenção Primária (ESF)",
    "Bloco 03 - Ambulatório Especializado",
    "Bloco 04 - E-Multi / Apoio Diagnóstico",
    "Folha Regular",
]

TIPOS_ENTRADA = [
    "Plantonista / Cirúrgico",
    "Enfermagem / Piso",
    "Ambulatorial Especializado",
    "Mensalista / Plantonista",
]


def render_folha(mun_atual, comp_atual):
    st.subheader(f"Folha de Pagamento — {mun_atual['nome']} ({comp_atual['competencia_str']})")
    profs = listar_profissionais(mun_atual["id"])
    unidades = listar_unidades(mun_atual["id"])

    if not profs:
        st.warning("Cadastre profissionais antes de efetuar lançamentos na folha.")
        return

    with st.expander("Novo Lançamento na Folha", expanded=True):
        prof_map = {f"{p['nome_completo']} ({p['funcao']} - {p['tipo_vinculo']})": p for p in profs}
        prof_label = st.selectbox("Profissional", list(prof_map.keys()))
        prof = prof_map[prof_label]

        uni_options = {u["nome_unidade"]: u["id"] for u in unidades}
        uni_names = list(uni_options.keys())
        default_uni_idx = 0
        if prof["nome_unidade"] in uni_names:
            default_uni_idx = uni_names.index(prof["nome_unidade"])

        c1, c2, c3, c4 = st.columns(4)
        uni_sel = c1.selectbox("Unidade de Saúde", uni_names, index=default_uni_idx) if uni_names else None
        funcao = c2.text_input("Função", value=prof["funcao"])
        vinc = c3.selectbox("Vínculo", ["PF", "PJ"], index=0 if prof["tipo_vinculo"] == "PF" else 1)
        pct_default = 11.0 if vinc == "PF" else 15.0
        pct_imp = c4.number_input("% Imposto", min_value=0.0, max_value=100.0, value=float(prof["percentual_imposto"] or pct_default))

        c5, c6, c7, c8 = st.columns(4)
        bruto_base = c5.number_input("Salário Base Bruto (R$)", min_value=0.0, step=100.0, value=float(prof["salario_base_bruto"] or 0.0))
        qtd_plantoes = c6.number_input("Qtd. Plantões Extras", min_value=0.0, step=1.0, value=0.0)
        val_plantao = c7.number_input("Valor Unit. Plantão (R$)", min_value=0.0, step=50.0, value=float(prof["valor_plantao_unitario"] or 0.0))
        piso_enf = c8.number_input("Piso Enfermagem (Isento)", min_value=0.0, step=50.0, value=float(prof["complemento_piso_enfermagem"] or 0.0))

        c9, c10, c11, c12 = st.columns(4)
        outros_acr = c9.number_input("Outros Acréscimos (R$)", min_value=0.0, step=50.0, value=0.0)
        outros_desc = c10.number_input("Outros Descontos (R$)", min_value=0.0, step=50.0, value=0.0)
        bloco = c11.selectbox("Bloco do Relatório", BLOCOS_OPCOES)
        tipo_ent = c12.selectbox("Tipo de Entrada", TIPOS_ENTRADA)

        c13, c14 = st.columns([1, 3])
        status_pag = c13.selectbox("Status Pagamento", ["Pago", "Pendente"])
        obs = c14.text_input("Observação")

        prev = calcular_valores_folha(bruto_base, qtd_plantoes, val_plantao, outros_acr, outros_desc, pct_imp, piso_enf)
        st.info(
            f"Prévia: Bruto Tributável **{fmt_brl(prev['bruto_tributavel'])}** | "
            f"Imposto ({pct_imp:.1f}%): **{fmt_brl(prev['valor_imposto'])}** | "
            f"Líquido a Pagar: **{fmt_brl(prev['valor_liquido'])}**"
        )

        if st.button("Lançar na Folha", type="primary"):
            liq = lancar_folha(
                comp_atual["id"],
                mun_atual["id"],
                {
                    "unidade_id": uni_options.get(uni_sel) if uni_sel else None,
                    "profissional_id": prof["id"],
                    "funcao_snapshot": funcao,
                    "tipo_vinculo": vinc,
                    "percentual_imposto": pct_imp,
                    "valor_bruto_base": bruto_base,
                    "qtd_plantoes_extras": qtd_plantoes,
                    "valor_unitario_plantao": val_plantao,
                    "complemento_piso_enfermagem": piso_enf,
                    "outros_acrescimos": outros_acr,
                    "outros_descontos": outros_desc,
                    "bloco_relatorio": bloco,
                    "tipo_entrada": tipo_ent,
                    "status_pagamento": status_pag,
                    "observacao": obs,
                },
            )
            st.success(f"Lançamento efetuado para {prof['nome_completo']} — Líquido: {fmt_brl(liq)}")
            st.rerun()

    st.divider()
    folhas = listar_folha(comp_atual["id"])
    if not folhas:
        st.info("Nenhum lançamento na folha para esta competência.")
        return

    df = pd.DataFrame(folhas)
    cols = [
        "id", "nome_completo", "funcao_snapshot", "tipo_vinculo", "nome_unidade",
        "valor_bruto_tributavel", "valor_imposto", "complemento_piso_enfermagem",
        "valor_liquido", "bloco_relatorio", "status_pagamento",
    ]
    st.dataframe(df[cols], use_container_width=True, hide_index=True)

    with st.expander("Excluir Lançamento"):
        item_map = {f"#{f['id']} - {f['nome_completo']} ({fmt_brl(f['valor_liquido'])})": f["id"] for f in folhas}
        sel_del = st.selectbox("Selecione o registro para remover", list(item_map.keys()))
        if st.button("Remover Registro Selecionado"):
            excluir_folha(item_map[sel_del])
            st.warning("Registro removido da folha.")
            st.rerun()


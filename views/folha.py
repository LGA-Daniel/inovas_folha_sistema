from datetime import date
import streamlit as st
from reports import fmt_brl
from services.core import (
    atualizar_folha,
    calcular_bruto_gross_up,
    calcular_folha_contabil,
    confirmar_pagamento_folha,
    confirmar_pagamento_item,
    excluir_folha,
    existe_lancamento_folha,
    gerar_folha_automatica,
    lancar_folha,
    listar_folha,
    listar_profissionais,
    listar_unidades,
)
from views.cadastros import (
    TIPOS_CONTRATO_PF_CLT,
    TIPOS_CONTRATO_PF_PRESTADOR,
    _tem_contrato_registrado,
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


def _folha_meta(tipo_folha: str) -> dict:
    if tipo_folha == "CLT":
        return {
            "titulo": "Folha CLT",
            "subtitulo": "INSS progressivo, IRRF, FGTS patronal (8%), INSS patronal (20%) e provisões de férias + 1/3 e 13º.",
            "tipo_vinculo": "PF",
            "is_clt": True,
            "is_pj": False,
            "val_label": "Salário Base Bruto (R$)",
            "regimes": ["CLT"],
            "conta_default": "3.1.1.01 — Salários e Ordenados CLT",
            "doc_label": "Nº Recibo",
            "doc_col": "Recibo",
            "empty_profs": "Nenhum profissional com contrato CLT / temporário registrado. Cadastre em **Recursos Humanos → Contratos CLT**.",
            "empty_folha": "Nenhum lançamento na Folha CLT para esta competência.",
        }
    if tipo_folha == "PF":
        return {
            "titulo": "Folha PF",
            "subtitulo": "Prestadores Pessoa Física (RPA / autônomo): INSS retido (11% até o teto), INSS patronal (20%), IRRF progressivo e ISS.",
            "tipo_vinculo": "PF",
            "is_clt": False,
            "is_pj": False,
            "val_label": "Valor Base Mensal / Contrato (R$)",
            "regimes": ["RPA / Autônomo", "Prestador PF (Não CLT)"],
            "conta_default": "3.1.2.01 — Serviços de Terceiros PF (RPA)",
            "doc_label": "Nº RPA / Recibo",
            "doc_col": "RPA",
            "empty_profs": "Nenhum prestador com contrato PF (não CLT) registrado. Cadastre em **Recursos Humanos → Contratos PF**.",
            "empty_folha": "Nenhum lançamento na Folha PF para esta competência.",
        }
    return {
        "titulo": "Folha PJ",
        "subtitulo": "Prestadores Pessoa Jurídica: por padrão sem retenção (impostos por conta do prestador).",
        "tipo_vinculo": "PJ",
        "is_clt": False,
        "is_pj": True,
        "val_label": "Valor Base Mensal / Contrato (R$)",
        "regimes": ["Sem Retenção (Por conta do prestador)", "Simples Nacional", "Lucro Presumido / Real"],
        "conta_default": "3.1.2.02 — Serviços de Terceiros PJ",
        "doc_label": "Nº NFS-e *",
        "doc_col": "NFS-e",
        "empty_profs": "Nenhum prestador com contrato PJ registrado. Cadastre em **Recursos Humanos → Contratos PJ**.",
        "empty_folha": "Nenhum lançamento na Folha PJ para esta competência.",
    }


def _filtrar_profs_folha(profs: list, tipo_folha: str) -> list:
    if tipo_folha == "CLT":
        return [
            p for p in profs
            if p["tipo_vinculo"] == "PF" and _tem_contrato_registrado(p) and p.get("tipo_contrato_trabalho") in TIPOS_CONTRATO_PF_CLT
        ]
    if tipo_folha == "PF":
        return [
            p for p in profs
            if p["tipo_vinculo"] == "PF" and _tem_contrato_registrado(p) and p.get("tipo_contrato_trabalho") in TIPOS_CONTRATO_PF_PRESTADOR
        ]
    return [
        p for p in profs
        if p["tipo_vinculo"] == "PJ" and _tem_contrato_registrado(p)
    ]


@st.dialog("Lançamento na Folha", width="large")
def _modal_folha(contrato_atual: dict, comp_atual: dict, tipo_folha: str, profs: list, unidades: list, ref=None):
    meta = _folha_meta(tipo_folha)
    uni_options = {u["nome_unidade"]: u["id"] for u in unidades}
    uni_names = list(uni_options.keys())

    if ref:
        prof = ref
        st.markdown(f"**{meta['titulo']} — Edição:** {ref['nome_completo']}")
        ja_lancado = False
    else:
        prof_map = {f"{p['nome_completo']} ({p['funcao']} — {p.get('tipo_contrato_trabalho') or ''})": p for p in profs}
        prof_label = st.selectbox("Profissional / Prestador *", list(prof_map.keys()), key=f"m_folha_prof_{tipo_folha}")
        prof = prof_map[prof_label]
        ja_lancado = existe_lancamento_folha(comp_atual["id"], prof["id"], tipo_folha)
        if ja_lancado:
            st.warning("Este profissional/prestador já possui lançamento nesta competência e folha.", icon="⚠️")

    base_uni = ref.get("nome_unidade") if ref else prof.get("nome_unidade")
    default_uni_idx = uni_names.index(base_uni) if base_uni in uni_names else 0
    default_reg = ref.get("regime_tributario") if ref else meta["regimes"][0]
    reg_idx = meta["regimes"].index(default_reg) if default_reg in meta["regimes"] else 0

    default_bloco = ref.get("bloco_relatorio") if ref else BLOCOS_OPCOES[0]
    bloco_idx = BLOCOS_OPCOES.index(default_bloco) if default_bloco in BLOCOS_OPCOES else 0

    default_tent = ref.get("tipo_entrada") if ref else TIPOS_ENTRADA[0]
    tent_idx = TIPOS_ENTRADA.index(default_tent) if default_tent in TIPOS_ENTRADA else 0

    status_opts = ["Pendente", "Pago"]
    default_stat = ref.get("status_pagamento") if ref else "Pendente"
    stat_idx = status_opts.index(default_stat) if default_stat in status_opts else 0

    # Alíquota ISS inicial inferida no modo edição
    iss_init = 0.0
    if ref and float(ref.get("valor_bruto_tributavel") or 0.0) > 0:
        iss_init = round((float(ref.get("iss_retido") or 0.0) / float(ref["valor_bruto_tributavel"])) * 100.0, 2)

    form_suffix = f"edit_{ref['id']}" if ref else f"novo_{prof['id']}"
    form_key = f"form_modal_folha_{tipo_folha}_{form_suffix}"

    usar_gross_up = False
    pct_gross_up_extra = 0.0
    if meta["is_pj"]:
        g1, g2 = st.columns([2.2, 1.4], vertical_alignment="bottom")
        usar_gross_up = g1.checkbox(
            "Cálculo inverso (Gross-up: informar líquido desejado)",
            value=False,
            key=f"m_folha_gu_{form_suffix}",
        )
        if usar_gross_up:
            pct_gross_up_extra = g2.number_input(
                "% Imposto p/ cobrir (se sem retenção)",
                min_value=0.0,
                max_value=50.0,
                step=0.5,
                value=float(prof.get("percentual_imposto") or 15.0),
                key=f"m_folha_gu_pct_{form_suffix}",
            )

    with st.form(form_key):
        c1, c2, c3, c4 = st.columns([1.8, 1.5, 1.3, 1.0])
        uni_sel = c1.selectbox("Unidade de Saúde", uni_names, index=default_uni_idx) if uni_names else None
        funcao = c2.text_input("Função", value=(ref.get("funcao_snapshot") if ref else prof.get("funcao")) or "")
        regime = c3.selectbox("Regime Tributário", meta["regimes"], index=reg_idx)
        if meta["is_clt"]:
            aliq_iss = 0.0
            deps_irrf = int(c4.number_input("Dependentes IRRF", min_value=0, step=1, value=0))
        else:
            deps_irrf = 0
            aliq_iss = c4.number_input("Alíquota ISS (%)", min_value=0.0, max_value=5.0, step=0.5, value=float(iss_init))

        c5, c6, c7, c8 = st.columns(4)
        base_label = "Líquido Desejado (R$)" if (meta["is_pj"] and usar_gross_up) else meta["val_label"]
        valor_informado = c5.number_input(
            base_label,
            min_value=0.0,
            step=100.0,
            value=float(ref["valor_bruto_base"] if ref else (prof.get("salario_base_bruto") or 0.0)),
        )
        bruto_base = valor_informado
        gross_up_pct_efetivo = 0.0
        if meta["is_pj"] and usar_gross_up:
            if regime == "Sem Retenção (Por conta do prestador)":
                gross_up_pct_efetivo = pct_gross_up_extra
            elif regime == "Simples Nacional":
                gross_up_pct_efetivo = aliq_iss
            else:
                gross_up_pct_efetivo = 1.5 + 4.65 + aliq_iss
            bruto_base = calcular_bruto_gross_up(valor_informado, gross_up_pct_efetivo)
        qtd_plantoes = c6.number_input(
            "Qtd. Plantões Extras",
            min_value=0.0,
            step=1.0,
            value=float(ref.get("qtd_plantoes_extras") or 0.0) if ref else 0.0,
        )
        val_plantao = c7.number_input(
            "Valor Unit. Plantão (R$)",
            min_value=0.0,
            step=50.0,
            value=float(ref["valor_unitario_plantao"] if ref else (prof.get("valor_plantao_unitario") or 0.0)),
        )
        if meta["is_clt"]:
            piso_enf = c8.number_input(
                "Piso Enfermagem (Isento)",
                min_value=0.0,
                step=50.0,
                value=float(ref["complemento_piso_enfermagem"] if ref else (prof.get("complemento_piso_enfermagem") or 0.0)),
            )
        else:
            c8.text_input("Piso Enfermagem", value="Não aplicável", disabled=True)
            piso_enf = 0.0

        c9, c10, c11, c12 = st.columns(4)
        outros_acr = c9.number_input("Outros Acréscimos Trib. (R$)", min_value=0.0, step=50.0, value=float(ref.get("outros_acrescimos") or 0.0) if ref else 0.0)
        desc_trib = c10.number_input("Desc. Tributáveis / Faltas (R$)", min_value=0.0, step=50.0, value=float(ref.get("descontos_tributaveis") or 0.0) if ref else 0.0)
        outros_desc = c11.number_input("Desc. Não Trib. / Adiant. (R$)", min_value=0.0, step=50.0, value=float(ref.get("outros_descontos") or 0.0) if ref else 0.0)
        bloco = c12.selectbox("Bloco do Relatório", BLOCOS_OPCOES, index=bloco_idx)

        st.markdown("##### Rastreabilidade Contábil & Pagamento")
        r1, r2, r3, r4 = st.columns([1.2, 1.4, 1.8, 1.4])
        tipo_ent = r1.selectbox("Tipo de Entrada", TIPOS_ENTRADA, index=tent_idx)
        num_doc = r2.text_input(meta["doc_label"], value=(ref.get("num_documento") or "") if ref else "")
        conta_contabil = r3.text_input("Conta Contábil", value=(ref.get("conta_contabil") or meta["conta_default"]) if ref else meta["conta_default"])
        centro_custo = r4.text_input("Centro de Custo", value=(ref.get("centro_custo") or uni_sel or "") if ref else (uni_sel or ""))

        p1, p2, p3, p4 = st.columns([1.1, 1.2, 1.4, 2.3])
        status_pag = p1.selectbox("Status Pagamento", status_opts, index=stat_idx)
        data_pag = p2.text_input("Data Pagamento", value=(ref.get("data_pagamento") or "") if ref else "")
        comp_ref = p3.text_input("Ref. Comprovante", value=(ref.get("comprovante_ref") or "") if ref else "")
        obs = p4.text_input("Observação", value=(ref.get("observacao") or "") if ref else "")

        banco_s = ref.get("banco_snapshot") if ref else prof.get("banco")
        ag_s = ref.get("agencia_snapshot") if ref else prof.get("agencia")
        cc_s = ref.get("conta_snapshot") if ref else prof.get("conta")
        pix_s = ref.get("chave_pix_snapshot") if ref else prof.get("chave_pix")
        if banco_s or pix_s:
            st.caption(
                f"Dados bancários (snapshot): Banco **{banco_s or '—'}** · "
                f"Ag. **{ag_s or '—'}** · Conta **{cc_s or '—'}** · PIX **{pix_s or '—'}**"
            )

        prev = calcular_folha_contabil(
            tipo_folha=tipo_folha,
            bruto_base=bruto_base,
            qtd_plantoes=qtd_plantoes,
            val_unit_plantao=val_plantao,
            outros_acr=outros_acr,
            descontos_tributaveis=desc_trib,
            outros_desc=outros_desc,
            piso_enf=piso_enf,
            regime_tributario=regime,
            dependentes_irrf=deps_irrf,
            aliquota_iss=aliq_iss,
        )
        if meta["is_clt"]:
            st.info(
                f"**Prévia CLT:** Bruto Trib. **{fmt_brl(prev['bruto_tributavel'])}** | "
                f"INSS Emp.: **{fmt_brl(prev['inss_retido'])}** | IRRF: **{fmt_brl(prev['irrf_retido'])}** | "
                f"Líquido: **{fmt_brl(prev['valor_liquido'])}**  \n"
                f"_Encargos:_ FGTS **{fmt_brl(prev['fgts_patronal'])}** · INSS Pat. **{fmt_brl(prev['inss_patronal'])}** | "
                f"_Provisões:_ Férias+1/3 **{fmt_brl(prev['provisao_ferias'])}** · 13º **{fmt_brl(prev['provisao_13'])}**"
            )
        elif meta["is_pj"]:
            gu_note = ""
            if usar_gross_up:
                dif_gu = round(bruto_base - valor_informado, 2)
                gu_note = (
                    f"  \n_Cálculo Inverso (Gross-up {gross_up_pct_efetivo:.2f}%):_ "
                    f"Líquido Alvo **{fmt_brl(valor_informado)}** → Bruto Calculado **{fmt_brl(bruto_base)}** "
                    f"(cobertura de impostos: **{fmt_brl(dif_gu)}**)"
                )
            st.info(
                f"**Prévia PJ ({regime}):** Bruto Trib. **{fmt_brl(prev['bruto_tributavel'])}** | "
                f"IRRF: **{fmt_brl(prev['irrf_retido'])}** | CSRF: **{fmt_brl(prev['csrf_retido'])}** | "
                f"ISS: **{fmt_brl(prev['iss_retido'])}** | **Líquido: {fmt_brl(prev['valor_liquido'])}**"
                f"{gu_note}"
            )
        else:
            st.info(
                f"**Prévia PF ({regime}):** Bruto Trib. **{fmt_brl(prev['bruto_tributavel'])}** | "
                f"INSS Retido: **{fmt_brl(prev['inss_retido'])}** | IRRF: **{fmt_brl(prev['irrf_retido'])}** | "
                f"ISS: **{fmt_brl(prev['iss_retido'])}** | Líquido: **{fmt_brl(prev['valor_liquido'])}**  \n"
                f"_INSS Patronal (20%):_ **{fmt_brl(prev['inss_patronal'])}**"
            )

        c_ok, c_cancel = st.columns(2)
        salvar = c_ok.form_submit_button(
            "Salvar Alterações" if ref else "Lançar na Folha",
            type="primary",
            disabled=ja_lancado,
            use_container_width=True,
        )
        cancelar = c_cancel.form_submit_button("Cancelar", use_container_width=True)

        if cancelar:
            st.rerun()
        if salvar:
            if meta["is_pj"] and status_pag == "Pago" and not num_doc.strip():
                st.error("Para pagamento PJ efetivado, informe o Nº da NFS-e.")
            else:
                payload = {
                    "unidade_id": uni_options.get(uni_sel) if uni_sel else None,
                    "profissional_id": prof["id"],
                    "funcao_snapshot": funcao,
                    "tipo_vinculo": meta["tipo_vinculo"],
                    "tipo_folha": tipo_folha,
                    "valor_bruto_base": bruto_base,
                    "qtd_plantoes_extras": qtd_plantoes,
                    "valor_unitario_plantao": val_plantao,
                    "complemento_piso_enfermagem": piso_enf,
                    "outros_acrescimos": outros_acr,
                    "descontos_tributaveis": desc_trib,
                    "outros_descontos": outros_desc,
                    "regime_tributario": regime,
                    "dependentes_irrf": deps_irrf,
                    "aliquota_iss": aliq_iss,
                    "bloco_relatorio": bloco,
                    "tipo_entrada": tipo_ent,
                    "num_documento": num_doc,
                    "conta_contabil": conta_contabil,
                    "centro_custo": centro_custo,
                    "comprovante_ref": comp_ref,
                    "banco_snapshot": banco_s or "",
                    "agencia_snapshot": ag_s or "",
                    "conta_snapshot": cc_s or "",
                    "chave_pix_snapshot": pix_s or "",
                    "status_pagamento": status_pag,
                    "data_pagamento": data_pag or (str(date.today()) if status_pag == "Pago" else ""),
                    "observacao": obs,
                }
                try:
                    if ref:
                        atualizar_folha(ref["id"], payload)
                    else:
                        lancar_folha(comp_atual["id"], contrato_atual["id"], payload)
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))


@st.dialog("Confirmar Lançamento Automático")
def _modal_gerar_folha_automatica(contrato_atual: dict, comp_atual: dict, tipo_folha: str, profs: list):
    meta = _folha_meta(tipo_folha)
    ativos = [p for p in profs if p.get("status_vinculo") == "Ativo"]
    pendentes = [p for p in ativos if not existe_lancamento_folha(comp_atual["id"], p["id"], tipo_folha)]
    ja_lancados = len(ativos) - len(pendentes)

    st.write(
        f"Deseja lançar automaticamente a **{meta['titulo']}** para a competência **{comp_atual['competencia_str']}**?"
    )
    if pendentes:
        st.info(
            f"**{len(pendentes)}** contrato(s) ativo(s) serão lançados com status **Pendente**"
            + (f" ({ja_lancados} já lançado(s) serão mantidos)." if ja_lancados else ".")
        )
    else:
        st.warning("Todos os contratos ativos desta categoria já possuem lançamento nesta competência.")

    c1, c2 = st.columns(2)
    if c1.button("Confirmar Lançamento", type="primary", disabled=not bool(pendentes), use_container_width=True, key=f"conf_auto_{tipo_folha}"):
        try:
            criados, pulados = gerar_folha_automatica(comp_atual["id"], contrato_atual["id"], tipo_folha, profs)
            st.toast(f"{criados} lançamento(s) gerado(s) ({pulados} já existente(s)).", icon="✅")
            st.rerun()
        except ValueError as err:
            st.error(str(err))
    if c2.button("Cancelar", use_container_width=True, key=f"canc_auto_{tipo_folha}"):
        st.rerun()


@st.dialog("Confirmar Exclusão")
def _modal_excluir_folha(item):
    st.warning(f"Deseja realmente remover o lançamento de **{item['nome_completo']}** ({fmt_brl(item['valor_liquido'])})?")
    c1, c2 = st.columns(2)
    if c1.button("Confirmar Exclusão", type="primary", use_container_width=True, key=f"conf_del_f_{item['id']}"):
        try:
            excluir_folha(item["id"])
            st.rerun()
        except ValueError as err:
            st.error(str(err))
    if c2.button("Cancelar", use_container_width=True, key=f"canc_del_f_{item['id']}"):
        st.rerun()


@st.dialog("Confirmar Pagamento do Item")
def _modal_confirmar_pagamento_item(item):
    st.markdown(f"**{item['nome_completo']}** — Líquido: **{fmt_brl(item['valor_liquido'])}**")
    with st.form(f"form_cpag_item_{item['id']}"):
        data_pag = st.text_input("Data do Pagamento (AAAA-MM-DD)", value=item.get("data_pagamento") or str(date.today()))
        obs = st.text_area("Observações", value=item.get("observacao") or "")
        c1, c2 = st.columns(2)
        confirmar = c1.form_submit_button("Confirmar Pagamento", type="primary", use_container_width=True)
        cancelar = c2.form_submit_button("Cancelar", use_container_width=True)
        if cancelar:
            st.rerun()
        if confirmar:
            try:
                confirmar_pagamento_item(item["id"], data_pag.strip() or str(date.today()), obs)
                st.toast("Pagamento confirmado!", icon="✅")
                st.rerun()
            except ValueError as err:
                st.error(str(err))


@st.dialog("Confirmar Pagamento da Folha")
def _modal_confirmar_pagamento(comp_atual: dict, tipo_folha: str, folhas: list):
    meta = _folha_meta(tipo_folha)
    pendentes = [f for f in folhas if f.get("status_pagamento") != "Pago"]
    st.write(f"Deseja confirmar o pagamento de todos os itens pendentes da **{meta['titulo']} ({comp_atual['competencia_str']})**?")
    if not pendentes:
        st.info("Todos os lançamentos desta folha já estão com status **Pago**.")
        if st.button("Fechar", use_container_width=True, key=f"close_cpag_{tipo_folha}"):
            st.rerun()
        return

    st.info(f"**{len(pendentes)}** lançamento(s) serão alterados para **Pago**.")
    data_pag = st.text_input("Data do Pagamento (AAAA-MM-DD)", value=str(date.today()), key=f"dt_cpag_{tipo_folha}")
    c1, c2 = st.columns(2)
    if c1.button("Confirmar Pagamento", type="primary", use_container_width=True, key=f"conf_cpag_{tipo_folha}"):
        try:
            qtd = confirmar_pagamento_folha(comp_atual["id"], tipo_folha, data_pag.strip() or str(date.today()))
            st.toast(f"{qtd} lançamento(s) marcado(s) como Pago.", icon="✅")
            st.rerun()
        except ValueError as err:
            st.error(str(err))
    if c2.button("Cancelar", use_container_width=True, key=f"canc_cpag_{tipo_folha}"):
        st.rerun()


def render_folha(contrato_atual, comp_atual, tipo_folha: str = "CLT"):
    meta = _folha_meta(tipo_folha)
    fechada = comp_atual.get("status_fechamento") == "Fechada"
    profs = _filtrar_profs_folha(listar_profissionais(contrato_atual["id"]), tipo_folha)
    unidades = listar_unidades(contrato_atual["id"])

    st.subheader(f"{meta['titulo']} ({comp_atual['competencia_str']})")
    st.caption(meta["subtitulo"])

    if fechada:
        st.warning("Esta competência está **Fechada**. Novos lançamentos, edições, confirmações de pagamento e exclusões estão bloqueados.", icon="🔒")

    folhas = listar_folha(comp_atual["id"], tipo_folha)
    tot_bruto = sum(float(f["valor_bruto_tributavel"] or 0.0) for f in folhas)
    tot_ret = sum(float(f["valor_imposto"] or 0.0) for f in folhas)
    tot_enc = sum(float(f.get("fgts_patronal") or 0.0) + float(f.get("inss_patronal") or 0.0) for f in folhas)
    tot_prov = sum(float(f.get("provisao_ferias") or 0.0) + float(f.get("provisao_13") or 0.0) for f in folhas)
    tot_liq = sum(float(f["valor_liquido"] or 0.0) for f in folhas)
    qtd_pendentes = sum(1 for f in folhas if f.get("status_pagamento") != "Pago")

    if meta["is_clt"]:
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Bruto Tributável", fmt_brl(tot_bruto))
        m2.metric("Retenções (INSS+IRRF)", fmt_brl(tot_ret))
        m3.metric("Encargos Patronais", fmt_brl(tot_enc))
        m4.metric("Provisões (Férias+13º)", fmt_brl(tot_prov))
        m5.metric("Líquido a Pagar", fmt_brl(tot_liq))
    elif meta["is_pj"]:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Lançamentos", len(folhas))
        m2.metric("Bruto Tributável", fmt_brl(tot_bruto))
        m3.metric("Retenções (IRRF+CSRF+ISS)", fmt_brl(tot_ret))
        m4.metric("Líquido a Pagar", fmt_brl(tot_liq))
    else:
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Lançamentos", len(folhas))
        m2.metric("Bruto Tributável", fmt_brl(tot_bruto))
        m3.metric("Retenções (INSS+IRRF+ISS)", fmt_brl(tot_ret))
        m4.metric("INSS Patronal (20%)", fmt_brl(tot_enc))
        m5.metric("Líquido a Pagar", fmt_brl(tot_liq))

    if not fechada:
        with st.container(border=True):
            _sp, b1, b2, b3 = st.columns([2.6, 1.3, 1.3, 1.3], vertical_alignment="center")
            with b1:
                if st.button("⚡ Lançar Folha (Automático)", use_container_width=True, disabled=not bool(profs), key=f"btn_auto_{tipo_folha}"):
                    _modal_gerar_folha_automatica(contrato_atual, comp_atual, tipo_folha, profs)
            with b2:
                if st.button("✅ Confirmar Pagamento", use_container_width=True, disabled=qtd_pendentes == 0, key=f"btn_conf_pag_{tipo_folha}"):
                    _modal_confirmar_pagamento(comp_atual, tipo_folha, folhas)
            with b3:
                if st.button("+ Novo Lançamento", type="primary", use_container_width=True, disabled=not bool(profs), key=f"btn_novo_folha_{tipo_folha}"):
                    _modal_folha(contrato_atual, comp_atual, tipo_folha, profs, unidades, None)

    st.divider()
    if not profs:
        st.info(meta["empty_profs"])
    if not folhas:
        st.info(meta["empty_folha"])
        return

    col_specs = [1.9, 1.3, 1.0, 1.1, 1.0, 1.0, 1.1, 0.9, 1.3]
    headers = ["Nome / Razão Social", "Função", meta["doc_col"], "Bruto Trib.", "Retenções", "Encargos", "Líquido", "Status", "Ações"]
    cols_h = st.columns(col_specs)
    for col, label in zip(cols_h, headers):
        col.markdown(f"**{label}**")
    st.markdown("<hr style='margin:0.25rem 0 0.45rem 0;'>", unsafe_allow_html=True)

    for f in folhas:
        enc_row = float(f.get("fgts_patronal") or 0.0) + float(f.get("inss_patronal") or 0.0)
        is_pago = f.get("status_pagamento") == "Pago"
        cols = st.columns(col_specs, vertical_alignment="center")
        cols[0].write(f["nome_completo"])
        cols[1].write(f.get("funcao_snapshot") or "—")
        cols[2].write(f.get("num_documento") or "—")
        cols[3].write(fmt_brl(f["valor_bruto_tributavel"]))
        cols[4].write(fmt_brl(f["valor_imposto"]))
        cols[5].write(fmt_brl(enc_row))
        cols[6].write(fmt_brl(f["valor_liquido"]))
        cols[7].write(f.get("status_pagamento") or "—")
        with cols[8]:
            a1, a2, a3 = st.columns(3)
            if a1.button("✅", key=f"pag_folha_{tipo_folha}_{f['id']}", help="Pagamento já confirmado" if is_pago else "Confirmar pagamento", disabled=fechada or is_pago, use_container_width=True):
                _modal_confirmar_pagamento_item(f)
            if a2.button("✏️", key=f"edit_folha_{tipo_folha}_{f['id']}", help="Lançamento pago (bloqueado)" if is_pago else "Editar lançamento", disabled=fechada or is_pago, use_container_width=True):
                _modal_folha(contrato_atual, comp_atual, tipo_folha, profs, unidades, f)
            if a3.button("🗑️", key=f"del_folha_{tipo_folha}_{f['id']}", help="Lançamento pago (bloqueado)" if is_pago else "Excluir lançamento", disabled=fechada or is_pago, use_container_width=True):
                _modal_excluir_folha(f)
        st.markdown("<hr style='margin:0.2rem 0 0.35rem 0; opacity:0.45;'>", unsafe_allow_html=True)

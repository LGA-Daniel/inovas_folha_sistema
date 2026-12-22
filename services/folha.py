from database import get_conn
from services.competencias import competencia_esta_fechada

def calcular_valores_folha(
    bruto_base: float,
    qtd_plantoes: float,
    val_unit_plantao: float,
    outros_acr: float,
    outros_desc: float,
    pct_imp: float,
    piso_enf: float,
) -> dict:
    total_plantoes = round(qtd_plantoes * val_unit_plantao, 2)
    bruto_tributavel = round(bruto_base + total_plantoes + outros_acr, 2)
    valor_imposto = round(bruto_tributavel * (pct_imp / 100.0), 2)
    valor_liquido = round((bruto_tributavel - valor_imposto - outros_desc) + piso_enf, 2)
    return {
        "total_plantoes": total_plantoes,
        "bruto_tributavel": bruto_tributavel,
        "valor_imposto": valor_imposto,
        "valor_liquido": valor_liquido,
    }


# Tabelas de referência (INSS / IRRF progressivos)
INSS_TETO_BASE = 8157.41
INSS_FAIXAS = [
    (1518.00, 0.075),
    (2793.88, 0.09),
    (4190.83, 0.12),
    (8157.41, 0.14),
]
IRRF_DEDUCAO_DEPENDENTE = 189.59
IRRF_DESCONTO_SIMPLIFICADO = 607.20
IRRF_FAIXAS = [
    (2428.80, 0.00, 0.00),
    (2826.65, 0.075, 182.16),
    (3751.05, 0.15, 394.16),
    (4664.68, 0.225, 675.49),
    (float("inf"), 0.275, 908.73),
]


def _calcular_inss_progressivo(base: float) -> float:
    base_lim = min(max(base, 0.0), INSS_TETO_BASE)
    inss = 0.0
    anterior = 0.0
    for limite, aliq in INSS_FAIXAS:
        if base_lim <= anterior:
            break
        faixa = min(base_lim, limite) - anterior
        inss += faixa * aliq
        anterior = limite
    return round(inss, 2)


def _calcular_irrf_progressivo(bruto_trib: float, inss_retido: float, dependentes: int = 0) -> tuple[float, float]:
    deducao_legal = inss_retido + (max(dependentes, 0) * IRRF_DEDUCAO_DEPENDENTE)
    deducao = max(deducao_legal, IRRF_DESCONTO_SIMPLIFICADO)
    base_irrf = round(max(bruto_trib - deducao, 0.0), 2)
    irrf = 0.0
    for limite, aliq, parcela in IRRF_FAIXAS:
        if base_irrf <= limite:
            irrf = max((base_irrf * aliq) - parcela, 0.0)
            break
    return base_irrf, round(irrf, 2)


def calcular_bruto_gross_up(liquido_desejado: float, aliquota_total_pct: float) -> float:
    """Cálculo inverso (gross-up): retorna o bruto necessário para sobrar o líquido desejado após os impostos."""
    r = max(min(float(aliquota_total_pct or 0.0), 99.0), 0.0) / 100.0
    if r <= 0.0:
        return round(max(float(liquido_desejado or 0.0), 0.0), 2)
    return round(max(float(liquido_desejado or 0.0), 0.0) / (1.0 - r), 2)


def calcular_folha_contabil(
    tipo_folha: str,
    bruto_base: float,
    qtd_plantoes: float,
    val_unit_plantao: float,
    outros_acr: float,
    descontos_tributaveis: float,
    outros_desc: float,
    piso_enf: float,
    regime_tributario: str = "",
    dependentes_irrf: int = 0,
    aliquota_iss: float = 0.0,
) -> dict:
    """Calcula a folha por regime (CLT, PF/RPA ou PJ) separando retenções, encargos patronais e provisões."""
    total_plantoes = round(qtd_plantoes * val_unit_plantao, 2)
    bruto_tributavel = round(max(bruto_base + total_plantoes + outros_acr - descontos_tributaveis, 0.0), 2)

    base_inss = 0.0
    inss_retido = 0.0
    base_irrf = 0.0
    irrf_retido = 0.0
    csrf_retido = 0.0
    iss_retido = 0.0
    fgts_patronal = 0.0
    inss_patronal = 0.0
    provisao_ferias = 0.0
    provisao_13 = 0.0

    if tipo_folha == "CLT":
        base_inss = round(min(bruto_tributavel, INSS_TETO_BASE), 2)
        inss_retido = _calcular_inss_progressivo(bruto_tributavel)
        base_irrf, irrf_retido = _calcular_irrf_progressivo(bruto_tributavel, inss_retido, dependentes_irrf)
        fgts_patronal = round(bruto_tributavel * 0.08, 2)
        inss_patronal = round(bruto_tributavel * 0.20, 2)
        provisao_ferias = round((bruto_tributavel / 12.0) * (4.0 / 3.0), 2)
        provisao_13 = round(bruto_tributavel / 12.0, 2)
    elif tipo_folha == "PF":
        base_inss = round(min(bruto_tributavel, INSS_TETO_BASE), 2)
        inss_retido = round(base_inss * 0.11, 2)
        base_irrf, irrf_retido = _calcular_irrf_progressivo(bruto_tributavel, inss_retido, dependentes_irrf)
        iss_retido = round(bruto_tributavel * (max(aliquota_iss, 0.0) / 100.0), 2)
        inss_patronal = round(bruto_tributavel * 0.20, 2)
    else:
        # PJ: por padrão sem retenção (impostos por conta do prestador)
        if regime_tributario in ("", "Sem Retenção (Por conta do prestador)"):
            irrf_retido = 0.0
            csrf_retido = 0.0
            iss_retido = 0.0
        elif regime_tributario == "Simples Nacional":
            irrf_retido = 0.0
            csrf_retido = 0.0
            iss_retido = round(bruto_tributavel * (max(aliquota_iss, 0.0) / 100.0), 2)
        else:
            irrf_retido = round(bruto_tributavel * 0.015, 2)
            csrf_retido = round(bruto_tributavel * 0.0465, 2)
            base_irrf = bruto_tributavel
            iss_retido = round(bruto_tributavel * (max(aliquota_iss, 0.0) / 100.0), 2)

    total_retencoes = round(inss_retido + irrf_retido + csrf_retido + iss_retido, 2)
    pct_efetivo = round((total_retencoes / bruto_tributavel) * 100.0, 4) if bruto_tributavel > 0 else 0.0
    total_encargos = round(fgts_patronal + inss_patronal, 2)
    total_provisoes = round(provisao_ferias + provisao_13, 2)
    valor_liquido = round((bruto_tributavel - total_retencoes - outros_desc) + piso_enf, 2)
    custo_total = round(bruto_tributavel + piso_enf + total_encargos + total_provisoes, 2)

    return {
        "total_plantoes": total_plantoes,
        "bruto_tributavel": bruto_tributavel,
        "base_inss": base_inss,
        "inss_retido": inss_retido,
        "base_irrf": base_irrf,
        "irrf_retido": irrf_retido,
        "csrf_retido": csrf_retido,
        "iss_retido": iss_retido,
        "fgts_patronal": fgts_patronal,
        "inss_patronal": inss_patronal,
        "provisao_ferias": provisao_ferias,
        "provisao_13": provisao_13,
        "valor_imposto": total_retencoes,
        "percentual_efetivo": pct_efetivo,
        "total_encargos": total_encargos,
        "total_provisoes": total_provisoes,
        "valor_liquido": valor_liquido,
        "custo_total": custo_total,
    }



def existe_lancamento_folha(comp_id: int, prof_id: int, tipo_folha: str) -> bool:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT EXISTS (
                    SELECT 1 FROM folha_pagamentos
                    WHERE competencia_id = %s AND profissional_id = %s AND tipo_folha = %s
                ) AS ex
                """,
                (comp_id, prof_id, tipo_folha),
            )
            return bool(cur.fetchone()["ex"])


def listar_folha(comp_id: int, tipo_folha: str | None = None):
    with get_conn() as conn:
        with conn.cursor() as cur:
            if tipo_folha:
                cur.execute("""
                    SELECT f.*, p.nome_completo, p.cpf_cnpj, p.conselho_uf, p.tipo_contrato_trabalho, u.nome_unidade
                    FROM folha_pagamentos f
                    JOIN profissionais p ON f.profissional_id = p.id
                    LEFT JOIN unidades_saude u ON f.unidade_id = u.id
                    WHERE f.competencia_id = %s AND f.tipo_folha = %s
                    ORDER BY f.bloco_relatorio, u.nome_unidade, p.nome_completo
                """, (comp_id, tipo_folha))
            else:
                cur.execute("""
                    SELECT f.*, p.nome_completo, p.cpf_cnpj, p.conselho_uf, p.tipo_contrato_trabalho, u.nome_unidade
                    FROM folha_pagamentos f
                    JOIN profissionais p ON f.profissional_id = p.id
                    LEFT JOIN unidades_saude u ON f.unidade_id = u.id
                    WHERE f.competencia_id = %s
                    ORDER BY f.tipo_folha, f.bloco_relatorio, u.nome_unidade, p.nome_completo
                """, (comp_id,))
            return cur.fetchall()


def resumo_blocos_folha(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT bloco_relatorio,
                       COUNT(*) AS qtd,
                       SUM(valor_bruto_tributavel) AS bruto_trib,
                       SUM(valor_imposto) AS impostos,
                       SUM(COALESCE(fgts_patronal, 0) + COALESCE(inss_patronal, 0)) AS encargos,
                       SUM(complemento_piso_enfermagem) AS piso_enf,
                       SUM(valor_liquido) AS liquido
                FROM folha_pagamentos
                WHERE competencia_id = %s
                GROUP BY bloco_relatorio
                ORDER BY bloco_relatorio
            """, (comp_id,))
            return cur.fetchall()


def resumo_tipos_folha(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT tipo_folha, tipo_entrada, tipo_vinculo,
                       COUNT(*) AS qtd,
                       SUM(valor_bruto_tributavel) AS bruto_trib,
                       SUM(valor_imposto) AS impostos,
                       SUM(COALESCE(fgts_patronal, 0) + COALESCE(inss_patronal, 0)) AS encargos,
                       SUM(complemento_piso_enfermagem) AS piso_enf,
                       SUM(valor_liquido) AS liquido
                FROM folha_pagamentos
                WHERE competencia_id = %s
                GROUP BY tipo_folha, tipo_entrada, tipo_vinculo
                ORDER BY tipo_folha, tipo_entrada
            """, (comp_id,))
            return cur.fetchall()


def lancar_folha(comp_id: int, contrato_id: int, dados: dict) -> float:
    if competencia_esta_fechada(comp_id):
        raise ValueError("A competência está Fechada e não permite novos lançamentos.")

    tipo_folha = dados.get("tipo_folha", "PJ" if dados.get("tipo_vinculo") == "PJ" else "CLT")
    if existe_lancamento_folha(comp_id, dados["profissional_id"], tipo_folha):
        raise ValueError("Já existe lançamento para este profissional/prestador nesta competência e folha.")

    calc = calcular_folha_contabil(
        tipo_folha=tipo_folha,
        bruto_base=float(dados.get("valor_bruto_base") or 0.0),
        qtd_plantoes=float(dados.get("qtd_plantoes_extras") or 0.0),
        val_unit_plantao=float(dados.get("valor_unitario_plantao") or 0.0),
        outros_acr=float(dados.get("outros_acrescimos") or 0.0),
        descontos_tributaveis=float(dados.get("descontos_tributaveis") or 0.0),
        outros_desc=float(dados.get("outros_descontos") or 0.0),
        piso_enf=float(dados.get("complemento_piso_enfermagem") or 0.0),
        regime_tributario=dados.get("regime_tributario", ""),
        dependentes_irrf=int(dados.get("dependentes_irrf") or 0),
        aliquota_iss=float(dados.get("aliquota_iss") or 0.0),
    )

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO folha_pagamentos (
                    competencia_id, contrato_id, unidade_id, profissional_id, funcao_snapshot,
                    tipo_vinculo, tipo_folha, valor_bruto_base, qtd_plantoes_extras, valor_unitario_plantao,
                    valor_total_plantoes, valor_bruto_tributavel, percentual_imposto, valor_imposto,
                    complemento_piso_enfermagem, outros_acrescimos, descontos_tributaveis, outros_descontos,
                    base_inss, inss_retido, base_irrf, irrf_retido, csrf_retido, iss_retido,
                    fgts_patronal, inss_patronal, provisao_ferias, provisao_13,
                    valor_liquido, bloco_relatorio, tipo_entrada, regime_tributario,
                    num_documento, conta_contabil, centro_custo, comprovante_ref,
                    banco_snapshot, agencia_snapshot, conta_snapshot, chave_pix_snapshot,
                    status_pagamento, data_pagamento, observacao
                ) VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s
                )
                RETURNING id
            """, (
                comp_id,
                contrato_id,
                dados.get("unidade_id") or None,
                dados["profissional_id"],
                dados.get("funcao_snapshot", "").strip(),
                dados.get("tipo_vinculo", "PF"),
                tipo_folha,
                float(dados.get("valor_bruto_base") or 0.0),
                float(dados.get("qtd_plantoes_extras") or 0.0),
                float(dados.get("valor_unitario_plantao") or 0.0),
                calc["total_plantoes"],
                calc["bruto_tributavel"],
                calc["percentual_efetivo"],
                calc["valor_imposto"],
                float(dados.get("complemento_piso_enfermagem") or 0.0),
                float(dados.get("outros_acrescimos") or 0.0),
                float(dados.get("descontos_tributaveis") or 0.0),
                float(dados.get("outros_descontos") or 0.0),
                calc["base_inss"],
                calc["inss_retido"],
                calc["base_irrf"],
                calc["irrf_retido"],
                calc["csrf_retido"],
                calc["iss_retido"],
                calc["fgts_patronal"],
                calc["inss_patronal"],
                calc["provisao_ferias"],
                calc["provisao_13"],
                calc["valor_liquido"],
                dados.get("bloco_relatorio", "Bloco 01 - Atenção Hospitalar"),
                dados.get("tipo_entrada", "Mensalista / Plantonista"),
                dados.get("regime_tributario", "").strip(),
                dados.get("num_documento", "").strip(),
                dados.get("conta_contabil", "").strip(),
                dados.get("centro_custo", "").strip(),
                dados.get("comprovante_ref", "").strip(),
                dados.get("banco_snapshot", "").strip(),
                dados.get("agencia_snapshot", "").strip(),
                dados.get("conta_snapshot", "").strip(),
                dados.get("chave_pix_snapshot", "").strip(),
                dados.get("status_pagamento", "Pendente"),
                dados.get("data_pagamento") or None,
                dados.get("observacao", "").strip(),
            ))
            new_item_id = cur.fetchone()["id"]
            if dados.get("status_pagamento") == "Pago":
                cur.execute(
                    """
                    SELECT f.*, p.nome_completo, p.cpf_cnpj
                    FROM folha_pagamentos f
                    JOIN profissionais p ON f.profissional_id = p.id
                    WHERE f.id = %s
                    """,
                    (new_item_id,),
                )
                _registrar_mov_pagamento_individual(
                    cur,
                    cur.fetchone(),
                    dados.get("data_pagamento") or "",
                    dados.get("observacao", ""),
                )
        conn.commit()
    return calc["valor_liquido"]


def atualizar_folha(item_id: int, dados: dict) -> float:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT competencia_id, tipo_folha, status_pagamento FROM folha_pagamentos WHERE id = %s", (item_id,))
            row = cur.fetchone()
            if not row:
                raise ValueError("Lançamento não encontrado.")
            if competencia_esta_fechada(row["competencia_id"]):
                raise ValueError("A competência está Fechada e não permite edição de lançamentos.")
            if row.get("status_pagamento") == "Pago":
                raise ValueError("Lançamento marcado como Pago não pode ser alterado.")
            ja_estava_pago = False

            tipo_folha = dados.get("tipo_folha") or row.get("tipo_folha") or "CLT"
            calc = calcular_folha_contabil(
                tipo_folha=tipo_folha,
                bruto_base=float(dados.get("valor_bruto_base") or 0.0),
                qtd_plantoes=float(dados.get("qtd_plantoes_extras") or 0.0),
                val_unit_plantao=float(dados.get("valor_unitario_plantao") or 0.0),
                outros_acr=float(dados.get("outros_acrescimos") or 0.0),
                descontos_tributaveis=float(dados.get("descontos_tributaveis") or 0.0),
                outros_desc=float(dados.get("outros_descontos") or 0.0),
                piso_enf=float(dados.get("complemento_piso_enfermagem") or 0.0),
                regime_tributario=dados.get("regime_tributario", ""),
                dependentes_irrf=int(dados.get("dependentes_irrf") or 0),
                aliquota_iss=float(dados.get("aliquota_iss") or 0.0),
            )
            cur.execute("""
                UPDATE folha_pagamentos SET
                    unidade_id=%s, funcao_snapshot=%s,
                    valor_bruto_base=%s, qtd_plantoes_extras=%s, valor_unitario_plantao=%s,
                    valor_total_plantoes=%s, valor_bruto_tributavel=%s,
                    percentual_imposto=%s, valor_imposto=%s,
                    complemento_piso_enfermagem=%s, outros_acrescimos=%s,
                    descontos_tributaveis=%s, outros_descontos=%s,
                    base_inss=%s, inss_retido=%s, base_irrf=%s, irrf_retido=%s,
                    csrf_retido=%s, iss_retido=%s,
                    fgts_patronal=%s, inss_patronal=%s, provisao_ferias=%s, provisao_13=%s,
                    valor_liquido=%s, bloco_relatorio=%s, tipo_entrada=%s,
                    regime_tributario=%s, num_documento=%s, conta_contabil=%s,
                    centro_custo=%s, comprovante_ref=%s,
                    status_pagamento=%s, data_pagamento=%s, observacao=%s
                WHERE id=%s
            """, (
                dados.get("unidade_id") or None,
                dados.get("funcao_snapshot", "").strip(),
                float(dados.get("valor_bruto_base") or 0.0),
                float(dados.get("qtd_plantoes_extras") or 0.0),
                float(dados.get("valor_unitario_plantao") or 0.0),
                calc["total_plantoes"],
                calc["bruto_tributavel"],
                calc["percentual_efetivo"],
                calc["valor_imposto"],
                float(dados.get("complemento_piso_enfermagem") or 0.0),
                float(dados.get("outros_acrescimos") or 0.0),
                float(dados.get("descontos_tributaveis") or 0.0),
                float(dados.get("outros_descontos") or 0.0),
                calc["base_inss"],
                calc["inss_retido"],
                calc["base_irrf"],
                calc["irrf_retido"],
                calc["csrf_retido"],
                calc["iss_retido"],
                calc["fgts_patronal"],
                calc["inss_patronal"],
                calc["provisao_ferias"],
                calc["provisao_13"],
                calc["valor_liquido"],
                dados.get("bloco_relatorio", "Folha Regular"),
                dados.get("tipo_entrada", "Mensalista / Plantonista"),
                dados.get("regime_tributario", "").strip(),
                dados.get("num_documento", "").strip(),
                dados.get("conta_contabil", "").strip(),
                dados.get("centro_custo", "").strip(),
                dados.get("comprovante_ref", "").strip(),
                dados.get("status_pagamento", "Pendente"),
                dados.get("data_pagamento") or None,
                dados.get("observacao", "").strip(),
                item_id,
            ))
            if not ja_estava_pago and dados.get("status_pagamento") == "Pago":
                cur.execute(
                    """
                    SELECT f.*, p.nome_completo, p.cpf_cnpj
                    FROM folha_pagamentos f
                    JOIN profissionais p ON f.profissional_id = p.id
                    WHERE f.id = %s
                    """,
                    (item_id,),
                )
                _registrar_mov_pagamento_individual(
                    cur,
                    cur.fetchone(),
                    dados.get("data_pagamento") or "",
                    dados.get("observacao", ""),
                )
        conn.commit()
    return calc["valor_liquido"]


def gerar_folha_automatica(comp_id: int, contrato_id: int, tipo_folha: str, profs_elegiveis: list) -> tuple[int, int]:
    """Gera lançamentos iniciais Pendentes para todos os profissionais/prestadores Ativos ainda não lançados."""
    if competencia_esta_fechada(comp_id):
        raise ValueError("A competência está Fechada e não permite geração automática.")

    conta_map = {
        "CLT": "3.1.1.01 — Salários e Ordenados CLT",
        "PF": "3.1.2.01 — Serviços de Terceiros PF (RPA)",
        "PJ": "3.1.2.02 — Serviços de Terceiros PJ",
    }
    regime_default_map = {
        "CLT": "CLT",
        "PF": "RPA / Autônomo",
        "PJ": "Sem Retenção (Por conta do prestador)",
    }
    bloco_default_map = {
        "CLT": "Bloco 02 - Atenção Primária (ESF)",
        "PF": "Bloco 03 - Ambulatório Especializado",
        "PJ": "Bloco 01 - Atenção Hospitalar",
    }
    tipo_ent_default_map = {
        "CLT": "Enfermagem / Piso",
        "PF": "Ambulatorial Especializado",
        "PJ": "Plantonista / Cirúrgico",
    }

    criados = 0
    pulados = 0
    for p in profs_elegiveis:
        if p.get("status_vinculo") != "Ativo":
            continue
        if existe_lancamento_folha(comp_id, p["id"], tipo_folha):
            pulados += 1
            continue
        lancar_folha(
            comp_id,
            contrato_id,
            {
                "unidade_id": p.get("unidade_id"),
                "profissional_id": p["id"],
                "funcao_snapshot": p.get("funcao") or "",
                "tipo_vinculo": "PJ" if tipo_folha == "PJ" else "PF",
                "tipo_folha": tipo_folha,
                "valor_bruto_base": float(p.get("salario_base_bruto") or 0.0),
                "qtd_plantoes_extras": 0.0,
                "valor_unitario_plantao": float(p.get("valor_plantao_unitario") or 0.0),
                "complemento_piso_enfermagem": float(p.get("complemento_piso_enfermagem") or 0.0) if tipo_folha == "CLT" else 0.0,
                "outros_acrescimos": 0.0,
                "descontos_tributaveis": 0.0,
                "outros_descontos": 0.0,
                "regime_tributario": regime_default_map[tipo_folha],
                "dependentes_irrf": 0,
                "aliquota_iss": 0.0,
                "bloco_relatorio": bloco_default_map[tipo_folha],
                "tipo_entrada": tipo_ent_default_map[tipo_folha],
                "num_documento": "",
                "conta_contabil": conta_map[tipo_folha],
                "centro_custo": p.get("nome_unidade") or "",
                "comprovante_ref": "",
                "banco_snapshot": p.get("banco") or "",
                "agencia_snapshot": p.get("agencia") or "",
                "conta_snapshot": p.get("conta") or "",
                "chave_pix_snapshot": p.get("chave_pix") or "",
                "status_pagamento": "Pendente",
                "data_pagamento": None,
                "observacao": "Gerado automaticamente a partir do contrato.",
            },
        )
        criados += 1
    return criados, pulados


def _fmt_brl_local(val) -> str:
    try:
        v = float(val or 0.0)
    except Exception:
        v = 0.0
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _registrar_mov_pagamento_individual(cur, item: dict, data_pagamento: str, obs_extra: str = ""):
    """Registra movimentação individual para um item pago da folha, evitando duplicidade via origem_ref."""
    origem_ref = f"FOLHA_ITEM:{item['id']}"
    cur.execute("SELECT 1 FROM movimentacoes_financeiras WHERE origem_ref = %s", (origem_ref,))
    if cur.fetchone():
        return False

    nome = item.get("nome_completo") or "Profissional"
    doc = (item.get("cpf_cnpj") or "").strip()
    tipo_folha = item.get("tipo_folha") or "CLT"
    liquido = float(item.get("valor_liquido") or 0.0)
    bruto = float(item.get("valor_bruto_tributavel") or 0.0)
    imp = float(item.get("valor_imposto") or 0.0)

    obs_detalhe = f"{nome} ({doc or 'sem CPF/CNPJ'}) — Líquido: {_fmt_brl_local(liquido)}"
    if (obs_extra or "").strip():
        obs_detalhe = f"{obs_detalhe} | {obs_extra.strip()}"

    cur.execute(
        """
        INSERT INTO movimentacoes_financeiras (
            competencia_id, contrato_id, data_mov, tipo_mov, categoria_bloco, rubrica,
            favorecido_fornecedor, cpf_cnpj, num_documento_nf, valor_bruto, valor_imposto_retido,
            valor_liquido, comprovante_anexo, origem_ref, observacao
        ) VALUES (%s, %s, %s, 'Saida', %s, %s, %s, %s, %s, %s, %s, %s, 'Sim', %s, %s)
        """,
        (
            item["competencia_id"],
            item["contrato_id"],
            data_pagamento,
            f"Folha de Pagamento ({tipo_folha})",
            f"Pagamento Individual — {nome} ({tipo_folha})",
            nome,
            doc,
            (item.get("num_documento") or "").strip(),
            bruto,
            imp,
            liquido,
            origem_ref,
            obs_detalhe,
        ),
    )
    return True


def confirmar_pagamento_item(item_id: int, data_pagamento: str, observacao: str = ""):
    """Marca um lançamento individual da folha como Pago e reflete em movimentações (sem duplicar)."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT f.*, p.nome_completo, p.cpf_cnpj
                FROM folha_pagamentos f
                JOIN profissionais p ON f.profissional_id = p.id
                WHERE f.id = %s
                """,
                (item_id,),
            )
            item = cur.fetchone()
            if not item:
                raise ValueError("Lançamento não encontrado.")
            if competencia_esta_fechada(item["competencia_id"]):
                raise ValueError("A competência está Fechada e não permite alteração de pagamentos.")
            if item.get("status_pagamento") == "Pago":
                raise ValueError("Este item já está marcado como Pago.")

            cur.execute(
                """
                UPDATE folha_pagamentos
                SET status_pagamento = 'Pago',
                    data_pagamento = %s,
                    observacao = %s
                WHERE id = %s
                """,
                (data_pagamento, observacao.strip(), item_id),
            )
            _registrar_mov_pagamento_individual(cur, item, data_pagamento, observacao)
        conn.commit()


def confirmar_pagamento_folha(comp_id: int, tipo_folha: str, data_pagamento: str) -> int:
    """Marca apenas os itens Pendentes como Pago e registra uma única movimentação consolidada com nomes/CPFs/líquido."""
    if competencia_esta_fechada(comp_id):
        raise ValueError("A competência está Fechada e não permite alteração de pagamentos.")
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT contrato_id, competencia_str FROM competencias WHERE id = %s", (comp_id,))
            comp = cur.fetchone()
            if not comp:
                raise ValueError("Competência não encontrada.")

            cur.execute(
                """
                SELECT f.*, p.nome_completo, p.cpf_cnpj
                FROM folha_pagamentos f
                JOIN profissionais p ON f.profissional_id = p.id
                WHERE f.competencia_id = %s
                  AND f.tipo_folha = %s
                  AND f.status_pagamento <> 'Pago'
                  AND NOT EXISTS (
                      SELECT 1 FROM movimentacoes_financeiras m
                      WHERE m.origem_ref = 'FOLHA_ITEM:' || f.id::text
                  )
                ORDER BY p.nome_completo
                """,
                (comp_id, tipo_folha),
            )
            pendentes = cur.fetchall()
            if not pendentes:
                return 0

            ids = [p["id"] for p in pendentes]
            origem_ref = f"FOLHA_LOTE:{comp_id}:{tipo_folha}:{'_'.join(str(i) for i in sorted(ids))}"
            cur.execute("SELECT 1 FROM movimentacoes_financeiras WHERE origem_ref = %s", (origem_ref,))
            if cur.fetchone():
                return 0

            cur.execute(
                """
                UPDATE folha_pagamentos
                SET status_pagamento = 'Pago',
                    data_pagamento = COALESCE(NULLIF(data_pagamento, ''), %s)
                WHERE id = ANY(%s)
                """,
                (data_pagamento, ids),
            )

            tot_bruto = round(sum(float(p.get("valor_bruto_tributavel") or 0.0) for p in pendentes), 2)
            tot_imp = round(sum(float(p.get("valor_imposto") or 0.0) for p in pendentes), 2)
            tot_liq = round(sum(float(p.get("valor_liquido") or 0.0) for p in pendentes), 2)

            detalhes = [
                f"{p['nome_completo']} ({(p.get('cpf_cnpj') or 'sem CPF/CNPJ').strip()}) — Líquido: {_fmt_brl_local(p['valor_liquido'])}"
                for p in pendentes
            ]
            obs_lote = f"Pagamento da Folha {tipo_folha} ({comp['competencia_str']}): " + "; ".join(detalhes)

            cur.execute(
                """
                INSERT INTO movimentacoes_financeiras (
                    competencia_id, contrato_id, data_mov, tipo_mov, categoria_bloco, rubrica,
                    favorecido_fornecedor, cpf_cnpj, num_documento_nf, valor_bruto, valor_imposto_retido,
                    valor_liquido, comprovante_anexo, origem_ref, observacao
                ) VALUES (%s, %s, %s, 'Saida', %s, %s, %s, '', %s, %s, %s, %s, 'Sim', %s, %s)
                """,
                (
                    comp_id,
                    comp["contrato_id"],
                    data_pagamento,
                    f"Folha de Pagamento ({tipo_folha})",
                    f"Pagamento da Folha {tipo_folha} ({comp['competencia_str']})",
                    f"Múltiplos ({len(pendentes)} beneficiários)",
                    f"FOLHA-{tipo_folha}-{comp['competencia_str']}",
                    tot_bruto,
                    tot_imp,
                    tot_liq,
                    origem_ref,
                    obs_lote,
                ),
            )
        conn.commit()
    return len(ids)


def excluir_folha(item_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT competencia_id, status_pagamento FROM folha_pagamentos WHERE id = %s", (item_id,))
            row = cur.fetchone()
            if row and competencia_esta_fechada(row["competencia_id"]):
                raise ValueError("A competência está Fechada e não permite exclusão de lançamentos.")
            if row and row.get("status_pagamento") == "Pago":
                raise ValueError("Lançamento marcado como Pago não pode ser excluído.")
            cur.execute("DELETE FROM folha_pagamentos WHERE id = %s", (item_id,))
        conn.commit()

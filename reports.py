import os
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from database import get_conn

LOGO_PATH = os.path.join(os.path.dirname(__file__), "static", "img", "logo_inovas.png")

def fmt_brl(val):
    try:
        v = float(val or 0.0)
    except Exception:
        v = 0.0
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"

def calcular_conciliacao(competencia_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM competencias WHERE id = %s", (competencia_id,))
            comp = cur.fetchone()
            if not comp:
                return {}

            cur.execute("""
                SELECT
                    COALESCE(SUM(valor_bruto_base), 0) AS total_base,
                    COALESCE(SUM(valor_total_plantoes), 0) AS total_plantoes,
                    COALESCE(SUM(valor_bruto_tributavel), 0) AS total_bruto_trib,
                    COALESCE(SUM(valor_imposto), 0) AS total_impostos,
                    COALESCE(SUM(COALESCE(inss_retido, 0)), 0) AS total_inss_retido,
                    COALESCE(SUM(COALESCE(irrf_retido, 0)), 0) AS total_irrf_retido,
                    COALESCE(SUM(COALESCE(csrf_retido, 0)), 0) AS total_csrf_retido,
                    COALESCE(SUM(COALESCE(iss_retido, 0)), 0) AS total_iss_retido,
                    COALESCE(SUM(COALESCE(fgts_patronal, 0)), 0) AS total_fgts_patronal,
                    COALESCE(SUM(COALESCE(inss_patronal, 0)), 0) AS total_inss_patronal,
                    COALESCE(SUM(COALESCE(provisao_ferias, 0)), 0) AS total_provisao_ferias,
                    COALESCE(SUM(COALESCE(provisao_13, 0)), 0) AS total_provisao_13,
                    COALESCE(SUM(complemento_piso_enfermagem), 0) AS total_piso_enf,
                    COALESCE(SUM(outros_acrescimos), 0) AS total_acrescimos,
                    COALESCE(SUM(outros_descontos), 0) AS total_descontos,
                    COALESCE(SUM(valor_liquido), 0) AS total_liquido,
                    COALESCE(SUM(CASE WHEN status_pagamento = 'Pago' THEN valor_liquido ELSE 0 END), 0) AS total_liquido_pago,
                    COALESCE(SUM(CASE WHEN status_pagamento <> 'Pago' THEN valor_liquido ELSE 0 END), 0) AS total_liquido_pendente,
                    COUNT(*) AS qtd_lancamentos
                FROM folha_pagamentos
                WHERE competencia_id = %s
            """, (competencia_id,))
            folha = cur.fetchone()

            cur.execute("""
                SELECT
                    COALESCE(SUM(valor_repasse), 0) AS total_repasse_ativ,
                    COALESCE(SUM(valor_operacionalizacao), 0) AS total_op_ativ,
                    COALESCE(SUM(custo_execucao), 0) AS total_custo_ativ,
                    COALESCE(SUM(saldo_atividade), 0) AS total_saldo_ativ
                FROM atividades_saude
                WHERE competencia_id = %s
            """, (competencia_id,))
            atividades = cur.fetchone()

            cur.execute("""
                SELECT
                    COALESCE(SUM(CASE WHEN tipo_mov = 'Entrada' THEN valor_liquido ELSE 0 END), 0) AS total_entradas_extras,
                    COALESCE(SUM(CASE WHEN tipo_mov = 'Saida' THEN valor_liquido ELSE 0 END), 0) AS total_saidas_extras
                FROM movimentacoes_financeiras
                WHERE competencia_id = %s
            """, (competencia_id,))
            movs = cur.fetchone()

    repasse_folha = float(comp["valor_repasse_folha"] or 0.0)
    pct_op = float(comp["percentual_operacionalizacao"] or 0.0)
    valor_operacionalizacao_folha = round(repasse_folha * (pct_op / 100.0), 2)
    repasse_liquido_disponivel_folha = round(repasse_folha - valor_operacionalizacao_folha, 2)

    total_liquido_profissionais = float(folha["total_liquido"] or 0.0)
    total_liquido_pago = float(folha["total_liquido_pago"] or 0.0)
    total_liquido_pendente = float(folha["total_liquido_pendente"] or 0.0)
    total_impostos_retidos = float(folha["total_impostos"] or 0.0)
    total_fgts_patronal = float(folha["total_fgts_patronal"] or 0.0)
    total_inss_patronal = float(folha["total_inss_patronal"] or 0.0)
    total_encargos_patronais = round(total_fgts_patronal + total_inss_patronal, 2)
    total_provisao_ferias = float(folha["total_provisao_ferias"] or 0.0)
    total_provisao_13 = float(folha["total_provisao_13"] or 0.0)
    total_provisoes = round(total_provisao_ferias + total_provisao_13, 2)
    total_bruto_folha_geral = round(float(folha["total_bruto_trib"] or 0.0) + float(folha["total_piso_enf"] or 0.0) + float(folha["total_acrescimos"] or 0.0), 2)
    custo_total_competencia = round(total_bruto_folha_geral + total_encargos_patronais + total_provisoes, 2)

    # Saldo da conciliação específica da Folha (Competência vs Caixa)
    saldo_pos_pagamento_liquido = round(repasse_liquido_disponivel_folha - total_liquido_profissionais, 2)
    saldo_pos_folha_e_impostos = round(repasse_liquido_disponivel_folha - (total_liquido_profissionais + total_impostos_retidos), 2)
    saldo_pos_folha_paga_caixa = round(repasse_liquido_disponivel_folha - total_liquido_pago, 2)

    # Conciliação Bancária Geral (estilo Anexo 1 Aba 04)
    saldo_ant_cc = float(comp["saldo_anterior_cc"] or 0.0)
    saldo_ant_ap = float(comp["saldo_anterior_aplicacao"] or 0.0)
    rend_ap = float(comp["rendimentos_aplicacao"] or 0.0)
    tarifas = float(comp["tarifas_bancarias"] or 0.0)
    saldo_real_cc = float(comp["saldo_final_real_cc"] or 0.0)
    saldo_real_ap = float(comp["saldo_final_real_aplicacao"] or 0.0)

    saldo_final_calculado_banco = round(
        saldo_ant_cc + saldo_ant_ap + float(movs["total_entradas_extras"] or 0.0) + rend_ap
        - float(movs["total_saidas_extras"] or 0.0) - tarifas, 2
    )
    saldo_final_real_banco = round(saldo_real_cc + saldo_real_ap, 2)
    diferenca_bancaria = round(saldo_final_calculado_banco - saldo_final_real_banco, 2)

    return {
        "repasse_folha": repasse_folha,
        "pct_operacionalizacao": pct_op,
        "valor_operacionalizacao_folha": valor_operacionalizacao_folha,
        "repasse_liquido_disponivel_folha": repasse_liquido_disponivel_folha,
        "total_base": float(folha["total_base"] or 0.0),
        "total_plantoes": float(folha["total_plantoes"] or 0.0),
        "total_bruto_trib": float(folha["total_bruto_trib"] or 0.0),
        "total_impostos_retidos": total_impostos_retidos,
        "total_piso_enf": float(folha["total_piso_enf"] or 0.0),
        "total_acrescimos": float(folha["total_acrescimos"] or 0.0),
        "total_descontos": float(folha["total_descontos"] or 0.0),
        "total_bruto_folha_geral": total_bruto_folha_geral,
        "total_liquido_profissionais": total_liquido_profissionais,
        "total_liquido_pago": total_liquido_pago,
        "total_liquido_pendente": total_liquido_pendente,
        "total_inss_retido": float(folha["total_inss_retido"] or 0.0),
        "total_irrf_retido": float(folha["total_irrf_retido"] or 0.0),
        "total_csrf_retido": float(folha["total_csrf_retido"] or 0.0),
        "total_iss_retido": float(folha["total_iss_retido"] or 0.0),
        "total_fgts_patronal": total_fgts_patronal,
        "total_inss_patronal": total_inss_patronal,
        "total_encargos_patronais": total_encargos_patronais,
        "total_provisao_ferias": total_provisao_ferias,
        "total_provisao_13": total_provisao_13,
        "total_provisoes": total_provisoes,
        "custo_total_competencia": custo_total_competencia,
        "qtd_lancamentos": int(folha["qtd_lancamentos"] or 0),
        "saldo_pos_pagamento_liquido": saldo_pos_pagamento_liquido,
        "saldo_pos_folha_e_impostos": saldo_pos_folha_e_impostos,
        "saldo_pos_folha_paga_caixa": saldo_pos_folha_paga_caixa,
        "total_repasse_ativ": float(atividades["total_repasse_ativ"] or 0.0),
        "total_op_ativ": float(atividades["total_op_ativ"] or 0.0),
        "total_custo_ativ": float(atividades["total_custo_ativ"] or 0.0),
        "total_saldo_ativ": float(atividades["total_saldo_ativ"] or 0.0),
        "total_entradas_extras": float(movs["total_entradas_extras"] or 0.0),
        "total_saidas_extras": float(movs["total_saidas_extras"] or 0.0),
        "saldo_ant_cc": saldo_ant_cc,
        "saldo_ant_ap": saldo_ant_ap,
        "rend_ap": rend_ap,
        "tarifas": tarifas,
        "saldo_final_calculado_banco": saldo_final_calculado_banco,
        "saldo_final_real_banco": saldo_final_real_banco,
        "diferenca_bancaria": diferenca_bancaria,
    }


def gerar_excel_prestacao_contas(competencia_id, export_dir):
    os.makedirs(export_dir, exist_ok=True)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM competencias WHERE id = %s", (competencia_id,))
            comp = cur.fetchone()
            cur.execute("SELECT * FROM contratos WHERE id = %s", (comp["contrato_id"],))
            mun = cur.fetchone()
            cur.execute("SELECT * FROM unidades_saude WHERE contrato_id = %s", (mun["id"],))
            unidades = cur.fetchall()
            cur.execute("""
                SELECT p.*, u.nome_unidade
                FROM profissionais p
                LEFT JOIN unidades_saude u ON p.unidade_id = u.id
                WHERE p.contrato_id = %s
                ORDER BY p.nome_completo
            """, (mun["id"],))
            profs = cur.fetchall()
            cur.execute("""
                SELECT f.*, p.nome_completo, p.cpf_cnpj, p.conselho_uf, u.nome_unidade
                FROM folha_pagamentos f
                JOIN profissionais p ON f.profissional_id = p.id
                LEFT JOIN unidades_saude u ON f.unidade_id = u.id
                WHERE f.competencia_id = %s
                ORDER BY f.bloco_relatorio, u.nome_unidade, p.nome_completo
            """, (competencia_id,))
            folhas = cur.fetchall()
            cur.execute("""
                SELECT * FROM movimentacoes_financeiras
                WHERE competencia_id = %s
                ORDER BY data_mov, id
            """, (competencia_id,))
            movs = cur.fetchall()
            cur.execute("""
                SELECT a.*, u.nome_unidade
                FROM atividades_saude a
                LEFT JOIN unidades_saude u ON a.unidade_id = u.id
                WHERE a.competencia_id = %s
                ORDER BY a.data_realizacao
            """, (competencia_id,))
            ativs = cur.fetchall()
            cur.execute("SELECT * FROM metas_contratuais WHERE contrato_id = %s", (mun["id"],))
            metas = cur.fetchall()
            cur.execute("""
                SELECT pr.*, u.nome_unidade, p.nome_completo, p.conselho_uf
                FROM producao_assistencial pr
                LEFT JOIN unidades_saude u ON pr.unidade_id = u.id
                LEFT JOIN profissionais p ON pr.profissional_id = p.id
                WHERE pr.competencia_id = %s
            """, (competencia_id,))
            prods = cur.fetchall()
            cur.execute("""
                SELECT * FROM visitas_pendencias
                WHERE competencia_id = %s
                ORDER BY registro_tipo, data_registro
            """, (competencia_id,))
            visitas = cur.fetchall()
    conc = calcular_conciliacao(competencia_id)

    wb = openpyxl.Workbook()
    # Estilos institucionais INOVAS PE (Azul Marinho #0B2E59 e Azul Claro #0077C8)
    navy_fill = PatternFill(start_color="0B2E59", end_color="0B2E59", fill_type="solid")
    blue_fill = PatternFill(start_color="1B4F8A", end_color="1B4F8A", fill_type="solid")
    zebra_fill = PatternFill(start_color="F4F7FB", end_color="F4F7FB", fill_type="solid")
    total_fill = PatternFill(start_color="E1ECF7", end_color="E1ECF7", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Calibri", size=14, bold=True, color="0B2E59")
    sub_font = Font(name="Calibri", size=10, italic=True, color="4A5568")
    bold_font = Font(name="Calibri", size=10, bold=True, color="1A202C")
    regular_font = Font(name="Calibri", size=10, color="1A202C")
    thin_side = Side(style="thin", color="CBD5E0")
    border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    def style_header_row(ws, row_idx, max_col):
        for c in range(1, max_col + 1):
            cell = ws.cell(row_idx, c)
            cell.fill = navy_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border
        ws.row_dimensions[row_idx].height = 26

    def auto_width(ws):
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                if cell.row <= 2:
                    continue
                val = str(cell.value or "")
                if len(val) > max_len:
                    max_len = len(val)
            ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 45)

    # ABA 00: CONTRATO E METAS
    ws0 = wb.active
    ws0.title = "00_CONTRATO_E_METAS"
    ws0["A1"] = f"00. PARÂMETROS CONTRATUAIS E METAS — {mun['municipio']}/{mun['uf']} (INOVAS PE)"
    ws0["A1"].font = title_font
    ws0["A2"] = f"Contrato: {mun['titulo_contrato']} | Competência: {comp['competencia_str']}"
    ws0["A2"].font = sub_font

    dados_fixos = [
        ("Entidade Executora", mun["executora"], "CNPJ Executora", mun["cnpj_executora"]),
        ("Contratante", mun["contratante_nome"], "CNPJ Contratante", mun["cnpj_contratante"]),
        ("Instrumento Contratual", mun["instrumento_contrato"], "Processo Licitatório", mun["processo_licitatorio"]),
        ("Credenciamento", mun["credenciamento"], "Vigência", f"{mun['vigencia_inicio']} a {mun['vigencia_fim']}"),
        ("Valor Global do Contrato", mun["valor_global"], "% Operacionalização Padrão", f"{mun['percentual_operacionalizacao_padrao']}%"),
        ("Conta Corrente Vinculada", mun["conta_corrente"], "Conta Aplicação", mun["conta_aplicacao"]),
        ("Responsável Técnico", mun["responsavel_tecnico"], "Registro Profissional", mun["registro_profissional"]),
    ]
    r = 4
    for k1, v1, k2, v2 in dados_fixos:
        ws0.cell(r, 1, k1).font = bold_font
        ws0.cell(r, 2, v1).font = regular_font
        ws0.cell(r, 4, k2).font = bold_font
        ws0.cell(r, 5, v2).font = regular_font
        for c in [1, 2, 4, 5]:
            ws0.cell(r, c).border = border
        if isinstance(v1, float):
            ws0.cell(r, 2).number_format = 'R$ #,##0.00'
        r += 1

    r += 1
    headers_m = ["ID_Meta", "Frente_Assistencial", "Categoria_Profissional", "Tipo_Metrica", "Meta_Mensal", "Regra_Comparacao", "Base_Legal"]
    for idx, h in enumerate(headers_m, 1):
        ws0.cell(r, idx, h)
    style_header_row(ws0, r, len(headers_m))
    r += 1
    for m in metas:
        vals = [m["id_meta"], m["frente_assistencial"], m["categoria_profissional"], m["tipo_metrica"], m["meta_mensal"], m["regra_comparacao"], m["base_legal"]]
        for idx, val in enumerate(vals, 1):
            c = ws0.cell(r, idx, val)
            c.font = regular_font
            c.border = border
        r += 1
    auto_width(ws0)

    # ABA 01: CADASTRO UNIDADES
    ws1 = wb.create_sheet("01_CADASTRO_UNIDADES")
    ws1["A1"] = f"01. REDE ASSISTENCIAL E UNIDADES DE SAÚDE — {mun['municipio']}/{mun['uf']}"
    ws1["A1"].font = title_font
    headers_u = ["Cod_Unidade", "Nome_Unidade", "Nivel_Atencao", "CNES", "Endereco_Bairro", "Responsavel_Local", "Status"]
    for idx, h in enumerate(headers_u, 1):
        ws1.cell(3, idx, h)
    style_header_row(ws1, 3, len(headers_u))
    for i, u in enumerate(unidades, 4):
        vals = [u["cod_unidade"], u["nome_unidade"], u["nivel_atencao"], u["cnes"], u["endereco_bairro"], u["responsavel_local"], u["status"]]
        for idx, val in enumerate(vals, 1):
            c = ws1.cell(i, idx, val)
            c.border = border
            c.font = regular_font
    auto_width(ws1)

    # ABA 02: FOLHA DE PAGAMENTO DETALHADA (COM BLOCOS E TIPOS DE ENTRADA)
    ws2 = wb.create_sheet("02_FOLHA_PAGAMENTO")
    ws2["A1"] = f"02. FOLHA DE PAGAMENTO ANALÍTICA — {mun['municipio']}/{mun['uf']} | COMPETÊNCIA: {comp['competencia_str']}"
    ws2["A1"].font = title_font
    headers_f = [
        "Bloco / Setor", "Tipo Entrada", "Unidade de Saúde", "Profissional", "CPF/CNPJ",
        "Função", "Vínculo", "Salário Base (R$)", "Qtd Plantões", "Valor Unit. Plantão",
        "Total Plantões (R$)", "Bruto Tributável (R$)", "% Imposto", "Valor Imposto (R$)",
        "Comp. Piso Enfermagem (Isento)", "Outros Acrésc.", "Outros Desc.", "Valor Líquido (R$)", "Status"
    ]
    for idx, h in enumerate(headers_f, 1):
        ws2.cell(3, idx, h)
    style_header_row(ws2, 3, len(headers_f))
    curr_r = 4
    for f in folhas:
        vals = [
            f["bloco_relatorio"], f["tipo_entrada"], f["nome_unidade"] or "-", f["nome_completo"],
            f["cpf_cnpj"], f["funcao_snapshot"], f["tipo_vinculo"], f["valor_bruto_base"],
            f["qtd_plantoes_extras"], f["valor_unitario_plantao"], f["valor_total_plantoes"],
            f["valor_bruto_tributavel"], f["percentual_imposto"] / 100.0, f["valor_imposto"],
            f["complemento_piso_enfermagem"], f["outros_acrescimos"], f["outros_descontos"],
            f["valor_liquido"], f["status_pagamento"]
        ]
        for idx, val in enumerate(vals, 1):
            c = ws2.cell(curr_r, idx, val)
            c.border = border
            c.font = regular_font
            if idx in [8, 10, 11, 12, 14, 15, 16, 17, 18]:
                c.number_format = 'R$ #,##0.00'
            elif idx == 13:
                c.number_format = '0.0%'
        curr_r += 1

    if curr_r > 4:
        ws2.cell(curr_r, 1, "TOTAL GERAL DA FOLHA").font = bold_font
        for col_sum in [8, 11, 12, 14, 15, 16, 17, 18]:
            col_l = get_column_letter(col_sum)
            cell = ws2.cell(curr_r, col_sum, f"=SUM({col_l}4:{col_l}{curr_r-1})")
            cell.font = bold_font
            cell.fill = total_fill
            cell.border = border
            cell.number_format = 'R$ #,##0.00'
    auto_width(ws2)

    # ABA 03: ADMISSÕES E DEMISSÕES
    ws3 = wb.create_sheet("03_ADMISSOES_DEMISSOES")
    ws3["A1"] = f"03. CONTROLE DE ADMISSÕES, DEMISSÕES E CUSTOS RESCISÓRIOS — {mun['municipio']}/{mun['uf']}"
    ws3["A1"].font = title_font
    headers_ad = [
        "Profissional", "CPF/CNPJ", "Função", "Unidade", "Vínculo", "Status",
        "Data Admissão", "Custo Admissão (R$)", "Obs. Admissão",
        "Data Demissão", "Custo Demissão (R$)", "Motivo Demissão"
    ]
    for idx, h in enumerate(headers_ad, 1):
        ws3.cell(3, idx, h)
    style_header_row(ws3, 3, len(headers_ad))
    r_ad = 4
    for p in profs:
        vals = [
            p["nome_completo"], p["cpf_cnpj"], p["funcao"], p["nome_unidade"] or "-",
            p["tipo_vinculo"], p["status_vinculo"], p["data_admissao"] or "-",
            p["custo_admissao"] or 0.0, p["obs_admissao"] or "-",
            p["data_demissao"] or "-", p["custo_demissao"] or 0.0, p["motivo_demissao"] or "-"
        ]
        for idx, val in enumerate(vals, 1):
            c = ws3.cell(r_ad, idx, val)
            c.border = border
            c.font = regular_font
            if idx in [8, 11]:
                c.number_format = 'R$ #,##0.00'
        r_ad += 1
    if r_ad > 4:
        ws3.cell(r_ad, 1, "TOTAIS ADMISSÃO / DEMISSÃO").font = bold_font
        for col_s in [8, 11]:
            cl = get_column_letter(col_s)
            c = ws3.cell(r_ad, col_s, f"=SUM({cl}4:{cl}{r_ad-1})")
            c.font = bold_font
            c.fill = total_fill
            c.border = border
            c.number_format = 'R$ #,##0.00'
    auto_width(ws3)

    # ABA 04: CONCILIAÇÃO E MOVIMENTAÇÃO FINANCEIRA
    ws4 = wb.create_sheet("04_MOVIMENTACAO_FINANCEIRA")
    ws4["A1"] = f"04. CONCILIAÇÃO DE REPASSES, TAXA DE OPERACIONALIZAÇÃO E MOVIMENTAÇÃO — {comp['competencia_str']}"
    ws4["A1"].font = title_font
    headers_c = ["Item da Conciliação", "Descrição", "Valor (R$)"]
    for idx, h in enumerate(headers_c, 1):
        ws4.cell(3, idx, h)
    style_header_row(ws4, 3, 3)
    linhas_conc = [
        ("1. Repasse Bruto Recebido para Folha", "Valor repassado pela Secretaria Municipal de Saúde", conc["repasse_folha"]),
        (f"2. (-) Taxa de Operacionalização INOVAS PE ({conc['pct_operacionalizacao']}%)", "Percentual administrativo sobre o repasse da folha", conc["valor_operacionalizacao_folha"]),
        ("3. (=) Valor Líquido Disponível para Pagamento da Folha", "Repasse deduzido da operacionalização", conc["repasse_liquido_disponivel_folha"]),
        ("4. (-) Total Líquido Pago aos Profissionais", "Somatório líquido transferido (PF + PJ + Plantões + Piso Enfermagem)", conc["total_liquido_profissionais"]),
        ("5. (-) Total de Impostos Retidos (11% PF / 15% PJ)", "Obrigações tributárias retidas na fonte", conc["total_impostos_retidos"]),
        ("6. (=) Saldo Residual da Folha (Após Líquido + Impostos)", "Diferença entre disponível e total comprometido na folha", conc["saldo_pos_folha_e_impostos"]),
        ("7. Saldo Bancário Calculado (C/C + Aplicação)", "Conciliação com extratos bancários da competência", conc["saldo_final_calculado_banco"]),
        ("8. Saldo Bancário Real Informado (Extratos)", "Soma dos extratos finais C/C + Aplicação", conc["saldo_final_real_banco"]),
        ("9. Diferença Conciliação Bancária", "Deve ser R$ 0,00 para conciliação exata", conc["diferenca_bancaria"]),
    ]
    for i, (it, desc, val) in enumerate(linhas_conc, 4):
        ws4.cell(i, 1, it).font = bold_font if "=" in it else regular_font
        ws4.cell(i, 2, desc).font = regular_font
        c = ws4.cell(i, 3, val)
        c.font = bold_font if "=" in it else regular_font
        c.number_format = 'R$ #,##0.00'
        for col_i in range(1, 4):
            ws4.cell(i, col_i).border = border

    r_mov = 15
    ws4.cell(r_mov, 1, "LANÇAMENTOS ANALÍTICOS DE ENTRADAS, SAÍDAS, CUSTOS E IMPOSTOS").font = title_font
    r_mov += 1
    headers_mv = ["Data", "Tipo", "Bloco/Categoria", "Rubrica", "Favorecido/Fornecedor", "CPF/CNPJ", "Documento/NF", "Valor Bruto", "Imposto Retido", "Valor Líquido"]
    for idx, h in enumerate(headers_mv, 1):
        ws4.cell(r_mov, idx, h)
    style_header_row(ws4, r_mov, len(headers_mv))
    r_mov += 1
    for m in movs:
        vals = [m["data_mov"], m["tipo_mov"], m["categoria_bloco"], m["rubrica"], m["favorecido_fornecedor"], m["cpf_cnpj"], m["num_documento_nf"], m["valor_bruto"], m["valor_imposto_retido"], m["valor_liquido"]]
        for idx, val in enumerate(vals, 1):
            c = ws4.cell(r_mov, idx, val)
            c.border = border
            c.font = regular_font
            if idx in [8, 9, 10]:
                c.number_format = 'R$ #,##0.00'
        r_mov += 1
    auto_width(ws4)

    # ABA 05: ATIVIDADES, CAMPANHAS E EVENTOS
    ws5 = wb.create_sheet("05_ATIVIDADES_CAMPANHAS")
    ws5["A1"] = f"05. CAMPANHAS, EVENTOS E AÇÕES DE SAÚDE — {mun['municipio']}/{mun['uf']} ({comp['competencia_str']})"
    ws5["A1"].font = title_font
    headers_at = ["Tipo", "Título da Ação", "Unidade", "Data", "Público Atendido", "Repasse (R$)", "% Operac.", "Taxa Operac. (R$)", "Custo Execução (R$)", "Saldo (R$)"]
    for idx, h in enumerate(headers_at, 1):
        ws5.cell(3, idx, h)
    style_header_row(ws5, 3, len(headers_at))
    r_at = 4
    for a in ativs:
        vals = [a["tipo_atividade"], a["titulo"], a["nome_unidade"] or "Rede Municipal", a["data_realizacao"], a["publico_atendido"], a["valor_repasse"], a["percentual_operacionalizacao"]/100.0, a["valor_operacionalizacao"], a["custo_execucao"], a["saldo_atividade"]]
        for idx, val in enumerate(vals, 1):
            c = ws5.cell(r_at, idx, val)
            c.border = border
            c.font = regular_font
            if idx in [6, 8, 9, 10]:
                c.number_format = 'R$ #,##0.00'
            elif idx == 7:
                c.number_format = '0.0%'
        r_at += 1
    auto_width(ws5)

    # ABA 06: PRODUÇÃO ASSISTENCIAL E VISITAS (ANEXO 1)
    ws6 = wb.create_sheet("06_PRODUCAO_E_VISITAS")
    ws6["A1"] = f"06. PRODUÇÃO ASSISTENCIAL (BDPs / ATOS CONSOLIDADOS) E VISITAS — {comp['competencia_str']}"
    ws6["A1"].font = title_font
    headers_pr = ["Unidade", "Profissional", "Frente/Meta", "Cód. SIGTAP", "Procedimento", "Participações BDP", "Fator", "Atos Consolidados", "Doc. Origem"]
    for idx, h in enumerate(headers_pr, 1):
        ws6.cell(3, idx, h)
    style_header_row(ws6, 3, len(headers_pr))
    r_pr = 4
    for pr in prods:
        vals = [pr["nome_unidade"] or "-", pr["nome_completo"] or "-", pr["frente_meta"], pr["codigo_sigtap"], pr["descricao_procedimento"], pr["qtd_participacoes"], pr["fator_ato_unico"], pr["qtd_atos_consolidados"], pr["doc_origem"]]
        for idx, val in enumerate(vals, 1):
            c = ws6.cell(r_pr, idx, val)
            c.border = border
            c.font = regular_font
        r_pr += 1
    auto_width(ws6)

    filename = f"CONTROLE_E_FOLHA_INOVAS_{mun['municipio'].upper().replace(' ', '_')}_{comp['competencia_str']}.xlsx"
    filepath = os.path.join(export_dir, filename)
    wb.save(filepath)
    return filepath, filename


def gerar_docx_prestacao_contas(competencia_id, export_dir):
    os.makedirs(export_dir, exist_ok=True)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM competencias WHERE id = %s", (competencia_id,))
            comp = cur.fetchone()
            cur.execute("SELECT * FROM contratos WHERE id = %s", (comp["contrato_id"],))
            mun = cur.fetchone()
            cur.execute("SELECT * FROM unidades_saude WHERE contrato_id = %s", (mun["id"],))
            unidades = cur.fetchall()
            cur.execute("""
                SELECT f.*, p.nome_completo, p.cpf_cnpj, p.conselho_uf, u.nome_unidade
                FROM folha_pagamentos f
                JOIN profissionais p ON f.profissional_id = p.id
                LEFT JOIN unidades_saude u ON f.unidade_id = u.id
                WHERE f.competencia_id = %s
                ORDER BY f.bloco_relatorio, u.nome_unidade, p.nome_completo
            """, (competencia_id,))
            folhas = cur.fetchall()
            cur.execute("SELECT * FROM atividades_saude WHERE competencia_id = %s", (competencia_id,))
            ativs = cur.fetchall()
            cur.execute("""
                SELECT pr.*, u.nome_unidade, p.nome_completo, p.conselho_uf
                FROM producao_assistencial pr
                LEFT JOIN unidades_saude u ON pr.unidade_id = u.id
                LEFT JOIN profissionais p ON pr.profissional_id = p.id
                WHERE pr.competencia_id = %s
            """, (competencia_id,))
            prods = cur.fetchall()
            cur.execute("SELECT * FROM visitas_pendencias WHERE competencia_id = %s", (competencia_id,))
            visitas = cur.fetchall()
    conc = calcular_conciliacao(competencia_id)

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.7)
    section.right_margin = Inches(0.7)

    # Cabeçalho com Logomarca INOVAS PE
    if os.path.exists(LOGO_PATH):
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_logo = p_logo.add_run()
        run_logo.add_picture(LOGO_PATH, width=Inches(2.6))

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_t = p_title.add_run("RELATÓRIO TÉCNICO ASSISTENCIAL, FOLHA DE PAGAMENTO E PRESTAÇÃO DE CONTAS MENSAL")
    r_t.bold = True
    r_t.font.size = Pt(13)
    r_t.font.color.rgb = RGBColor(11, 46, 89)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_s = p_sub.add_run(f"Município de {mun['municipio']}/{mun['uf']}  |  {mun['titulo_contrato']}  |  Competência: {comp['competencia_str']}")
    r_s.bold = True
    r_s.font.size = Pt(10.5)

    # Quadro de Identificação Contratual (Anexo 2)
    tbl_id = doc.add_table(rows=5, cols=4)
    tbl_id.style = "Table Grid"
    id_rows = [
        ("Entidade Executora:", mun["executora"], "CNPJ Executora:", mun["cnpj_executora"]),
        ("Contratante:", mun["contratante_nome"], "CNPJ Contratante:", mun["cnpj_contratante"] or "-"),
        ("Instrumento Contratual:", mun["instrumento_contrato"] or "-", "Processo / Credenc.:", f"{mun['processo_licitatorio'] or '-'} / {mun['credenciamento'] or '-'}"),
        ("Vigência / Valor Global:", f"{mun['vigencia_inicio'] or '-'} a {mun['vigencia_fim'] or '-'} ({fmt_brl(mun['valor_global'])})", "Competência / Emissão:", f"{comp['competencia_str']} — {datetime.now().strftime('%d/%m/%Y')}"),
        ("Acompanhamento Técnico:", f"{mun['responsavel_tecnico'] or '-'} ({mun['registro_profissional'] or '-'})", "Contas Vinculadas:", f"C/C: {mun['conta_corrente'] or '-'} | Aplic.: {mun['conta_aplicacao'] or '-'}"),
    ]
    for r_idx, row_vals in enumerate(id_rows):
        for c_idx, val in enumerate(row_vals):
            cell = tbl_id.cell(r_idx, c_idx)
            cell.text = str(val)
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(8.5)
                    if c_idx in [0, 2]:
                        run.bold = True

    doc.add_paragraph()
    h1 = doc.add_heading("1. APRESENTAÇÃO E SÍNTESE EXECUTIVA DA COMPETÊNCIA", level=1)
    h1.runs[0].font.color.rgb = RGBColor(11, 46, 89)
    p_intro = doc.add_paragraph(
        f"O presente documento consubstancia o Relatório Técnico Assistencial, Demonstrativo da Folha de Pagamento e Prestação de Contas Mensal referente à execução dos serviços de saúde na rede pública do Município de {mun['municipio']}/{mun['uf']} ({mun['titulo_contrato']}), sob responsabilidade do {mun['executora']} (CNPJ {mun['cnpj_executora']}), na competência {comp['competencia_str']}."
    )
    p_intro.runs[0].font.size = Pt(9.5)

    # Tabela Resumo Financeiro e Conciliação
    h2 = doc.add_heading("2. CONCILIAÇÃO FINANCEIRA E EXECUÇÃO DA FOLHA DE PAGAMENTO", level=1)
    h2.runs[0].font.color.rgb = RGBColor(11, 46, 89)

    tbl_fin = doc.add_table(rows=1, cols=3)
    tbl_fin.style = "Table Grid"
    hdr_f = tbl_fin.rows[0].cells
    hdr_f[0].text = "Item do Demonstrativo Financeiro"
    hdr_f[1].text = "Detalhamento / Origem"
    hdr_f[2].text = "Valor (R$)"
    for c in hdr_f:
        c.paragraphs[0].runs[0].bold = True
        c.paragraphs[0].runs[0].font.size = Pt(9)

    linhas_fin = [
        ("1. (+) Repasse Recebido para Folha", mun["contratante_nome"], fmt_brl(conc["repasse_folha"])),
        (f"2. (-) Taxa de Operacionalização ({conc['pct_operacionalizacao']}%)", "Custeio administrativo operacional INOVAS PE", fmt_brl(conc["valor_operacionalizacao_folha"])),
        ("3. (=) Recurso Líquido Destinado à Folha", "Repasse deduzido do percentual de operacionalização", fmt_brl(conc["repasse_liquido_disponivel_folha"])),
        ("4. (-) Pagamento Líquido aos Profissionais", f"{conc['qtd_lancamentos']} profissionais (PF + PJ + Plantões + Piso Enf.)", fmt_brl(conc["total_liquido_profissionais"])),
        ("5. (-) Impostos Retidos na Fonte (11% PF / 15% PJ)", "Encargos tributários retidos sobre bruto tributável", fmt_brl(conc["total_impostos_retidos"])),
        ("6. (+) Complemento Piso da Enfermagem (Isento)", "Repasse integral isento de descontos", fmt_brl(conc["total_piso_enf"])),
        ("7. (=) Saldo Residual da Folha na Competência", "Após pagamento líquido e retenções tributárias", fmt_brl(conc["saldo_pos_folha_e_impostos"])),
        ("8. (=) Saldo Bancário Final Conciliado (C/C + Aplic.)", f"Diferença bancária apurada: {fmt_brl(conc['diferenca_bancaria'])}", fmt_brl(conc["saldo_final_calculado_banco"])),
    ]
    for it, det, v_str in linhas_fin:
        row_c = tbl_fin.add_row().cells
        row_c[0].text = it
        row_c[1].text = det
        row_c[2].text = v_str
        for idx_c, cell in enumerate(row_c):
            cell.paragraphs[0].runs[0].font.size = Pt(8.5)
            if "=" in it:
                cell.paragraphs[0].runs[0].bold = True

    doc.add_paragraph()
    h3 = doc.add_heading("3. RELAÇÃO ANALÍTICA DE PAGAMENTOS AOS PROFISSIONAIS (POR BLOCO)", level=1)
    h3.runs[0].font.color.rgb = RGBColor(11, 46, 89)

    tbl_prof = doc.add_table(rows=1, cols=8)
    tbl_prof.style = "Table Grid"
    headers_p = ["Bloco / Unidade", "Profissional", "Função", "Vínculo", "Bruto + Plantões", "Imposto", "Piso Enf.", "Líquido Pago"]
    for i, h in enumerate(headers_p):
        tbl_prof.rows[0].cells[i].text = h
        tbl_prof.rows[0].cells[i].paragraphs[0].runs[0].bold = True
        tbl_prof.rows[0].cells[i].paragraphs[0].runs[0].font.size = Pt(8)

    for f in folhas:
        rc = tbl_prof.add_row().cells
        rc[0].text = f"{f['bloco_relatorio']}\n({f['nome_unidade'] or '-'})"
        rc[1].text = f"{f['nome_completo']}\n{f['cpf_cnpj'] or ''}"
        rc[2].text = f["funcao_snapshot"] or "-"
        rc[3].text = f"{f['tipo_vinculo']} ({f['percentual_imposto']}%)"
        rc[4].text = fmt_brl(f["valor_bruto_tributavel"])
        rc[5].text = fmt_brl(f["valor_imposto"])
        rc[6].text = fmt_brl(f["complemento_piso_enfermagem"])
        rc[7].text = fmt_brl(f["valor_liquido"])
        for cell in rc:
            for p in cell.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(7.5)

    if ativs:
        doc.add_paragraph()
        h4 = doc.add_heading("4. CAMPANHAS, EVENTOS E AÇÕES DE SAÚDE REALIZADAS", level=1)
        h4.runs[0].font.color.rgb = RGBColor(11, 46, 89)
        tbl_at = doc.add_table(rows=1, cols=6)
        tbl_at.style = "Table Grid"
        for i, h in enumerate(["Tipo", "Título / Ação", "Data", "Repasse", "Operac.", "Custo Execução"]):
            tbl_at.rows[0].cells[i].text = h
            tbl_at.rows[0].cells[i].paragraphs[0].runs[0].bold = True
            tbl_at.rows[0].cells[i].paragraphs[0].runs[0].font.size = Pt(8)
        for a in ativs:
            rc = tbl_at.add_row().cells
            rc[0].text = a["tipo_atividade"]
            rc[1].text = a["titulo"]
            rc[2].text = a["data_realizacao"] or "-"
            rc[3].text = fmt_brl(a["valor_repasse"])
            rc[4].text = f"{fmt_brl(a['valor_operacionalizacao'])} ({a['percentual_operacionalizacao']}%)"
            rc[5].text = fmt_brl(a["custo_execucao"])
            for cell in rc:
                cell.paragraphs[0].runs[0].font.size = Pt(8)

    if prods:
        doc.add_paragraph()
        h5 = doc.add_heading("5. PRODUÇÃO ASSISTENCIAL CONSOLIDADA (BDPs E ATOS ÚNICOS)", level=1)
        h5.runs[0].font.color.rgb = RGBColor(11, 46, 89)
        tbl_pr = doc.add_table(rows=1, cols=6)
        tbl_pr.style = "Table Grid"
        for i, h in enumerate(["Frente", "Unidade", "Profissional", "Procedimento", "Partic. BDP", "Atos Consol."]):
            tbl_pr.rows[0].cells[i].text = h
            tbl_pr.rows[0].cells[i].paragraphs[0].runs[0].bold = True
            tbl_pr.rows[0].cells[i].paragraphs[0].runs[0].font.size = Pt(8)
        for pr in prods:
            rc = tbl_pr.add_row().cells
            rc[0].text = pr["frente_meta"]
            rc[1].text = pr["nome_unidade"] or "-"
            rc[2].text = pr["nome_completo"] or "-"
            rc[3].text = pr["descricao_procedimento"] or "-"
            rc[4].text = str(pr["qtd_participacoes"])
            rc[5].text = str(pr["qtd_atos_consolidados"])
            for cell in rc:
                cell.paragraphs[0].runs[0].font.size = Pt(8)

    doc.add_paragraph()
    h6 = doc.add_heading("6. PARECER E ATESTO TÉCNICO FINAL", level=1)
    h6.runs[0].font.color.rgb = RGBColor(11, 46, 89)
    p_atesto = doc.add_paragraph(
        f"Diante da análise dos registros de produção assistencial, da folha de pagamento discriminada por blocos e da conciliação financeira apresentada para a competência {comp['competencia_str']}, atesta-se a regularidade da execução dos serviços prestados pelo {mun['executora']} no Município de {mun['municipio']}/{mun['uf']}."
    )
    p_atesto.runs[0].font.size = Pt(9.5)

    p_ass = doc.add_paragraph(f"\n{mun['municipio']}/{mun['uf']}, {datetime.now().strftime('%d/%m/%Y')}.\n\n_____________________________________________________\n{mun['responsavel_tecnico'] or 'Responsável Técnico'}\n{mun['executora']} — CNPJ: {mun['cnpj_executora']}")
    p_ass.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ass.runs[0].font.size = Pt(9)

    filename = f"RELATORIO_PRESTACAO_CONTAS_INOVAS_{mun['municipio'].upper().replace(' ', '_')}_{comp['competencia_str']}.docx"
    filepath = os.path.join(export_dir, filename)
    doc.save(filepath)
    return filepath, filename

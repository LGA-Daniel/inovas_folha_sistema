import os
import webbrowser
from threading import Timer
from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from database import init_db, get_conn
from reports import calcular_conciliacao, gerar_excel_prestacao_contas, gerar_docx_prestacao_contas, fmt_brl

app = Flask(__name__)
app.secret_key = "inovas-pe-sistema-offline-local-secret"
EXPORT_DIR = os.path.join(os.path.dirname(__file__), "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

app.jinja_env.filters["brl"] = fmt_brl

def get_contexto_selecionado():
    conn = get_conn()
    municipios = conn.execute("SELECT * FROM municipios ORDER BY nome").fetchall()
    mun_id = request.args.get("municipio_id", type=int) or request.form.get("municipio_id", type=int)
    if not mun_id and municipios:
        mun_id = municipios[0]["id"]

    mun_atual = conn.execute("SELECT * FROM municipios WHERE id = ?", (mun_id,)).fetchone() if mun_id else None
    competencias = conn.execute(
        "SELECT * FROM competencias WHERE municipio_id = ? ORDER BY ano DESC, mes DESC", (mun_id,)
    ).fetchall() if mun_id else []

    comp_id = request.args.get("competencia_id", type=int) or request.form.get("competencia_id", type=int)
    if not comp_id and competencias:
        comp_id = competencias[0]["id"]

    comp_atual = conn.execute("SELECT * FROM competencias WHERE id = ?", (comp_id,)).fetchone() if comp_id else None
    conn.close()
    return municipios, mun_atual, competencias, comp_atual


@app.route("/")
def index():
    municipios, mun_atual, competencias, comp_atual = get_contexto_selecionado()
    conn = get_conn()

    unidades = []
    profissionais = []
    folhas = []
    blocos_resumo = []
    tipos_resumo = []
    movimentacoes = []
    atividades = []
    producoes = []
    visitas = []
    metas = []
    conciliacao = {}
    admissoes_demissoes = []

    if mun_atual:
        unidades = conn.execute("SELECT * FROM unidades_saude WHERE municipio_id = ? ORDER BY nome_unidade", (mun_atual["id"],)).fetchall()
        profissionais = conn.execute("""
            SELECT p.*, u.nome_unidade
            FROM profissionais p
            LEFT JOIN unidades_saude u ON p.unidade_id = u.id
            WHERE p.municipio_id = ?
            ORDER BY p.status_vinculo, p.nome_completo
        """, (mun_atual["id"],)).fetchall()
        admissoes_demissoes = profissionais
        metas = conn.execute("SELECT * FROM metas_contratuais WHERE municipio_id = ?", (mun_atual["id"],)).fetchall()

    if comp_atual:
        conciliacao = calcular_conciliacao(comp_atual["id"])
        folhas = conn.execute("""
            SELECT f.*, p.nome_completo, p.cpf_cnpj, p.conselho_uf, u.nome_unidade
            FROM folha_pagamentos f
            JOIN profissionais p ON f.profissional_id = p.id
            LEFT JOIN unidades_saude u ON f.unidade_id = u.id
            WHERE f.competencia_id = ?
            ORDER BY f.bloco_relatorio, u.nome_unidade, p.nome_completo
        """, (comp_atual["id"],)).fetchall()

        blocos_resumo = conn.execute("""
            SELECT bloco_relatorio,
                   COUNT(*) AS qtd,
                   SUM(valor_bruto_tributavel) AS bruto_trib,
                   SUM(valor_imposto) AS impostos,
                   SUM(complemento_piso_enfermagem) AS piso_enf,
                   SUM(valor_liquido) AS liquido
            FROM folha_pagamentos
            WHERE competencia_id = ?
            GROUP BY bloco_relatorio
            ORDER BY bloco_relatorio
        """, (comp_atual["id"],)).fetchall()

        tipos_resumo = conn.execute("""
            SELECT tipo_entrada, tipo_vinculo,
                   COUNT(*) AS qtd,
                   SUM(valor_bruto_tributavel) AS bruto_trib,
                   SUM(valor_imposto) AS impostos,
                   SUM(complemento_piso_enfermagem) AS piso_enf,
                   SUM(valor_liquido) AS liquido
            FROM folha_pagamentos
            WHERE competencia_id = ?
            GROUP BY tipo_entrada, tipo_vinculo
            ORDER BY tipo_entrada
        """, (comp_atual["id"],)).fetchall()

        movimentacoes = conn.execute("""
            SELECT * FROM movimentacoes_financeiras
            WHERE competencia_id = ?
            ORDER BY data_mov DESC, id DESC
        """, (comp_atual["id"],)).fetchall()

        atividades = conn.execute("""
            SELECT a.*, u.nome_unidade
            FROM atividades_saude a
            LEFT JOIN unidades_saude u ON a.unidade_id = u.id
            WHERE a.competencia_id = ?
            ORDER BY a.data_realizacao DESC
        """, (comp_atual["id"],)).fetchall()

        producoes = conn.execute("""
            SELECT pr.*, u.nome_unidade, p.nome_completo
            FROM producao_assistencial pr
            LEFT JOIN unidades_saude u ON pr.unidade_id = u.id
            LEFT JOIN profissionais p ON pr.profissional_id = p.id
            WHERE pr.competencia_id = ?
            ORDER BY pr.id DESC
        """, (comp_atual["id"],)).fetchall()

        visitas = conn.execute("""
            SELECT * FROM visitas_pendencias
            WHERE competencia_id = ?
            ORDER BY registro_tipo, data_registro DESC
        """, (comp_atual["id"],)).fetchall()

    conn.close()
    aba = request.args.get("aba", "dashboard")
    return render_template(
        "index.html",
        aba=aba,
        municipios=municipios,
        mun_atual=mun_atual,
        competencias=competencias,
        comp_atual=comp_atual,
        unidades=unidades,
        profissionais=profissionais,
        admissoes_demissoes=admissoes_demissoes,
        folhas=folhas,
        blocos_resumo=blocos_resumo,
        tipos_resumo=tipos_resumo,
        movimentacoes=movimentacoes,
        atividades=atividades,
        producoes=producoes,
        visitas=visitas,
        metas=metas,
        conciliacao=conciliacao,
    )


# 1 & 20 - Salvar / Atualizar Município e Dados Fixos do Instrumento
@app.route("/municipios/salvar", methods=["POST"])
def salvar_municipio():
    conn = get_conn()
    mun_id = request.form.get("id", type=int)
    dados = (
        request.form.get("nome", "").strip(),
        request.form.get("uf", "PE").strip().upper(),
        request.form.get("cnpj_contratante", "").strip(),
        request.form.get("contratante", "").strip(),
        request.form.get("executora", "INOVAS PE - Instituto de Inovação e Assistência em Saúde de Pernambuco").strip(),
        request.form.get("cnpj_executora", "05.391.279/0001-03").strip(),
        request.form.get("instrumento_contrato", "").strip(),
        request.form.get("processo_licitatorio", "").strip(),
        request.form.get("credenciamento", "").strip(),
        request.form.get("vigencia_inicio", "").strip(),
        request.form.get("vigencia_fim", "").strip(),
        float(request.form.get("valor_global") or 0.0),
        float(request.form.get("percentual_operacionalizacao_padrao") or 0.0),
        request.form.get("conta_corrente", "").strip(),
        request.form.get("conta_aplicacao", "").strip(),
        request.form.get("responsavel_tecnico", "").strip(),
        request.form.get("registro_profissional", "").strip(),
    )
    if mun_id:
        conn.execute("""
            UPDATE municipios SET
                nome=?, uf=?, cnpj_contratante=?, contratante=?, executora=?, cnpj_executora=?,
                instrumento_contrato=?, processo_licitatorio=?, credenciamento=?,
                vigencia_inicio=?, vigencia_fim=?, valor_global=?, percentual_operacionalizacao_padrao=?,
                conta_corrente=?, conta_aplicacao=?, responsavel_tecnico=?, registro_profissional=?
            WHERE id=?
        """, (*dados, mun_id))
        flash("Dados contratuais do município atualizados com sucesso!", "success")
    else:
        cur = conn.execute("""
            INSERT INTO municipios (
                nome, uf, cnpj_contratante, contratante, executora, cnpj_executora,
                instrumento_contrato, processo_licitatorio, credenciamento,
                vigencia_inicio, vigencia_fim, valor_global, percentual_operacionalizacao_padrao,
                conta_corrente, conta_aplicacao, responsavel_tecnico, registro_profissional
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, dados)
        mun_id = cur.lastrowid
        flash("Novo município cadastrado com sucesso!", "success")
    conn.commit()
    conn.close()
    return redirect(url_for("index", municipio_id=mun_id, aba="cadastro_municipio"))


# 19 - Criar / Atualizar Competência (Mês/Ano por Cidade) + Repasse e Operacionalização (12, 13, 14)
@app.route("/competencias/salvar", methods=["POST"])
def salvar_competencia():
    conn = get_conn()
    mun_id = request.form.get("municipio_id", type=int)
    comp_id = request.form.get("competencia_id", type=int)
    ano = request.form.get("ano", type=int)
    mes = request.form.get("mes", type=int)
    comp_str = f"{ano:04d}-{mes:02d}"

    repasse = float(request.form.get("valor_repasse_folha") or 0.0)
    pct_op = float(request.form.get("percentual_operacionalizacao") or 0.0)
    s_ant_cc = float(request.form.get("saldo_anterior_cc") or 0.0)
    s_ant_ap = float(request.form.get("saldo_anterior_aplicacao") or 0.0)
    rend = float(request.form.get("rendimentos_aplicacao") or 0.0)
    tar = float(request.form.get("tarifas_bancarias") or 0.0)
    s_fim_cc = float(request.form.get("saldo_final_real_cc") or 0.0)
    s_fim_ap = float(request.form.get("saldo_final_real_aplicacao") or 0.0)
    obs = request.form.get("observacoes_gerais", "")

    existing = conn.execute(
        "SELECT id FROM competencias WHERE municipio_id = ? AND ano = ? AND mes = ?", (mun_id, ano, mes)
    ).fetchone()

    if existing:
        comp_id = existing["id"]
        conn.execute("""
            UPDATE competencias SET
                valor_repasse_folha=?, percentual_operacionalizacao=?,
                saldo_anterior_cc=?, saldo_anterior_aplicacao=?, rendimentos_aplicacao=?,
                tarifas_bancarias=?, saldo_final_real_cc=?, saldo_final_real_aplicacao=?,
                observacoes_gerais=?
            WHERE id=?
        """, (repasse, pct_op, s_ant_cc, s_ant_ap, rend, tar, s_fim_cc, s_fim_ap, obs, comp_id))
        flash(f"Parâmetros da competência {comp_str} atualizados!", "success")
    else:
        cur = conn.execute("""
            INSERT INTO competencias (
                municipio_id, ano, mes, competencia_str, valor_repasse_folha, percentual_operacionalizacao,
                saldo_anterior_cc, saldo_anterior_aplicacao, rendimentos_aplicacao, tarifas_bancarias,
                saldo_final_real_cc, saldo_final_real_aplicacao, observacoes_gerais
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (mun_id, ano, mes, comp_str, repasse, pct_op, s_ant_cc, s_ant_ap, rend, tar, s_fim_cc, s_fim_ap, obs))
        comp_id = cur.lastrowid
        flash(f"Competência {comp_str} aberta para o município!", "success")

    conn.commit()
    conn.close()
    return redirect(url_for("index", municipio_id=mun_id, competencia_id=comp_id, aba=request.form.get("aba_retorno", "conciliacao")))


# 2 - Unidades de Saúde
@app.route("/unidades/adicionar", methods=["POST"])
def adicionar_unidade():
    conn = get_conn()
    mun_id = request.form.get("municipio_id", type=int)
    comp_id = request.form.get("competencia_id", type=int)
    conn.execute("""
        INSERT INTO unidades_saude (municipio_id, cod_unidade, nome_unidade, nivel_atencao, cnes, endereco_bairro, responsavel_local)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        mun_id,
        request.form.get("cod_unidade", "").strip(),
        request.form.get("nome_unidade", "").strip(),
        request.form.get("nivel_atencao", "").strip(),
        request.form.get("cnes", "").strip(),
        request.form.get("endereco_bairro", "").strip(),
        request.form.get("responsavel_local", "").strip(),
    ))
    conn.commit()
    conn.close()
    flash("Unidade de saúde cadastrada!", "success")
    return redirect(url_for("index", municipio_id=mun_id, competencia_id=comp_id, aba="cadastro_municipio"))


# 3, 4, 16, 17 - Profissionais (Admissão e Demissão)
@app.route("/profissionais/salvar", methods=["POST"])
def salvar_profissional():
    conn = get_conn()
    mun_id = request.form.get("municipio_id", type=int)
    comp_id = request.form.get("competencia_id", type=int)
    prof_id = request.form.get("profissional_id", type=int)

    vinc = request.form.get("tipo_vinculo", "PF")
    pct_default = 11.0 if vinc == "PF" else 15.0
    pct_imp = float(request.form.get("percentual_imposto") or pct_default)

    dados = (
        mun_id,
        request.form.get("unidade_id", type=int),
        request.form.get("nome_completo", "").strip(),
        request.form.get("cpf_cnpj", "").strip(),
        request.form.get("conselho_uf", "").strip(),
        request.form.get("funcao", "").strip(),
        vinc,
        pct_imp,
        float(request.form.get("salario_base_bruto") or 0.0),
        float(request.form.get("valor_plantao_unitario") or 0.0),
        float(request.form.get("complemento_piso_enfermagem") or 0.0),
        request.form.get("data_admissao") or None,
        float(request.form.get("custo_admissao") or 0.0),
        request.form.get("obs_admissao", "").strip(),
        request.form.get("data_demissao") or None,
        float(request.form.get("custo_demissao") or 0.0),
        request.form.get("motivo_demissao", "").strip(),
        request.form.get("status_vinculo", "Ativo"),
    )
    if prof_id:
        conn.execute("""
            UPDATE profissionais SET
                municipio_id=?, unidade_id=?, nome_completo=?, cpf_cnpj=?, conselho_uf=?,
                funcao=?, tipo_vinculo=?, percentual_imposto=?, salario_base_bruto=?,
                valor_plantao_unitario=?, complemento_piso_enfermagem=?,
                data_admissao=?, custo_admissao=?, obs_admissao=?,
                data_demissao=?, custo_demissao=?, motivo_demissao=?, status_vinculo=?
            WHERE id=?
        """, (*dados, prof_id))
        flash("Cadastro do profissional atualizado!", "success")
    else:
        conn.execute("""
            INSERT INTO profissionais (
                municipio_id, unidade_id, nome_completo, cpf_cnpj, conselho_uf,
                funcao, tipo_vinculo, percentual_imposto, salario_base_bruto,
                valor_plantao_unitario, complemento_piso_enfermagem,
                data_admissao, custo_admissao, obs_admissao,
                data_demissao, custo_demissao, motivo_demissao, status_vinculo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, dados)
        flash("Profissional cadastrado com sucesso!", "success")
    conn.commit()
    conn.close()
    return redirect(url_for("index", municipio_id=mun_id, competencia_id=comp_id, aba=request.form.get("aba_retorno", "profissionais")))


@app.route("/profissionais/demitir", methods=["POST"])
def registrar_demissao():
    conn = get_conn()
    mun_id = request.form.get("municipio_id", type=int)
    comp_id = request.form.get("competencia_id", type=int)
    prof_id = request.form.get("profissional_id", type=int)
    conn.execute("""
        UPDATE profissionais SET
            status_vinculo = 'Demitido',
            data_demissao = ?,
            custo_demissao = ?,
            motivo_demissao = ?
        WHERE id = ?
    """, (
        request.form.get("data_demissao"),
        float(request.form.get("custo_demissao") or 0.0),
        request.form.get("motivo_demissao", "").strip(),
        prof_id
    ))
    conn.commit()
    conn.close()
    flash("Demissão e custos rescisórios registrados!", "warning")
    return redirect(url_for("index", municipio_id=mun_id, competencia_id=comp_id, aba="admissoes_demissoes"))


# 5 a 10 - Lançar item na Folha de Pagamento (com cálculo automático 11% PF / 15% PJ + Plantões + Piso Enfermagem Isento)
@app.route("/folha/lancar", methods=["POST"])
def lancar_folha():
    conn = get_conn()
    mun_id = request.form.get("municipio_id", type=int)
    comp_id = request.form.get("competencia_id", type=int)
    prof_id = request.form.get("profissional_id", type=int)
    prof = conn.execute("SELECT * FROM profissionais WHERE id = ?", (prof_id,)).fetchone()

    unidade_id = request.form.get("unidade_id", type=int) or prof["unidade_id"]
    funcao = request.form.get("funcao_snapshot", "").strip() or prof["funcao"]
    vinc = request.form.get("tipo_vinculo") or prof["tipo_vinculo"]

    # Regra: 11% PF e 15% PJ (editável se necessário)
    pct_padrao = 11.0 if vinc == "PF" else 15.0
    pct_imp = float(request.form.get("percentual_imposto") or pct_padrao)

    bruto_base = float(request.form.get("valor_bruto_base") or 0.0)
    qtd_plantoes = float(request.form.get("qtd_plantoes_extras") or 0.0)
    val_unit_plantao = float(request.form.get("valor_unitario_plantao") or 0.0)
    total_plantoes = round(qtd_plantoes * val_unit_plantao, 2)

    piso_enf = float(request.form.get("complemento_piso_enfermagem") or 0.0)  # ISENTO DE DESCONTOS
    outros_acr = float(request.form.get("outros_acrescimos") or 0.0)
    outros_desc = float(request.form.get("outros_descontos") or 0.0)

    bruto_tributavel = round(bruto_base + total_plantoes + outros_acr, 2)
    valor_imposto = round(bruto_tributavel * (pct_imp / 100.0), 2)
    valor_liquido = round((bruto_tributavel - valor_imposto - outros_desc) + piso_enf, 2)

    conn.execute("""
        INSERT INTO folha_pagamentos (
            competencia_id, municipio_id, unidade_id, profissional_id, funcao_snapshot,
            tipo_vinculo, valor_bruto_base, qtd_plantoes_extras, valor_unitario_plantao,
            valor_total_plantoes, valor_bruto_tributavel, percentual_imposto, valor_imposto,
            complemento_piso_enfermagem, outros_acrescimos, outros_descontos, valor_liquido,
            bloco_relatorio, tipo_entrada, status_pagamento, observacao
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        comp_id, mun_id, unidade_id, prof_id, funcao, vinc,
        bruto_base, qtd_plantoes, val_unit_plantao, total_plantoes,
        bruto_tributavel, pct_imp, valor_imposto, piso_enf,
        outros_acr, outros_desc, valor_liquido,
        request.form.get("bloco_relatorio", "Bloco 01 - Folha Regular"),
        request.form.get("tipo_entrada", "Mensalista / Plantonista"),
        request.form.get("status_pagamento", "Pago"),
        request.form.get("observacao", "").strip(),
    ))
    conn.commit()
    conn.close()
    flash(f"Lançamento na folha efetuado para {prof['nome_completo']} — Líquido: {fmt_brl(valor_liquido)}", "success")
    return redirect(url_for("index", municipio_id=mun_id, competencia_id=comp_id, aba="folha"))


@app.route("/folha/excluir/<int:item_id>", methods=["POST"])
def excluir_folha(item_id):
    conn = get_conn()
    mun_id = request.form.get("municipio_id", type=int)
    comp_id = request.form.get("competencia_id", type=int)
    conn.execute("DELETE FROM folha_pagamentos WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    flash("Registro removido da folha.", "info")
    return redirect(url_for("index", municipio_id=mun_id, competencia_id=comp_id, aba="folha"))


# 15 - Movimentações Financeiras (Entradas, Saídas, Custos, Despesas, Impostos)
@app.route("/financeiro/lancar", methods=["POST"])
def lancar_financeiro():
    conn = get_conn()
    mun_id = request.form.get("municipio_id", type=int)
    comp_id = request.form.get("competencia_id", type=int)
    bruto = float(request.form.get("valor_bruto") or 0.0)
    imp = float(request.form.get("valor_imposto_retido") or 0.0)
    liq = float(request.form.get("valor_liquido") or (bruto - imp))
    conn.execute("""
        INSERT INTO movimentacoes_financeiras (
            competencia_id, municipio_id, data_mov, tipo_mov, categoria_bloco, rubrica,
            favorecido_fornecedor, cpf_cnpj, num_documento_nf, valor_bruto, valor_imposto_retido,
            valor_liquido, comprovante_anexo, observacao
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        comp_id, mun_id,
        request.form.get("data_mov"),
        request.form.get("tipo_mov"),
        request.form.get("categoria_bloco"),
        request.form.get("rubrica"),
        request.form.get("favorecido_fornecedor", "").strip(),
        request.form.get("cpf_cnpj", "").strip(),
        request.form.get("num_documento_nf", "").strip(),
        bruto, imp, liq,
        request.form.get("comprovante_anexo", "Sim"),
        request.form.get("observacao", "").strip(),
    ))
    conn.commit()
    conn.close()
    flash("Movimentação financeira registrada!", "success")
    return redirect(url_for("index", municipio_id=mun_id, competencia_id=comp_id, aba="financeiro"))


# 18 - Atividades (Campanhas, Eventos e Ações de Saúde)
@app.route("/atividades/lancar", methods=["POST"])
def lancar_atividade():
    conn = get_conn()
    mun_id = request.form.get("municipio_id", type=int)
    comp_id = request.form.get("competencia_id", type=int)
    repasse = float(request.form.get("valor_repasse") or 0.0)
    pct_op = float(request.form.get("percentual_operacionalizacao") or 0.0)
    custo = float(request.form.get("custo_execucao") or 0.0)
    val_op = round(repasse * (pct_op / 100.0), 2)
    saldo = round(repasse - val_op - custo, 2)

    conn.execute("""
        INSERT INTO atividades_saude (
            competencia_id, municipio_id, unidade_id, tipo_atividade, titulo, data_realizacao,
            publico_atendido, valor_repasse, percentual_operacionalizacao, valor_operacionalizacao,
            custo_execucao, saldo_atividade, descricao_detalhada
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        comp_id, mun_id,
        request.form.get("unidade_id", type=int),
        request.form.get("tipo_atividade"),
        request.form.get("titulo", "").strip(),
        request.form.get("data_realizacao"),
        request.form.get("publico_atendido", type=int) or 0,
        repasse, pct_op, val_op, custo, saldo,
        request.form.get("descricao_detalhada", "").strip()
    ))
    conn.commit()
    conn.close()
    flash("Campanha / Evento / Ação de Saúde registrada!", "success")
    return redirect(url_for("index", municipio_id=mun_id, competencia_id=comp_id, aba="atividades"))


# 21 - Produção Assistencial (Anexo 1 & 2)
@app.route("/producao/lancar", methods=["POST"])
def lancar_producao():
    conn = get_conn()
    mun_id = request.form.get("municipio_id", type=int)
    comp_id = request.form.get("competencia_id", type=int)
    part = request.form.get("qtd_participacoes", type=int) or 0
    fator = float(request.form.get("fator_ato_unico") or 1.0)
    atos = round(part * fator, 2)
    conn.execute("""
        INSERT INTO producao_assistencial (
            competencia_id, municipio_id, unidade_id, profissional_id, frente_meta,
            codigo_sigtap, descricao_procedimento, qtd_participacoes, fator_ato_unico,
            qtd_atos_consolidados, doc_origem, obs_auditoria
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        comp_id, mun_id,
        request.form.get("unidade_id", type=int),
        request.form.get("profissional_id", type=int),
        request.form.get("frente_meta"),
        request.form.get("codigo_sigtap", "").strip(),
        request.form.get("descricao_procedimento", "").strip(),
        part, fator, atos,
        request.form.get("doc_origem", "BDP"),
        request.form.get("obs_auditoria", "").strip()
    ))
    conn.commit()
    conn.close()
    flash("Produção assistencial lançada!", "success")
    return redirect(url_for("index", municipio_id=mun_id, competencia_id=comp_id, aba="prestacao_contas"))


# Exportações Oficiais (Excel Anexo 1 + Relatório Word Anexo 2)
@app.route("/exportar/excel/<int:competencia_id>")
def exportar_excel(competencia_id):
    filepath, filename = gerar_excel_prestacao_contas(competencia_id, EXPORT_DIR)
    return send_file(filepath, as_attachment=True, download_name=filename)


@app.route("/exportar/docx/<int:competencia_id>")
def exportar_docx(competencia_id):
    filepath, filename = gerar_docx_prestacao_contas(competencia_id, EXPORT_DIR)
    return send_file(filepath, as_attachment=True, download_name=filename)


def abrir_navegador():
    webbrowser.open_new("http://127.0.0.1:5050/")


if __name__ == "__main__":
    init_db()
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        Timer(1.2, abrir_navegador).start()
    app.run(host="127.0.0.1", port=5050, debug=False)

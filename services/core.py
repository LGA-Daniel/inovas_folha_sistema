from database import get_conn


def listar_municipios():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM municipios ORDER BY nome")
            return cur.fetchall()


def obter_municipio(mun_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM municipios WHERE id = %s", (mun_id,))
            return cur.fetchone()


def salvar_municipio(dados: dict, mun_id: int | None = None) -> int:
    params = (
        dados.get("nome", "").strip(),
        dados.get("uf", "PE").strip().upper(),
        dados.get("cnpj_contratante", "").strip(),
        dados.get("contratante", "").strip(),
        dados.get("executora", "INOVAS PE - Instituto de Inovação e Assistência em Saúde de Pernambuco").strip(),
        dados.get("cnpj_executora", "05.391.279/0001-03").strip(),
        dados.get("instrumento_contrato", "").strip(),
        dados.get("processo_licitatorio", "").strip(),
        dados.get("credenciamento", "").strip(),
        dados.get("vigencia_inicio", "").strip(),
        dados.get("vigencia_fim", "").strip(),
        float(dados.get("valor_global") or 0.0),
        float(dados.get("percentual_operacionalizacao_padrao") or 0.0),
        dados.get("conta_corrente", "").strip(),
        dados.get("conta_aplicacao", "").strip(),
        dados.get("responsavel_tecnico", "").strip(),
        dados.get("registro_profissional", "").strip(),
    )
    with get_conn() as conn:
        with conn.cursor() as cur:
            if mun_id:
                cur.execute("""
                    UPDATE municipios SET
                        nome=%s, uf=%s, cnpj_contratante=%s, contratante=%s, executora=%s, cnpj_executora=%s,
                        instrumento_contrato=%s, processo_licitatorio=%s, credenciamento=%s,
                        vigencia_inicio=%s, vigencia_fim=%s, valor_global=%s, percentual_operacionalizacao_padrao=%s,
                        conta_corrente=%s, conta_aplicacao=%s, responsavel_tecnico=%s, registro_profissional=%s
                    WHERE id=%s
                """, (*params, mun_id))
            else:
                cur.execute("""
                    INSERT INTO municipios (
                        nome, uf, cnpj_contratante, contratante, executora, cnpj_executora,
                        instrumento_contrato, processo_licitatorio, credenciamento,
                        vigencia_inicio, vigencia_fim, valor_global, percentual_operacionalizacao_padrao,
                        conta_corrente, conta_aplicacao, responsavel_tecnico, registro_profissional
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, params)
                mun_id = cur.fetchone()["id"]
        conn.commit()
    return mun_id


def listar_unidades(mun_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM unidades_saude WHERE municipio_id = %s ORDER BY nome_unidade", (mun_id,))
            return cur.fetchall()


def adicionar_unidade(mun_id: int, dados: dict):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO unidades_saude (
                    municipio_id, cod_unidade, nome_unidade, nivel_atencao, cnes, endereco_bairro, responsavel_local
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                mun_id,
                dados.get("cod_unidade", "").strip(),
                dados.get("nome_unidade", "").strip(),
                dados.get("nivel_atencao", "").strip(),
                dados.get("cnes", "").strip(),
                dados.get("endereco_bairro", "").strip(),
                dados.get("responsavel_local", "").strip(),
            ))
        conn.commit()


def listar_metas(mun_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM metas_contratuais WHERE municipio_id = %s ORDER BY id_meta", (mun_id,))
            return cur.fetchall()


def listar_competencias(mun_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM competencias WHERE municipio_id = %s ORDER BY ano DESC, mes DESC",
                (mun_id,),
            )
            return cur.fetchall()


def obter_competencia(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM competencias WHERE id = %s", (comp_id,))
            return cur.fetchone()


def salvar_competencia(mun_id: int, ano: int, mes: int, dados: dict) -> tuple[int, bool]:
    comp_str = f"{ano:04d}-{mes:02d}"
    params = (
        float(dados.get("valor_repasse_folha") or 0.0),
        float(dados.get("percentual_operacionalizacao") or 0.0),
        float(dados.get("saldo_anterior_cc") or 0.0),
        float(dados.get("saldo_anterior_aplicacao") or 0.0),
        float(dados.get("rendimentos_aplicacao") or 0.0),
        float(dados.get("tarifas_bancarias") or 0.0),
        float(dados.get("saldo_final_real_cc") or 0.0),
        float(dados.get("saldo_final_real_aplicacao") or 0.0),
        dados.get("observacoes_gerais", "").strip(),
    )
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM competencias WHERE municipio_id = %s AND ano = %s AND mes = %s",
                (mun_id, ano, mes),
            )
            existing = cur.fetchone()
            if existing:
                comp_id = existing["id"]
                cur.execute("""
                    UPDATE competencias SET
                        valor_repasse_folha=%s, percentual_operacionalizacao=%s,
                        saldo_anterior_cc=%s, saldo_anterior_aplicacao=%s, rendimentos_aplicacao=%s,
                        tarifas_bancarias=%s, saldo_final_real_cc=%s, saldo_final_real_aplicacao=%s,
                        observacoes_gerais=%s
                    WHERE id=%s
                """, (*params, comp_id))
                atualizado = True
            else:
                cur.execute("""
                    INSERT INTO competencias (
                        municipio_id, ano, mes, competencia_str, valor_repasse_folha, percentual_operacionalizacao,
                        saldo_anterior_cc, saldo_anterior_aplicacao, rendimentos_aplicacao, tarifas_bancarias,
                        saldo_final_real_cc, saldo_final_real_aplicacao, observacoes_gerais
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (mun_id, ano, mes, comp_str, *params))
                comp_id = cur.fetchone()["id"]
                atualizado = False
        conn.commit()
    return comp_id, atualizado


def listar_profissionais(mun_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.*, u.nome_unidade
                FROM profissionais p
                LEFT JOIN unidades_saude u ON p.unidade_id = u.id
                WHERE p.municipio_id = %s
                ORDER BY p.status_vinculo, p.nome_completo
            """, (mun_id,))
            return cur.fetchall()


def salvar_profissional(mun_id: int, dados: dict, prof_id: int | None = None):
    vinc = dados.get("tipo_vinculo", "PF")
    pct_default = 11.0 if vinc == "PF" else 15.0
    pct_imp = float(dados.get("percentual_imposto") if dados.get("percentual_imposto") is not None else pct_default)
    params = (
        mun_id,
        dados.get("unidade_id") or None,
        dados.get("nome_completo", "").strip(),
        dados.get("cpf_cnpj", "").strip(),
        dados.get("conselho_uf", "").strip(),
        dados.get("funcao", "").strip(),
        vinc,
        pct_imp,
        float(dados.get("salario_base_bruto") or 0.0),
        float(dados.get("valor_plantao_unitario") or 0.0),
        float(dados.get("complemento_piso_enfermagem") or 0.0),
        dados.get("data_admissao") or None,
        float(dados.get("custo_admissao") or 0.0),
        dados.get("obs_admissao", "").strip(),
        dados.get("data_demissao") or None,
        float(dados.get("custo_demissao") or 0.0),
        dados.get("motivo_demissao", "").strip(),
        dados.get("status_vinculo", "Ativo"),
    )
    with get_conn() as conn:
        with conn.cursor() as cur:
            if prof_id:
                cur.execute("""
                    UPDATE profissionais SET
                        municipio_id=%s, unidade_id=%s, nome_completo=%s, cpf_cnpj=%s, conselho_uf=%s,
                        funcao=%s, tipo_vinculo=%s, percentual_imposto=%s, salario_base_bruto=%s,
                        valor_plantao_unitario=%s, complemento_piso_enfermagem=%s,
                        data_admissao=%s, custo_admissao=%s, obs_admissao=%s,
                        data_demissao=%s, custo_demissao=%s, motivo_demissao=%s, status_vinculo=%s
                    WHERE id=%s
                """, (*params, prof_id))
            else:
                cur.execute("""
                    INSERT INTO profissionais (
                        municipio_id, unidade_id, nome_completo, cpf_cnpj, conselho_uf,
                        funcao, tipo_vinculo, percentual_imposto, salario_base_bruto,
                        valor_plantao_unitario, complemento_piso_enfermagem,
                        data_admissao, custo_admissao, obs_admissao,
                        data_demissao, custo_demissao, motivo_demissao, status_vinculo
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, params)
        conn.commit()


def registrar_demissao(prof_id: int, data_demissao: str, custo_demissao: float, motivo_demissao: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE profissionais SET
                    status_vinculo = 'Demitido',
                    data_demissao = %s,
                    custo_demissao = %s,
                    motivo_demissao = %s
                WHERE id = %s
            """, (data_demissao, float(custo_demissao or 0.0), motivo_demissao.strip(), prof_id))
        conn.commit()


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


def listar_folha(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT f.*, p.nome_completo, p.cpf_cnpj, p.conselho_uf, u.nome_unidade
                FROM folha_pagamentos f
                JOIN profissionais p ON f.profissional_id = p.id
                LEFT JOIN unidades_saude u ON f.unidade_id = u.id
                WHERE f.competencia_id = %s
                ORDER BY f.bloco_relatorio, u.nome_unidade, p.nome_completo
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
                SELECT tipo_entrada, tipo_vinculo,
                       COUNT(*) AS qtd,
                       SUM(valor_bruto_tributavel) AS bruto_trib,
                       SUM(valor_imposto) AS impostos,
                       SUM(complemento_piso_enfermagem) AS piso_enf,
                       SUM(valor_liquido) AS liquido
                FROM folha_pagamentos
                WHERE competencia_id = %s
                GROUP BY tipo_entrada, tipo_vinculo
                ORDER BY tipo_entrada
            """, (comp_id,))
            return cur.fetchall()


def lancar_folha(comp_id: int, mun_id: int, dados: dict) -> float:
    calc = calcular_valores_folha(
        float(dados.get("valor_bruto_base") or 0.0),
        float(dados.get("qtd_plantoes_extras") or 0.0),
        float(dados.get("valor_unitario_plantao") or 0.0),
        float(dados.get("outros_acrescimos") or 0.0),
        float(dados.get("outros_descontos") or 0.0),
        float(dados.get("percentual_imposto") or 11.0),
        float(dados.get("complemento_piso_enfermagem") or 0.0),
    )
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO folha_pagamentos (
                    competencia_id, municipio_id, unidade_id, profissional_id, funcao_snapshot,
                    tipo_vinculo, valor_bruto_base, qtd_plantoes_extras, valor_unitario_plantao,
                    valor_total_plantoes, valor_bruto_tributavel, percentual_imposto, valor_imposto,
                    complemento_piso_enfermagem, outros_acrescimos, outros_descontos, valor_liquido,
                    bloco_relatorio, tipo_entrada, status_pagamento, observacao
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                comp_id,
                mun_id,
                dados.get("unidade_id") or None,
                dados["profissional_id"],
                dados.get("funcao_snapshot", "").strip(),
                dados.get("tipo_vinculo", "PF"),
                float(dados.get("valor_bruto_base") or 0.0),
                float(dados.get("qtd_plantoes_extras") or 0.0),
                float(dados.get("valor_unitario_plantao") or 0.0),
                calc["total_plantoes"],
                calc["bruto_tributavel"],
                float(dados.get("percentual_imposto") or 11.0),
                calc["valor_imposto"],
                float(dados.get("complemento_piso_enfermagem") or 0.0),
                float(dados.get("outros_acrescimos") or 0.0),
                float(dados.get("outros_descontos") or 0.0),
                calc["valor_liquido"],
                dados.get("bloco_relatorio", "Bloco 01 - Atenção Hospitalar"),
                dados.get("tipo_entrada", "Mensalista / Plantonista"),
                dados.get("status_pagamento", "Pago"),
                dados.get("observacao", "").strip(),
            ))
        conn.commit()
    return calc["valor_liquido"]


def excluir_folha(item_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM folha_pagamentos WHERE id = %s", (item_id,))
        conn.commit()


def listar_movimentacoes(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT * FROM movimentacoes_financeiras
                WHERE competencia_id = %s
                ORDER BY data_mov DESC, id DESC
            """, (comp_id,))
            return cur.fetchall()


def lancar_movimentacao(comp_id: int, mun_id: int, dados: dict):
    bruto = float(dados.get("valor_bruto") or 0.0)
    imp = float(dados.get("valor_imposto_retido") or 0.0)
    liq = float(dados.get("valor_liquido") if dados.get("valor_liquido") is not None else (bruto - imp))
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO movimentacoes_financeiras (
                    competencia_id, municipio_id, data_mov, tipo_mov, categoria_bloco, rubrica,
                    favorecido_fornecedor, cpf_cnpj, num_documento_nf, valor_bruto, valor_imposto_retido,
                    valor_liquido, comprovante_anexo, observacao
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                comp_id, mun_id,
                dados.get("data_mov", ""),
                dados.get("tipo_mov", "Saida"),
                dados.get("categoria_bloco", ""),
                dados.get("rubrica", ""),
                dados.get("favorecido_fornecedor", "").strip(),
                dados.get("cpf_cnpj", "").strip(),
                dados.get("num_documento_nf", "").strip(),
                bruto, imp, liq,
                dados.get("comprovante_anexo", "Sim"),
                dados.get("observacao", "").strip(),
            ))
        conn.commit()


def listar_atividades(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT a.*, u.nome_unidade
                FROM atividades_saude a
                LEFT JOIN unidades_saude u ON a.unidade_id = u.id
                WHERE a.competencia_id = %s
                ORDER BY a.data_realizacao DESC
            """, (comp_id,))
            return cur.fetchall()


def lancar_atividade(comp_id: int, mun_id: int, dados: dict):
    repasse = float(dados.get("valor_repasse") or 0.0)
    pct_op = float(dados.get("percentual_operacionalizacao") or 0.0)
    custo = float(dados.get("custo_execucao") or 0.0)
    val_op = round(repasse * (pct_op / 100.0), 2)
    saldo = round(repasse - val_op - custo, 2)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO atividades_saude (
                    competencia_id, municipio_id, unidade_id, tipo_atividade, titulo, data_realizacao,
                    publico_atendido, valor_repasse, percentual_operacionalizacao, valor_operacionalizacao,
                    custo_execucao, saldo_atividade, descricao_detalhada
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                comp_id, mun_id,
                dados.get("unidade_id") or None,
                dados.get("tipo_atividade", "Campanha"),
                dados.get("titulo", "").strip(),
                dados.get("data_realizacao", ""),
                int(dados.get("publico_atendido") or 0),
                repasse, pct_op, val_op, custo, saldo,
                dados.get("descricao_detalhada", "").strip(),
            ))
        conn.commit()


def listar_producao(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT pr.*, u.nome_unidade, p.nome_completo
                FROM producao_assistencial pr
                LEFT JOIN unidades_saude u ON pr.unidade_id = u.id
                LEFT JOIN profissionais p ON pr.profissional_id = p.id
                WHERE pr.competencia_id = %s
                ORDER BY pr.id DESC
            """, (comp_id,))
            return cur.fetchall()


def lancar_producao(comp_id: int, mun_id: int, dados: dict):
    part = int(dados.get("qtd_participacoes") or 0)
    fator = float(dados.get("fator_ato_unico") if dados.get("fator_ato_unico") is not None else 1.0)
    atos = round(part * fator, 2)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO producao_assistencial (
                    competencia_id, municipio_id, unidade_id, profissional_id, frente_meta,
                    codigo_sigtap, descricao_procedimento, qtd_participacoes, fator_ato_unico,
                    qtd_atos_consolidados, doc_origem, obs_auditoria
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                comp_id, mun_id,
                dados.get("unidade_id") or None,
                dados.get("profissional_id") or None,
                dados.get("frente_meta", ""),
                dados.get("codigo_sigtap", "").strip(),
                dados.get("descricao_procedimento", "").strip(),
                part, fator, atos,
                dados.get("doc_origem", "BDP"),
                dados.get("obs_auditoria", "").strip(),
            ))
        conn.commit()


def listar_visitas(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT * FROM visitas_pendencias
                WHERE competencia_id = %s
                ORDER BY registro_tipo, data_registro DESC
            """, (comp_id,))
            return cur.fetchall()


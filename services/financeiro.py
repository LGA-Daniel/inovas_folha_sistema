from database import get_conn
from services.competencias import competencia_esta_fechada


def listar_movimentacoes(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT * FROM movimentacoes_financeiras
                WHERE competencia_id = %s
                ORDER BY data_mov DESC, id DESC
            """, (comp_id,))
            return cur.fetchall()


def lancar_movimentacao(comp_id: int, contrato_id: int, dados: dict):
    if competencia_esta_fechada(comp_id):
        raise ValueError("A competência está Fechada e não permite novos lançamentos.")
    bruto = float(dados.get("valor_bruto") or 0.0)
    imp = float(dados.get("valor_imposto_retido") or 0.0)
    liq = float(dados.get("valor_liquido") if dados.get("valor_liquido") is not None else (bruto - imp))
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO movimentacoes_financeiras (
                    competencia_id, contrato_id, data_mov, tipo_mov, categoria_bloco, rubrica,
                    favorecido_fornecedor, cpf_cnpj, num_documento_nf, valor_bruto, valor_imposto_retido,
                    valor_liquido, comprovante_anexo, observacao
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                comp_id, contrato_id,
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


def atualizar_movimentacao(mov_id: int, dados: dict):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT competencia_id, origem_ref FROM movimentacoes_financeiras WHERE id = %s", (mov_id,))
            row = cur.fetchone()
            if not row:
                raise ValueError("Movimentação não encontrada.")
            if competencia_esta_fechada(row["competencia_id"]):
                raise ValueError("A competência está Fechada e não permite edição.")
            if (row.get("origem_ref") or "").strip():
                raise ValueError("Movimentação vinculada a pagamento da folha não pode ser alterada.")

            bruto = float(dados.get("valor_bruto") or 0.0)
            imp = float(dados.get("valor_imposto_retido") or 0.0)
            liq = float(dados.get("valor_liquido") if dados.get("valor_liquido") is not None else (bruto - imp))
            cur.execute("""
                UPDATE movimentacoes_financeiras SET
                    data_mov=%s, tipo_mov=%s, categoria_bloco=%s, rubrica=%s,
                    favorecido_fornecedor=%s, cpf_cnpj=%s, num_documento_nf=%s,
                    valor_bruto=%s, valor_imposto_retido=%s, valor_liquido=%s,
                    comprovante_anexo=%s, observacao=%s
                WHERE id=%s
            """, (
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
                mov_id,
            ))
        conn.commit()


def excluir_movimentacao(mov_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT competencia_id, origem_ref FROM movimentacoes_financeiras WHERE id = %s", (mov_id,))
            row = cur.fetchone()
            if not row:
                return
            if competencia_esta_fechada(row["competencia_id"]):
                raise ValueError("A competência está Fechada e não permite exclusão.")
            if (row.get("origem_ref") or "").strip():
                raise ValueError("Movimentação vinculada a pagamento da folha não pode ser excluída. Use a opção Estornar.")
            cur.execute("DELETE FROM movimentacoes_financeiras WHERE id = %s", (mov_id,))
        conn.commit()


def estornar_movimentacao(mov_id: int, motivo: str = "") -> int:
    """Estorna uma movimentação automática de pagamento da folha, voltando os itens correspondentes para Pendente."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, competencia_id, origem_ref FROM movimentacoes_financeiras WHERE id = %s",
                (mov_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Movimentação não encontrada.")
            if competencia_esta_fechada(row["competencia_id"]):
                raise ValueError("A competência está Fechada e não permite estorno.")

            origem_ref = (row.get("origem_ref") or "").strip()
            if origem_ref.startswith("FOLHA_ITEM:"):
                ids = [int(origem_ref.split(":", 1)[1])]
            elif origem_ref.startswith("FOLHA_LOTE:"):
                partes = origem_ref.split(":")
                ids_str = partes[3] if len(partes) >= 4 else ""
                ids = [int(x) for x in ids_str.split("_") if x.isdigit()]
            else:
                raise ValueError("Apenas movimentações automáticas da folha podem ser estornadas.")

            if ids:
                motivo_limpo = (motivo or "").strip()
                if motivo_limpo:
                    nota = f" [Estornado: {motivo_limpo}]"
                    cur.execute(
                        """
                        UPDATE folha_pagamentos
                        SET status_pagamento = 'Pendente',
                            data_pagamento = NULL,
                            observacao = COALESCE(observacao, '') || %s
                        WHERE id = ANY(%s)
                        """,
                        (nota, ids),
                    )
                else:
                    cur.execute(
                        """
                        UPDATE folha_pagamentos
                        SET status_pagamento = 'Pendente',
                            data_pagamento = NULL
                        WHERE id = ANY(%s)
                        """,
                        (ids,),
                    )
                qtd = cur.rowcount
            else:
                qtd = 0

            cur.execute("DELETE FROM movimentacoes_financeiras WHERE id = %s", (mov_id,))
        conn.commit()
    return qtd


def _sync_taxa_op_repasse(cur, repasse_id: int, comp_id: int, contrato_id: int, dados_repasse: dict, pct_taxa: float):
    """Cria, atualiza ou remove a saída automática de Taxa de Operacionalização vinculada ao repasse."""
    origem_ref = f"TAXA_OP_REPASSE:{repasse_id}"
    valor_repasse = float(dados_repasse.get("valor_liquido") or 0.0)
    pct = max(float(pct_taxa or 0.0), 0.0)
    valor_taxa = round(valor_repasse * (pct / 100.0), 2)

    if valor_taxa <= 0.0:
        cur.execute("DELETE FROM movimentacoes_financeiras WHERE origem_ref = %s", (origem_ref,))
        return

    rubrica = f"Taxa de Operacionalização ({pct:.2f}%) — Repasse {dados_repasse.get('num_documento_nf') or f'#{repasse_id}'}"
    obs = (
        f"Remuneração do instituto transferida para o caixa da empresa (fora do contrato). "
        f"Base: R$ {valor_repasse:,.2f} × {pct:.2f}%."
    ).replace(",", "X").replace(".", ",").replace("X", ".")

    cur.execute("SELECT id FROM movimentacoes_financeiras WHERE origem_ref = %s", (origem_ref,))
    existing = cur.fetchone()
    if existing:
        cur.execute(
            """
            UPDATE movimentacoes_financeiras SET
                data_mov=%s, rubrica=%s, num_documento_nf=%s,
                valor_bruto=%s, valor_imposto_retido=0.0, valor_liquido=%s,
                observacao=%s
            WHERE id=%s
            """,
            (
                dados_repasse.get("data_mov", ""),
                rubrica,
                dados_repasse.get("num_documento_nf", "").strip(),
                valor_taxa,
                valor_taxa,
                obs,
                existing["id"],
            ),
        )
    else:
        cur.execute(
            """
            INSERT INTO movimentacoes_financeiras (
                competencia_id, contrato_id, data_mov, tipo_mov, categoria_bloco, rubrica,
                favorecido_fornecedor, cpf_cnpj, num_documento_nf, valor_bruto, valor_imposto_retido,
                valor_liquido, comprovante_anexo, origem_ref, observacao
            ) VALUES (%s, %s, %s, 'Saida', 'Taxa de Operacionalização', %s,
                      'INOVAS PE (Caixa da Empresa)', '05.391.279/0001-03', %s, %s, 0.0, %s, 'Sim', %s, %s)
            """,
            (
                comp_id,
                contrato_id,
                dados_repasse.get("data_mov", ""),
                rubrica,
                dados_repasse.get("num_documento_nf", "").strip(),
                valor_taxa,
                valor_taxa,
                origem_ref,
                obs,
            ),
        )


def lancar_repasse_com_taxa(comp_id: int, contrato_id: int, dados: dict, pct_taxa: float = 0.0) -> int:
    if competencia_esta_fechada(comp_id):
        raise ValueError("A competência está Fechada e não permite novos repasses.")
    valor = float(dados.get("valor_liquido") or 0.0)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO movimentacoes_financeiras (
                    competencia_id, contrato_id, data_mov, tipo_mov, categoria_bloco, rubrica,
                    favorecido_fornecedor, cpf_cnpj, num_documento_nf, valor_bruto, valor_imposto_retido,
                    valor_liquido, comprovante_anexo, observacao
                ) VALUES (%s, %s, %s, 'Entrada', 'Repasses Contratuais', %s, %s, %s, %s, %s, 0.0, %s, %s, %s)
                RETURNING id
            """, (
                comp_id,
                contrato_id,
                dados.get("data_mov", ""),
                dados.get("rubrica", "").strip(),
                dados.get("favorecido_fornecedor", "").strip(),
                dados.get("cpf_cnpj", "").strip(),
                dados.get("num_documento_nf", "").strip(),
                valor,
                valor,
                dados.get("comprovante_anexo", "Sim"),
                dados.get("observacao", "").strip(),
            ))
            repasse_id = cur.fetchone()["id"]
            _sync_taxa_op_repasse(cur, repasse_id, comp_id, contrato_id, dados, pct_taxa)
        conn.commit()
    return repasse_id


def atualizar_repasse_com_taxa(repasse_id: int, dados: dict, pct_taxa: float = 0.0):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT competencia_id, contrato_id FROM movimentacoes_financeiras WHERE id = %s",
                (repasse_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Repasse não encontrado.")
            if competencia_esta_fechada(row["competencia_id"]):
                raise ValueError("A competência está Fechada e não permite edição.")
            valor = float(dados.get("valor_liquido") or 0.0)
            cur.execute("""
                UPDATE movimentacoes_financeiras SET
                    data_mov=%s, rubrica=%s, favorecido_fornecedor=%s, cpf_cnpj=%s,
                    num_documento_nf=%s, valor_bruto=%s, valor_imposto_retido=0.0,
                    valor_liquido=%s, comprovante_anexo=%s, observacao=%s
                WHERE id=%s
            """, (
                dados.get("data_mov", ""),
                dados.get("rubrica", "").strip(),
                dados.get("favorecido_fornecedor", "").strip(),
                dados.get("cpf_cnpj", "").strip(),
                dados.get("num_documento_nf", "").strip(),
                valor,
                valor,
                dados.get("comprovante_anexo", "Sim"),
                dados.get("observacao", "").strip(),
                repasse_id,
            ))
            _sync_taxa_op_repasse(cur, repasse_id, row["competencia_id"], row["contrato_id"], dados, pct_taxa)
        conn.commit()


def excluir_repasse_com_taxa(repasse_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT competencia_id FROM movimentacoes_financeiras WHERE id = %s", (repasse_id,))
            row = cur.fetchone()
            if not row:
                return
            if competencia_esta_fechada(row["competencia_id"]):
                raise ValueError("A competência está Fechada e não permite exclusão.")
            cur.execute("DELETE FROM movimentacoes_financeiras WHERE origem_ref = %s", (f"TAXA_OP_REPASSE:{repasse_id}",))
            cur.execute("DELETE FROM movimentacoes_financeiras WHERE id = %s", (repasse_id,))
        conn.commit()


def resumo_conciliacao_rubricas(contrato_id: int, comp_id: int | None = None) -> dict:
    """Agrega entradas, taxa de operacionalização (separada) e saídas do contrato por categoria e rubrica."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            if comp_id:
                where_mov = "WHERE m.contrato_id = %s AND m.competencia_id = %s"
                params_mov = (contrato_id, comp_id)
                where_fol = "WHERE f.contrato_id = %s AND f.competencia_id = %s AND f.status_pagamento <> 'Pago'"
                params_fol = (contrato_id, comp_id)
            else:
                where_mov = "WHERE m.contrato_id = %s"
                params_mov = (contrato_id,)
                where_fol = "WHERE f.contrato_id = %s AND f.status_pagamento <> 'Pago'"
                params_fol = (contrato_id,)

            cur.execute(
                f"""
                SELECT
                    m.categoria_bloco,
                    COALESCE(SUM(CASE WHEN m.tipo_mov = 'Entrada' THEN m.valor_liquido ELSE 0 END), 0) AS entradas,
                    COALESCE(SUM(CASE WHEN m.tipo_mov = 'Saida' THEN m.valor_liquido ELSE 0 END), 0) AS saidas,
                    COALESCE(SUM(m.valor_imposto_retido), 0) AS impostos,
                    COUNT(*) AS qtd
                FROM movimentacoes_financeiras m
                {where_mov}
                GROUP BY m.categoria_bloco
                ORDER BY m.categoria_bloco
                """,
                params_mov,
            )
            todas_categorias = cur.fetchall()

            cur.execute(
                f"""
                SELECT
                    m.tipo_mov,
                    m.categoria_bloco,
                    m.rubrica,
                    CASE
                        WHEN COALESCE(m.origem_ref, '') LIKE 'TAXA_OP_REPASSE:%%' THEN 'Taxa Instituto (Automática)'
                        WHEN COALESCE(m.origem_ref, '') <> '' THEN 'Automática (Folha)'
                        ELSE 'Manual / Repasse'
                    END AS origem,
                    COALESCE(SUM(CASE WHEN m.tipo_mov = 'Entrada' THEN m.valor_liquido ELSE 0 END), 0) AS entradas,
                    COALESCE(SUM(CASE WHEN m.tipo_mov = 'Saida' THEN m.valor_liquido ELSE 0 END), 0) AS saidas,
                    COALESCE(SUM(m.valor_imposto_retido), 0) AS impostos,
                    COUNT(*) AS qtd
                FROM movimentacoes_financeiras m
                {where_mov}
                GROUP BY m.tipo_mov, m.categoria_bloco, m.rubrica,
                         CASE
                             WHEN COALESCE(m.origem_ref, '') LIKE 'TAXA_OP_REPASSE:%%' THEN 'Taxa Instituto (Automática)'
                             WHEN COALESCE(m.origem_ref, '') <> '' THEN 'Automática (Folha)'
                             ELSE 'Manual / Repasse'
                         END
                ORDER BY m.tipo_mov, m.categoria_bloco, m.rubrica
                """,
                params_mov,
            )
            rubricas = cur.fetchall()

            cur.execute(
                f"""
                SELECT
                    f.tipo_folha,
                    f.bloco_relatorio,
                    COUNT(*) AS qtd,
                    COALESCE(SUM(f.valor_bruto_tributavel), 0) AS bruto,
                    COALESCE(SUM(f.valor_imposto), 0) AS retencoes,
                    COALESCE(SUM(f.valor_liquido), 0) AS liquido_pendente
                FROM folha_pagamentos f
                {where_fol}
                GROUP BY f.tipo_folha, f.bloco_relatorio
                ORDER BY f.tipo_folha, f.bloco_relatorio
                """,
                params_fol,
            )
            folha_pendente = cur.fetchall()

    is_taxa = lambda cat: (cat or "").strip().lower() == "taxa de operacionalização"
    categorias_contrato = [c for c in todas_categorias if not is_taxa(c["categoria_bloco"])]
    taxas_op = [c for c in todas_categorias if is_taxa(c["categoria_bloco"])]

    tot_ent = round(sum(float(c["entradas"] or 0.0) for c in todas_categorias), 2)
    tot_taxa_op = round(sum(float(c["saidas"] or 0.0) for c in taxas_op), 2)
    tot_sai_contrato = round(sum(float(c["saidas"] or 0.0) for c in categorias_contrato), 2)
    tot_sai = round(tot_sai_contrato + tot_taxa_op, 2)
    tot_imp = round(sum(float(c["impostos"] or 0.0) for c in todas_categorias), 2)
    saldo_caixa = round(tot_ent - tot_taxa_op - tot_sai_contrato, 2)
    tot_pend = round(sum(float(f["liquido_pendente"] or 0.0) for f in folha_pendente), 2)
    saldo_projetado = round(saldo_caixa - tot_pend, 2)

    return {
        "categorias": categorias_contrato,
        "rubricas": [r for r in rubricas if not is_taxa(r["categoria_bloco"])],
        "rubricas_taxa_op": [r for r in rubricas if is_taxa(r["categoria_bloco"])],
        "folha_pendente": folha_pendente,
        "total_entradas": tot_ent,
        "total_taxa_operacionalizacao": tot_taxa_op,
        "total_saidas_contrato": tot_sai_contrato,
        "total_saidas": tot_sai,
        "total_impostos": tot_imp,
        "saldo_caixa": saldo_caixa,
        "total_pendente": tot_pend,
        "saldo_projetado": saldo_projetado,
    }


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


def lancar_producao(comp_id: int, contrato_id: int, dados: dict):
    part = int(dados.get("qtd_participacoes") or 0)
    fator = float(dados.get("fator_ato_unico") if dados.get("fator_ato_unico") is not None else 1.0)
    atos = round(part * fator, 2)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO producao_assistencial (
                    competencia_id, contrato_id, unidade_id, profissional_id, frente_meta,
                    codigo_sigtap, descricao_procedimento, qtd_participacoes, fator_ato_unico,
                    qtd_atos_consolidados, doc_origem, obs_auditoria
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                comp_id, contrato_id,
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

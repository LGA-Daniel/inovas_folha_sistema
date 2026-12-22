from database import get_conn

def listar_unidades(contrato_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM unidades_saude WHERE contrato_id = %s ORDER BY nome_unidade", (contrato_id,))
            return cur.fetchall()


def adicionar_unidade(contrato_id: int, dados: dict):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO unidades_saude (
                    contrato_id, cod_unidade, nome_unidade, nivel_atencao, cnes, endereco_bairro, responsavel_local, status
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                contrato_id,
                dados.get("cod_unidade", "").strip(),
                dados.get("nome_unidade", "").strip(),
                dados.get("nivel_atencao", "").strip(),
                dados.get("cnes", "").strip(),
                dados.get("endereco_bairro", "").strip(),
                dados.get("responsavel_local", "").strip(),
                dados.get("status", "Ativa"),
            ))
        conn.commit()


def atualizar_unidade(unidade_id: int, dados: dict):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE unidades_saude SET
                    cod_unidade=%s, nome_unidade=%s, nivel_atencao=%s, cnes=%s,
                    endereco_bairro=%s, responsavel_local=%s, status=%s
                WHERE id=%s
            """, (
                dados.get("cod_unidade", "").strip(),
                dados.get("nome_unidade", "").strip(),
                dados.get("nivel_atencao", "").strip(),
                dados.get("cnes", "").strip(),
                dados.get("endereco_bairro", "").strip(),
                dados.get("responsavel_local", "").strip(),
                dados.get("status", "Ativa"),
                unidade_id,
            ))
        conn.commit()


def excluir_unidade(unidade_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM unidades_saude WHERE id = %s", (unidade_id,))
        conn.commit()


def buscar_unidade_por_cnes(cnes: str):
    """Busca o registro mais recente de unidade em qualquer contrato pelo CNES (apenas dígitos)."""
    digits = "".join(ch for ch in (cnes or "") if ch.isdigit())
    if not digits:
        return None
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT u.*, c.titulo_contrato AS contrato_origem
                FROM unidades_saude u
                LEFT JOIN contratos c ON u.contrato_id = c.id
                WHERE regexp_replace(COALESCE(u.cnes, ''), '\\D', '', 'g') = %s
                ORDER BY u.id DESC
                LIMIT 1
            """, (digits,))
            return cur.fetchone()


def listar_metas(contrato_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM metas_contratuais WHERE contrato_id = %s ORDER BY id_meta", (contrato_id,))
            return cur.fetchall()


def listar_atividades(contrato_id: int, comp_id: int | None = None):
    with get_conn() as conn:
        with conn.cursor() as cur:
            if comp_id:
                cur.execute("""
                    SELECT a.*, u.nome_unidade, c.competencia_str
                    FROM atividades_saude a
                    LEFT JOIN unidades_saude u ON a.unidade_id = u.id
                    LEFT JOIN competencias c ON a.competencia_id = c.id
                    WHERE a.contrato_id = %s AND (a.competencia_id = %s OR a.competencia_id IS NULL)
                    ORDER BY a.data_realizacao DESC, a.id DESC
                """, (contrato_id, comp_id))
            else:
                cur.execute("""
                    SELECT a.*, u.nome_unidade, c.competencia_str
                    FROM atividades_saude a
                    LEFT JOIN unidades_saude u ON a.unidade_id = u.id
                    LEFT JOIN competencias c ON a.competencia_id = c.id
                    WHERE a.contrato_id = %s
                    ORDER BY a.data_realizacao DESC, a.id DESC
                """, (contrato_id,))
            return cur.fetchall()


def lancar_atividade(contrato_id: int, comp_id: int | None, dados: dict):
    repasse = float(dados.get("valor_repasse") or 0.0)
    pct_op = float(dados.get("percentual_operacionalizacao") or 0.0)
    custo = float(dados.get("custo_execucao") or 0.0)
    val_op = round(repasse * (pct_op / 100.0), 2)
    saldo = round(repasse - val_op - custo, 2)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO atividades_saude (
                    contrato_id, competencia_id, unidade_id, tipo_atividade, titulo, data_realizacao,
                    publico_atendido, valor_repasse, percentual_operacionalizacao, valor_operacionalizacao,
                    custo_execucao, saldo_atividade, descricao_detalhada
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                contrato_id,
                comp_id or None,
                dados.get("unidade_id") or None,
                dados.get("tipo_atividade", "Campanha"),
                dados.get("titulo", "").strip(),
                dados.get("data_realizacao", ""),
                int(dados.get("publico_atendido") or 0),
                repasse, pct_op, val_op, custo, saldo,
                dados.get("descricao_detalhada", "").strip(),
            ))
        conn.commit()


def atualizar_atividade(atividade_id: int, comp_id: int | None, dados: dict):
    repasse = float(dados.get("valor_repasse") or 0.0)
    pct_op = float(dados.get("percentual_operacionalizacao") or 0.0)
    custo = float(dados.get("custo_execucao") or 0.0)
    val_op = round(repasse * (pct_op / 100.0), 2)
    saldo = round(repasse - val_op - custo, 2)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE atividades_saude SET
                    competencia_id=%s, unidade_id=%s, tipo_atividade=%s, titulo=%s,
                    data_realizacao=%s, publico_atendido=%s, valor_repasse=%s,
                    percentual_operacionalizacao=%s, valor_operacionalizacao=%s,
                    custo_execucao=%s, saldo_atividade=%s, descricao_detalhada=%s
                WHERE id=%s
            """, (
                comp_id or None,
                dados.get("unidade_id") or None,
                dados.get("tipo_atividade", "Campanha"),
                dados.get("titulo", "").strip(),
                dados.get("data_realizacao", ""),
                int(dados.get("publico_atendido") or 0),
                repasse, pct_op, val_op, custo, saldo,
                dados.get("descricao_detalhada", "").strip(),
                atividade_id,
            ))
        conn.commit()


def excluir_atividade(atividade_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM atividades_saude WHERE id = %s", (atividade_id,))
        conn.commit()


def buscar_atividade_por_titulo(titulo: str):
    """Busca a atividade mais recente em qualquer contrato pelo título (case-insensitive)."""
    termo = (titulo or "").strip()
    if not termo:
        return None
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT a.*, c.titulo_contrato AS contrato_origem, u.nome_unidade, cp.competencia_str
                FROM atividades_saude a
                LEFT JOIN contratos c ON a.contrato_id = c.id
                LEFT JOIN unidades_saude u ON a.unidade_id = u.id
                LEFT JOIN competencias cp ON a.competencia_id = cp.id
                WHERE LOWER(TRIM(a.titulo)) = LOWER(%s)
                ORDER BY a.id DESC
                LIMIT 1
            """, (termo,))
            return cur.fetchone()



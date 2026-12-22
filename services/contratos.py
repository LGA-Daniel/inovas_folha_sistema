from database import get_conn

def listar_contratantes():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM contratantes ORDER BY nome")
            return cur.fetchall()


def obter_contratante(contratante_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM contratantes WHERE id = %s", (contratante_id,))
            return cur.fetchone()


def salvar_contratante(dados: dict, contratante_id: int | None = None) -> int:
    params = (
        dados.get("nome", "").strip(),
        dados.get("cnpj", "").strip(),
        dados.get("municipio", "").strip(),
        dados.get("uf", "PE").strip().upper(),
        dados.get("endereco", "").strip(),
        dados.get("responsavel_legal", "").strip(),
        dados.get("email", "").strip(),
        dados.get("telefone", "").strip(),
        dados.get("observacoes", "").strip(),
    )
    with get_conn() as conn:
        with conn.cursor() as cur:
            if contratante_id:
                cur.execute("""
                    UPDATE contratantes SET
                        nome=%s, cnpj=%s, municipio=%s, uf=%s, endereco=%s,
                        responsavel_legal=%s, email=%s, telefone=%s, observacoes=%s
                    WHERE id=%s
                """, (*params, contratante_id))
            else:
                cur.execute("""
                    INSERT INTO contratantes (
                        nome, cnpj, municipio, uf, endereco, responsavel_legal, email, telefone, observacoes
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, params)
                contratante_id = cur.fetchone()["id"]
        conn.commit()
    return contratante_id


def excluir_contratante(contratante_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM contratantes WHERE id = %s", (contratante_id,))
        conn.commit()


# --- 2. Contratos ---

def listar_contratos():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT c.*, ct.nome AS base_contratante_nome
                FROM contratos c
                LEFT JOIN contratantes ct ON c.contratante_id = ct.id
                ORDER BY
                    CASE c.status WHEN 'Ativo' THEN 0 WHEN 'Suspenso' THEN 1 ELSE 2 END,
                    c.titulo_contrato
            """)
            return cur.fetchall()


def obter_contrato(contrato_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM contratos WHERE id = %s", (contrato_id,))
            return cur.fetchone()


def salvar_contrato(dados: dict, contrato_id: int | None = None) -> int:
    params = (
        dados.get("contratante_id") or None,
        dados.get("titulo_contrato", "").strip(),
        dados.get("contratante_nome", "").strip(),
        dados.get("cnpj_contratante", "").strip(),
        dados.get("municipio", "").strip(),
        dados.get("uf", "PE").strip().upper(),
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
        dados.get("status", "Ativo"),
    )
    with get_conn() as conn:
        with conn.cursor() as cur:
            if contrato_id:
                cur.execute("""
                    UPDATE contratos SET
                        contratante_id=%s, titulo_contrato=%s, contratante_nome=%s, cnpj_contratante=%s,
                        municipio=%s, uf=%s, executora=%s, cnpj_executora=%s,
                        instrumento_contrato=%s, processo_licitatorio=%s, credenciamento=%s,
                        vigencia_inicio=%s, vigencia_fim=%s, valor_global=%s, percentual_operacionalizacao_padrao=%s,
                        conta_corrente=%s, conta_aplicacao=%s, responsavel_tecnico=%s, registro_profissional=%s,
                        status=%s
                    WHERE id=%s
                """, (*params, contrato_id))
            else:
                cur.execute("""
                    INSERT INTO contratos (
                        contratante_id, titulo_contrato, contratante_nome, cnpj_contratante,
                        municipio, uf, executora, cnpj_executora,
                        instrumento_contrato, processo_licitatorio, credenciamento,
                        vigencia_inicio, vigencia_fim, valor_global, percentual_operacionalizacao_padrao,
                        conta_corrente, conta_aplicacao, responsavel_tecnico, registro_profissional, status
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, params)
                contrato_id = cur.fetchone()["id"]
        conn.commit()
    return contrato_id


def excluir_contrato(contrato_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM contratos WHERE id = %s", (contrato_id,))
        conn.commit()



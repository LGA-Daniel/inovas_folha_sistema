from database import get_conn

def listar_competencias(contrato_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM competencias WHERE contrato_id = %s ORDER BY ano DESC, mes DESC",
                (contrato_id,),
            )
            return cur.fetchall()


def obter_competencia(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM competencias WHERE id = %s", (comp_id,))
            return cur.fetchone()


def salvar_competencia(contrato_id: int, ano: int, mes: int, dados: dict) -> tuple[int, bool]:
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
        dados.get("status_fechamento", "Aberta"),
        dados.get("observacoes_gerais", "").strip(),
    )
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM competencias WHERE contrato_id = %s AND ano = %s AND mes = %s",
                (contrato_id, ano, mes),
            )
            existing = cur.fetchone()
            if existing:
                comp_id = existing["id"]
                cur.execute("""
                    UPDATE competencias SET
                        valor_repasse_folha=%s, percentual_operacionalizacao=%s,
                        saldo_anterior_cc=%s, saldo_anterior_aplicacao=%s, rendimentos_aplicacao=%s,
                        tarifas_bancarias=%s, saldo_final_real_cc=%s, saldo_final_real_aplicacao=%s,
                        status_fechamento=%s, observacoes_gerais=%s
                    WHERE id=%s
                """, (*params, comp_id))
                atualizado = True
            else:
                cur.execute("""
                    INSERT INTO competencias (
                        contrato_id, ano, mes, competencia_str, valor_repasse_folha, percentual_operacionalizacao,
                        saldo_anterior_cc, saldo_anterior_aplicacao, rendimentos_aplicacao, tarifas_bancarias,
                        saldo_final_real_cc, saldo_final_real_aplicacao, status_fechamento, observacoes_gerais
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (contrato_id, ano, mes, comp_str, *params))
                comp_id = cur.fetchone()["id"]
                atualizado = False
        conn.commit()
    return comp_id, atualizado


def excluir_competencia(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM competencias WHERE id = %s", (comp_id,))
        conn.commit()


def reabrir_competencia(comp_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE competencias SET status_fechamento = 'Aberta' WHERE id = %s",
                (comp_id,),
            )
        conn.commit()



def competencia_esta_fechada(comp_id: int) -> bool:
    comp = obter_competencia(comp_id)
    return bool(comp and comp.get("status_fechamento") == "Fechada")



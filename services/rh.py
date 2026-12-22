from database import get_conn

def listar_profissionais(contrato_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.*, u.nome_unidade
                FROM profissionais p
                LEFT JOIN unidades_saude u ON p.unidade_id = u.id
                WHERE p.contrato_id = %s
                ORDER BY p.status_vinculo, p.nome_completo
            """, (contrato_id,))
            return cur.fetchall()


def buscar_profissional_por_documento(cpf_cnpj: str):
    """Busca o registro mais recente de profissional/prestador em qualquer contrato pelo CPF/CNPJ (apenas dígitos)."""
    digits = "".join(ch for ch in (cpf_cnpj or "") if ch.isdigit())
    if not digits:
        return None
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.*, c.titulo_contrato AS contrato_origem, u.nome_unidade
                FROM profissionais p
                LEFT JOIN contratos c ON p.contrato_id = c.id
                LEFT JOIN unidades_saude u ON p.unidade_id = u.id
                WHERE regexp_replace(COALESCE(p.cpf_cnpj, ''), '\\D', '', 'g') = %s
                ORDER BY p.id DESC
                LIMIT 1
            """, (digits,))
            return cur.fetchone()


def salvar_profissional(contrato_id: int, dados: dict, prof_id: int | None = None):
    vinc = dados.get("tipo_vinculo", "PF")
    pct_default = 11.0 if vinc == "PF" else 15.0
    pct_imp = float(dados.get("percentual_imposto") if dados.get("percentual_imposto") is not None else pct_default)
    params = (
        contrato_id,
        dados.get("unidade_id") or None,
        dados.get("nome_completo", "").strip(),
        dados.get("cpf_cnpj", "").strip(),
        dados.get("conselho_uf", "").strip(),
        dados.get("funcao", "").strip(),
        vinc,
        dados.get("tipo_contrato_trabalho", "CLT").strip(),
        dados.get("carga_horaria", "").strip(),
        dados.get("numero_contrato_trabalho", "").strip(),
        pct_imp,
        float(dados.get("salario_base_bruto") or 0.0),
        float(dados.get("valor_plantao_unitario") or 0.0),
        float(dados.get("complemento_piso_enfermagem") or 0.0),
        dados.get("data_admissao") or None,
        dados.get("data_fim_contrato") or None,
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
                        contrato_id=%s, unidade_id=%s, nome_completo=%s, cpf_cnpj=%s, conselho_uf=%s,
                        funcao=%s, tipo_vinculo=%s, tipo_contrato_trabalho=%s, carga_horaria=%s,
                        numero_contrato_trabalho=%s, percentual_imposto=%s, salario_base_bruto=%s,
                        valor_plantao_unitario=%s, complemento_piso_enfermagem=%s,
                        data_admissao=%s, data_fim_contrato=%s, custo_admissao=%s, obs_admissao=%s,
                        data_demissao=%s, custo_demissao=%s, motivo_demissao=%s, status_vinculo=%s
                    WHERE id=%s
                """, (*params, prof_id))
            else:
                cur.execute("""
                    INSERT INTO profissionais (
                        contrato_id, unidade_id, nome_completo, cpf_cnpj, conselho_uf,
                        funcao, tipo_vinculo, tipo_contrato_trabalho, carga_horaria,
                        numero_contrato_trabalho, percentual_imposto, salario_base_bruto,
                        valor_plantao_unitario, complemento_piso_enfermagem,
                        data_admissao, data_fim_contrato, custo_admissao, obs_admissao,
                        data_demissao, custo_demissao, motivo_demissao, status_vinculo
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, params)
        conn.commit()


def salvar_dados_pessoais_profissional(contrato_id: int, dados: dict, prof_id: int | None = None):
    """Salva apenas informações pessoais, profissionais e bancárias do cadastro."""
    vinc = dados.get("tipo_vinculo", "PF")
    with get_conn() as conn:
        with conn.cursor() as cur:
            if prof_id:
                cur.execute("""
                    UPDATE profissionais SET
                        nome_completo=%s, cpf_cnpj=%s, conselho_uf=%s,
                        telefone=%s, email=%s, endereco=%s, observacoes_pessoais=%s,
                        banco=%s, agencia=%s, conta=%s, tipo_conta=%s, chave_pix=%s,
                        tipo_vinculo=%s
                    WHERE id=%s
                """, (
                    dados.get("nome_completo", "").strip(),
                    dados.get("cpf_cnpj", "").strip(),
                    dados.get("conselho_uf", "").strip(),
                    dados.get("telefone", "").strip(),
                    dados.get("email", "").strip(),
                    dados.get("endereco", "").strip(),
                    dados.get("observacoes_pessoais", "").strip(),
                    dados.get("banco", "").strip(),
                    dados.get("agencia", "").strip(),
                    dados.get("conta", "").strip(),
                    dados.get("tipo_conta", "").strip(),
                    dados.get("chave_pix", "").strip(),
                    vinc,
                    prof_id,
                ))
            else:
                cur.execute("""
                    INSERT INTO profissionais (
                        contrato_id, nome_completo, cpf_cnpj, conselho_uf,
                        telefone, email, endereco, observacoes_pessoais,
                        banco, agencia, conta, tipo_conta, chave_pix,
                        funcao, tipo_vinculo, tipo_contrato_trabalho, percentual_imposto, status_vinculo
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NULL, %s, 'Ativo')
                """, (
                    contrato_id,
                    dados.get("nome_completo", "").strip(),
                    dados.get("cpf_cnpj", "").strip(),
                    dados.get("conselho_uf", "").strip(),
                    dados.get("telefone", "").strip(),
                    dados.get("email", "").strip(),
                    dados.get("endereco", "").strip(),
                    dados.get("observacoes_pessoais", "").strip(),
                    dados.get("banco", "").strip(),
                    dados.get("agencia", "").strip(),
                    dados.get("conta", "").strip(),
                    dados.get("tipo_conta", "").strip(),
                    dados.get("chave_pix", "").strip(),
                    "A definir",
                    vinc,
                    11.0 if vinc == "PF" else 15.0,
                ))
        conn.commit()


def salvar_vinculo_contratual(prof_id: int, dados: dict):
    """Atualiza dados de admissão e contrato de trabalho / prestação de serviços de um profissional."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE profissionais SET
                    unidade_id=%s, funcao=%s, tipo_contrato_trabalho=%s,
                    numero_contrato_trabalho=%s, carga_horaria=%s, percentual_imposto=%s,
                    salario_base_bruto=%s, valor_plantao_unitario=%s, complemento_piso_enfermagem=%s,
                    data_admissao=%s, data_fim_contrato=%s, custo_admissao=%s, obs_admissao=%s,
                    status_vinculo=%s
                WHERE id=%s
            """, (
                dados.get("unidade_id") or None,
                dados.get("funcao", "").strip(),
                dados.get("tipo_contrato_trabalho", "CLT").strip(),
                dados.get("numero_contrato_trabalho", "").strip(),
                dados.get("carga_horaria", "").strip(),
                float(dados.get("percentual_imposto") if dados.get("percentual_imposto") is not None else 11.0),
                float(dados.get("salario_base_bruto") or 0.0),
                float(dados.get("valor_plantao_unitario") or 0.0),
                float(dados.get("complemento_piso_enfermagem") or 0.0),
                dados.get("data_admissao") or None,
                dados.get("data_fim_contrato") or None,
                float(dados.get("custo_admissao") or 0.0),
                dados.get("obs_admissao", "").strip(),
                dados.get("status_vinculo", "Ativo"),
                prof_id,
            ))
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


def excluir_profissional(prof_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM profissionais WHERE id = %s", (prof_id,))
        conn.commit()



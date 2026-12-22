"""Popula cadastros PF (dados pessoais/bancários), contratos PF (RPA/Autônomo) e lançamentos na Folha PF."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import get_conn, init_db
from services.core import calcular_folha_contabil

# Prestadores PF (não CLT) para vincular em Contratos PF + Folha PF
PRESTADORES_PF = [
    ("Dr. Antônio Marcos Pereira", "512.345.678-01", "CRM-PE 24110", "(81) 99101-1001", "antonio.pereira@saude.local", "Banco do Brasil", "1234-5", "40101-2", "Corrente", "51234567801", "Médico Plantonista PF", "RPA / Autônomo", "Plantão 12h", 4800.00, 950.00),
    ("Fga. Cláudia Regina Santos", "523.456.789-02", "CRFa-4 11220", "(81) 99102-1002", "claudia.santos@saude.local", "Caixa Econômica", "0051", "50202-3", "Corrente", "claudia.santos@saude.local", "Fonoaudióloga", "Prestador PF (Não CLT)", "20h/sem", 3400.00, 0.00),
    ("Nut. Diego Henrique Melo", "534.567.890-03", "CRN-6 18330", "(87) 99103-1003", "diego.melo@saude.local", "Nubank", "0001", "60303-4", "Pagamento", "53456789003", "Nutricionista", "Credenciado PF", "16h/sem", 2900.00, 0.00),
]

# Pessoas Físicas cadastradas SEM contrato ainda (para simular contratação)
PF_SEM_CONTRATO = [
    ("Enf. Gabriela Nunes Lima", "545.678.901-04", "COREN-PE 610440", "(81) 99104-1004", "gabriela.lima@saude.local", "Itaú", "0412", "70404-5", "Corrente", "54567890104"),
    ("Fis. Mateus Oliveira Costa", "556.789.012-05", "CREFITO-1 19550", "(87) 99105-1005", "mateus.costa@saude.local", "Bradesco", "0318", "80505-6", "Corrente", "(87) 99105-1005"),
]


def seed_pf():
    init_db()
    criados_pf = 0
    criados_folha = 0

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, titulo_contrato FROM contratos ORDER BY id")
            contratos = cur.fetchall()

            for c in contratos:
                contrato_id = c["id"]
                cur.execute("SELECT id, nome_unidade FROM unidades_saude WHERE contrato_id = %s ORDER BY id LIMIT 1", (contrato_id,))
                unidade = cur.fetchone()
                unidade_id = unidade["id"] if unidade else None
                unidade_nome = unidade["nome_unidade"] if unidade else ""

                cur.execute(
                    "SELECT id, competencia_str, status_fechamento FROM competencias WHERE contrato_id = %s AND status_fechamento = 'Aberta' ORDER BY ano DESC, mes DESC LIMIT 1",
                    (contrato_id,),
                )
                comp_aberta = cur.fetchone()

                # 1. Prestadores PF com contrato PF (RPA / Não CLT / Credenciado PF)
                for idx, (
                    nome, cpf, conselho, tel, email, banco, ag, conta, t_conta, pix,
                    funcao, tipo_ct, carga, valor_base, valor_pl,
                ) in enumerate(PRESTADORES_PF, start=1):
                    # Gera CPF único por contrato mantendo legibilidade
                    cpf_unico = f"{cpf[:11]}{contrato_id:02d}"
                    cur.execute(
                        "SELECT id FROM profissionais WHERE contrato_id = %s AND cpf_cnpj = %s",
                        (contrato_id, cpf_unico),
                    )
                    row = cur.fetchone()
                    if row:
                        prof_id = row["id"]
                    else:
                        cur.execute(
                            """
                            INSERT INTO profissionais (
                                contrato_id, unidade_id, nome_completo, cpf_cnpj, conselho_uf,
                                telefone, email, endereco, observacoes_pessoais,
                                banco, agencia, conta, tipo_conta, chave_pix,
                                funcao, tipo_vinculo, tipo_contrato_trabalho, carga_horaria,
                                numero_contrato_trabalho, percentual_imposto, salario_base_bruto,
                                valor_plantao_unitario, complemento_piso_enfermagem,
                                data_admissao, custo_admissao, obs_admissao, status_vinculo
                            ) VALUES (
                                %s, %s, %s, %s, %s,
                                %s, %s, %s, %s,
                                %s, %s, %s, %s, %s,
                                %s, 'PF', %s, %s,
                                %s, 11.0, %s,
                                %s, 0.0,
                                '2026-09-01', 200.0, 'Seed PF (não CLT)', 'Ativo'
                            )
                            RETURNING id
                            """,
                            (
                                contrato_id, unidade_id, nome, cpf_unico, conselho,
                                tel, email, "Centro", "Cadastro PF gerado por seed.",
                                banco, ag, conta, t_conta, pix,
                                funcao, tipo_ct, carga,
                                f"CT-{contrato_id}-PF-{idx:02d}", valor_base,
                                valor_pl,
                            ),
                        )
                        prof_id = cur.fetchone()["id"]
                        criados_pf += 1

                    # Lançamento de exemplo na Folha PF (se houver competência aberta e ainda não lançado)
                    if comp_aberta:
                        cur.execute(
                            "SELECT id FROM folha_pagamentos WHERE competencia_id = %s AND profissional_id = %s AND tipo_folha = 'PF'",
                            (comp_aberta["id"], prof_id),
                        )
                        if not cur.fetchone():
                            calc = calcular_folha_contabil(
                                tipo_folha="PF",
                                bruto_base=valor_base,
                                qtd_plantoes=1.0 if valor_pl > 0 else 0.0,
                                val_unit_plantao=valor_pl,
                                outros_acr=0.0,
                                descontos_tributaveis=0.0,
                                outros_desc=0.0,
                                piso_enf=0.0,
                                regime_tributario=tipo_ct if tipo_ct == "RPA / Autônomo" else "Prestador PF (Não CLT)",
                                aliquota_iss=0.0,
                            )
                            cur.execute(
                                """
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
                                    'PF', 'PF', %s, %s, %s,
                                    %s, %s, %s, %s,
                                    0.0, 0.0, 0.0, 0.0,
                                    %s, %s, %s, %s, 0.0, %s,
                                    0.0, %s, 0.0, 0.0,
                                    %s, 'Bloco 03 - Ambulatório Especializado', 'Ambulatorial Especializado', %s,
                                    %s, '3.1.2.01 — Serviços de Terceiros PF (RPA)', %s, '',
                                    %s, %s, %s, %s,
                                    'Pendente', NULL, 'Lançamento PF simulado'
                                )
                                """,
                                (
                                    comp_aberta["id"], contrato_id, unidade_id, prof_id, funcao,
                                    valor_base, 1.0 if valor_pl > 0 else 0.0, valor_pl,
                                    calc["total_plantoes"], calc["bruto_tributavel"], calc["percentual_efetivo"], calc["valor_imposto"],
                                    calc["base_inss"], calc["inss_retido"], calc["base_irrf"], calc["irrf_retido"], calc["iss_retido"],
                                    calc["inss_patronal"],
                                    calc["valor_liquido"], tipo_ct,
                                    f"RPA-{comp_aberta['competencia_str']}-{idx:02d}", unidade_nome,
                                    banco, ag, conta, pix,
                                ),
                            )
                            criados_folha += 1

                # 2. Pessoas Físicas cadastradas SEM contrato ainda
                for nome, cpf, conselho, tel, email, banco, ag, conta, t_conta, pix in PF_SEM_CONTRATO:
                    cpf_unico = f"{cpf[:11]}{contrato_id:02d}"
                    cur.execute(
                        "SELECT id FROM profissionais WHERE contrato_id = %s AND cpf_cnpj = %s",
                        (contrato_id, cpf_unico),
                    )
                    if not cur.fetchone():
                        cur.execute(
                            """
                            INSERT INTO profissionais (
                                contrato_id, nome_completo, cpf_cnpj, conselho_uf,
                                telefone, email, endereco, observacoes_pessoais,
                                banco, agencia, conta, tipo_conta, chave_pix,
                                funcao, tipo_vinculo, tipo_contrato_trabalho, percentual_imposto, status_vinculo
                            ) VALUES (
                                %s, %s, %s, %s,
                                %s, %s, 'Centro', 'Cadastro PF sem contrato (disponível para contratação).',
                                %s, %s, %s, %s, %s,
                                'A definir', 'PF', NULL, 11.0, 'Ativo'
                            )
                            """,
                            (
                                contrato_id, nome, cpf_unico, conselho,
                                tel, email, banco, ag, conta, t_conta, pix,
                            ),
                        )
                        criados_pf += 1

        conn.commit()

    print(f"Seed PF concluída: {criados_pf} cadastros PF criados, {criados_folha} lançamentos na Folha PF criados.")


if __name__ == "__main__":
    seed_pf()

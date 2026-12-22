"""Popula a base PostgreSQL com 5 contratos fictícios completos para simulação de fluxos."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import get_conn, init_db


CONTRATANTES_SIMULACAO = [
    {
        "nome": "Fundo Municipal de Saúde de Caruaru/PE",
        "cnpj": "10.091.536/0001-13",
        "municipio": "Caruaru",
        "uf": "PE",
        "endereco": "Av. Vera Cruz, 654 — São Francisco, Caruaru/PE",
        "responsavel_legal": "Secretária Municipal de Saúde de Caruaru",
        "email": "fms@caruaru.pe.gov.br",
        "telefone": "(81) 3701-1100",
        "observacoes": "Contratante base com dois contratos ativos de gestão assistencial.",
    },
    {
        "nome": "Fundo Municipal de Saúde de Garanhuns/PE",
        "cnpj": "11.303.906/0001-00",
        "municipio": "Garanhuns",
        "uf": "PE",
        "endereco": "Rua Joaquim Távora, 305 — Heliópolis, Garanhuns/PE",
        "responsavel_legal": "Secretário Municipal de Saúde de Garanhuns",
        "email": "saude@garanhuns.pe.gov.br",
        "telefone": "(87) 3762-7000",
        "observacoes": "Rede hospitalar e atenção primária.",
    },
    {
        "nome": "Secretaria de Saúde de Petrolina/PE",
        "cnpj": "10.358.190/0001-77",
        "municipio": "Petrolina",
        "uf": "PE",
        "endereco": "Av. Fernando Góes, 537 — Centro, Petrolina/PE",
        "responsavel_legal": "Secretário de Saúde de Petrolina",
        "email": "gabinete.saude@petrolina.pe.gov.br",
        "telefone": "(87) 3862-9100",
        "observacoes": "Contrato regional do Sertão do São Francisco.",
    },
    {
        "nome": "Fundo Municipal de Saúde de Santa Cruz do Capibaribe/PE",
        "cnpj": "10.091.569/0001-63",
        "municipio": "Santa Cruz do Capibaribe",
        "uf": "PE",
        "endereco": "Av. Padre Zuzinha, 244 — Centro, Santa Cruz do Capibaribe/PE",
        "responsavel_legal": "Secretário Municipal de Saúde",
        "email": "fms@santacruzdocapibaribe.pe.gov.br",
        "telefone": "(81) 3731-1010",
        "observacoes": "Contrato temporariamente suspenso para aditivo.",
    },
]

CONTRATOS_SIMULACAO = [
    {
        "base_contratante": "Fundo Municipal de Saúde de Caruaru/PE",
        "titulo_contrato": "Contrato nº 021/2026 — Caruaru/PE",
        "contratante_nome": "Fundo Municipal de Saúde de Caruaru/PE",
        "cnpj_contratante": "10.091.536/0001-13",
        "municipio": "Caruaru",
        "uf": "PE",
        "instrumento_contrato": "Termo de Colaboração nº 021/2026",
        "processo_licitatorio": "Processo nº 045/2026",
        "credenciamento": "Credenciamento nº 012/2026",
        "vigencia_inicio": "2026-01-01",
        "vigencia_fim": "2026-12-31",
        "valor_global": 4800000.00,
        "pct_op": 10.0,
        "conta_corrente": "Banco do Brasil — Ag. 0241-0 / C/C 78.412-9",
        "conta_aplicacao": "Banco do Brasil — BB Rende Fácil 78.412-9",
        "responsavel_tecnico": "Dra. Helena Vasconcelos",
        "registro_profissional": "CRM-PE 17890",
        "status": "Ativo",
        "repasse_mensal": 165000.00,
        "unidades": [
            ("HMC", "Hospital Municipal de Caruaru", "Atenção Hospitalar", "2419801", "Maurício de Nassau", "Coord. Hospitalar"),
            ("UPA_CAR", "UPA 24h Rendeiras", "Urgência / Emergência", "7419802", "Rendeiras", "Coord. Urgência"),
            ("UBS_CAR1", "UBS Vassoural I", "APS / ESF", "2419803", "Vassoural", "Enf. Coord. APS"),
        ],
        "profs": [
            ("HMC", "Dr. Ricardo Almeida", "41.111.222/0001-10", "CRM-PE 16210", "Clínico Geral / Plantonista", "PJ", "PJ / Prestação de Serviços", "Plantão 24h", "CT-CAR-PJ-01", 15.0, 15500.00, 1300.00, 0.0, "2026-01-10", "2026-12-31", 400.0, "Ativo", None, 0.0, None),
            ("UPA_CAR", "Dra. Patrícia Nogueira", "41.222.333/0001-20", "CRM-PE 20115", "Pediatra", "PJ", "PJ / Prestação de Serviços", "24h/sem", "CT-CAR-PJ-02", 15.0, 13800.00, 1200.00, 0.0, "2026-01-15", "2026-12-31", 350.0, "Ativo", None, 0.0, None),
            ("HMC", "Enf. Beatriz Cavalcanti", "111.222.333-44", "COREN-PE 410222", "Enfermeira Coordenadora", "PF", "CLT", "40h/sem", "CT-CAR-CLT-01", 11.0, 4400.00, 380.00, 950.0, "2026-01-05", None, 520.0, "Ativo", None, 0.0, None),
            ("UBS_CAR1", "Téc. Enf. Lucas Ferreira", "222.333.444-55", "COREN-PE 812333", "Técnico de Enfermagem", "PF", "CLT", "40h/sem", "CT-CAR-CLT-02", 11.0, 2250.00, 210.00, 1225.0, "2026-02-01", None, 430.0, "Ativo", None, 0.0, None),
            ("UBS_CAR1", "Enf. Rafael Batista", "333.444.555-66", "COREN-PE 509111", "Enfermeiro ESF", "PF", "Temporário", "40h/sem", "CT-CAR-TMP-01", 11.0, 3900.00, 350.00, 950.0, "2026-01-10", "2026-07-31", 400.0, "Demitido", "2026-07-31", 3100.0, "Término de contrato temporário"),
        ],
    },
    {
        "base_contratante": "Fundo Municipal de Saúde de Caruaru/PE",
        "titulo_contrato": "Contrato nº 028/2026 — Caruaru/PE (Especialidades)",
        "contratante_nome": "SMS Caruaru — Fundo Municipal de Saúde (Unidade Gestora II)",
        "cnpj_contratante": "10.091.536/0002-96",
        "municipio": "Caruaru",
        "uf": "PE",
        "instrumento_contrato": "Contrato de Gestão nº 028/2026",
        "processo_licitatorio": "Processo nº 061/2026",
        "credenciamento": "Credenciamento nº 018/2026",
        "vigencia_inicio": "2026-03-01",
        "vigencia_fim": "2027-02-28",
        "valor_global": 1950000.00,
        "pct_op": 8.5,
        "conta_corrente": "Caixa Econômica — Ag. 0051 / C/C 109.840-5",
        "conta_aplicacao": "Caixa Econômica — CDB Liquidez 109.840-5",
        "responsavel_tecnico": "Dr. Eduardo Monteiro",
        "registro_profissional": "CRM-PE 19540",
        "status": "Ativo",
        "repasse_mensal": 88000.00,
        "unidades": [
            ("AME_CAR", "Ambulatório Médico de Especialidades", "Ambulatorial Especializada", "9011223", "Centro", "Coord. Ambulatorial"),
            ("CER_CAR", "Centro de Reabilitação Municipal", "Reabilitação", "9011224", "Salgado", "Coord. Reabilitação"),
        ],
        "profs": [
            ("AME_CAR", "Dr. Fernando Gusmão", "42.333.444/0001-30", "CRM-PE 22410", "Cardiologista", "PJ", "PJ / Prestação de Serviços", "20h/sem", "CT-CAR2-PJ-01", 15.0, 14500.00, 1050.00, 0.0, "2026-03-01", "2027-02-28", 350.0, "Ativo", None, 0.0, None),
            ("AME_CAR", "Dra. Camila Torres", "42.444.555/0001-40", "CRM-PE 23890", "Neurologista", "PJ", "Credenciado", "16h/sem", "CT-CAR2-PJ-02", 15.0, 13200.00, 1000.00, 0.0, "2026-03-10", "2027-02-28", 350.0, "Ativo", None, 0.0, None),
            ("CER_CAR", "Fis. Amanda Oliveira", "444.555.666-77", "CREFITO-1 14250", "Fisioterapeuta", "PF", "CLT", "30h/sem", "CT-CAR2-CLT-01", 11.0, 3600.00, 280.00, 0.0, "2026-03-05", None, 410.0, "Ativo", None, 0.0, None),
            ("CER_CAR", "Psi. Andréia Souza", "555.666.777-88", "CRP-02 18940", "Psicóloga", "PF", "RPA / Autônomo", "20h/sem", "CT-CAR2-RPA-01", 11.0, 3100.00, 250.00, 0.0, "2026-03-15", None, 200.0, "Afastado", None, 0.0, None),
        ],
    },
    {
        "base_contratante": "Fundo Municipal de Saúde de Garanhuns/PE",
        "titulo_contrato": "Contrato nº 035/2026 — Garanhuns/PE",
        "contratante_nome": "Fundo Municipal de Saúde de Garanhuns/PE",
        "cnpj_contratante": "11.303.906/0001-00",
        "municipio": "Garanhuns",
        "uf": "PE",
        "instrumento_contrato": "Termo de Parceria nº 035/2026",
        "processo_licitatorio": "Processo nº 074/2026",
        "credenciamento": "Credenciamento nº 021/2026",
        "vigencia_inicio": "2026-02-01",
        "vigencia_fim": "2027-01-31",
        "valor_global": 3200000.00,
        "pct_op": 10.0,
        "conta_corrente": "Banco do Brasil — Ag. 0275-5 / C/C 33.908-1",
        "conta_aplicacao": "Banco do Brasil — BB Rende Fácil 33.908-1",
        "responsavel_tecnico": "Dr. Gustavo Mendonça",
        "registro_profissional": "CRM-PE 18020",
        "status": "Ativo",
        "repasse_mensal": 120000.00,
        "unidades": [
            ("HRG", "Hospital Regional de Garanhuns (Apoio)", "Atenção Hospitalar", "2521001", "São José", "Coord. Cirúrgica"),
            ("POLI_GAR", "Policlínica Municipal de Garanhuns", "Ambulatorial Especializada", "2521002", "Heliópolis", "Coord. Policlínica"),
            ("ESF_GAR", "UBS Boa Vista", "APS / ESF", "2521003", "Boa Vista", "Enf. Coord. UBS"),
        ],
        "profs": [
            ("HRG", "Dr. Marcelo Vieira", "43.111.222/0001-50", "CRM-PE 17650", "Cirurgião Geral", "PJ", "PJ / Prestação de Serviços", "Plantão 24h", "CT-GAR-PJ-01", 15.0, 15000.00, 1250.00, 0.0, "2026-02-01", "2027-01-31", 400.0, "Ativo", None, 0.0, None),
            ("HRG", "Dra. Sofia Barros", "43.222.333/0001-60", "CRM-PE 20990", "Anestesista", "PJ", "PJ / Prestação de Serviços", "Plantão 24h", "CT-GAR-PJ-02", 15.0, 13600.00, 1150.00, 0.0, "2026-02-01", "2027-01-31", 350.0, "Ativo", None, 0.0, None),
            ("POLI_GAR", "Enf. Juliana Martins", "666.777.888-99", "COREN-PE 423100", "Enfermeira Assistencial", "PF", "CLT", "36h/sem", "CT-GAR-CLT-01", 11.0, 4100.00, 360.00, 950.0, "2026-02-10", None, 480.0, "Ativo", None, 0.0, None),
            ("ESF_GAR", "Téc. Enf. Pedro Henrique", "777.888.999-00", "COREN-PE 890123", "Técnico de Enfermagem", "PF", "CLT", "40h/sem", "CT-GAR-CLT-02", 11.0, 2200.00, 200.00, 1225.0, "2026-02-15", None, 420.0, "Ativo", None, 0.0, None),
        ],
    },
    {
        "base_contratante": "Secretaria de Saúde de Petrolina/PE",
        "titulo_contrato": "Contrato nº 042/2026 — Petrolina/PE",
        "contratante_nome": "Secretaria de Saúde de Petrolina/PE",
        "cnpj_contratante": "10.358.190/0001-77",
        "municipio": "Petrolina",
        "uf": "PE",
        "instrumento_contrato": "Contrato de Gestão nº 042/2026",
        "processo_licitatorio": "Processo nº 098/2026",
        "credenciamento": "Credenciamento nº 030/2026",
        "vigencia_inicio": "2026-01-01",
        "vigencia_fim": "2026-12-31",
        "valor_global": 5400000.00,
        "pct_op": 9.0,
        "conta_corrente": "Banco do Nordeste — Ag. 0060 / C/C 19.220-4",
        "conta_aplicacao": "Banco do Nordeste — BNB Invest 19.220-4",
        "responsavel_tecnico": "Dra. Renata Lacerda",
        "registro_profissional": "CRM-PE 16840",
        "status": "Ativo",
        "repasse_mensal": 210000.00,
        "unidades": [
            ("HOSP_PET", "Hospital Municipal Dr. Trajano", "Atenção Hospitalar", "2604501", "Centro", "Coord. Geral"),
            ("MAT_PET", "Maternidade Municipal de Petrolina", "Obstetrícia / Neonatal", "2604502", "Vila Eduardo", "Coord. Obstétrica"),
            ("DIAG_PET", "Centro de Diagnóstico por Imagem", "Apoio Diagnóstico", "2604503", "Areia Branca", "Coord. Imagem"),
        ],
        "profs": [
            ("MAT_PET", "Dra. Larissa Coelho", "44.111.222/0001-70", "CRM-PE 21450", "Obstetra", "PJ", "PJ / Prestação de Serviços", "Plantão 24h", "CT-PET-PJ-01", 15.0, 16500.00, 1350.00, 0.0, "2026-01-02", "2026-12-31", 400.0, "Ativo", None, 0.0, None),
            ("DIAG_PET", "Dr. Tiago Andrade", "44.222.333/0001-80", "CRM-PE 22900", "Radiologista", "PJ", "Credenciado", "20h/sem", "CT-PET-PJ-02", 15.0, 14800.00, 1100.00, 0.0, "2026-01-10", "2026-12-31", 350.0, "Ativo", None, 0.0, None),
            ("HOSP_PET", "Enf. Mariana Freitas", "888.999.000-11", "COREN-PE 439800", "Enfermeira Obstetra", "PF", "CLT", "36h/sem", "CT-PET-CLT-01", 11.0, 4600.00, 390.00, 950.0, "2026-01-05", None, 500.0, "Ativo", None, 0.0, None),
            ("HOSP_PET", "Téc. Enf. Rodrigo Campos", "999.000.111-22", "COREN-PE 876543", "Técnico de Enfermagem", "PF", "CLT", "40h/sem", "CT-PET-CLT-02", 11.0, 2300.00, 215.00, 1225.0, "2026-01-08", None, 430.0, "Ativo", None, 0.0, None),
            ("MAT_PET", "Téc. Enf. Daniela Pires", "101.202.303-44", "COREN-PE 865432", "Técnica de Enfermagem", "PF", "CLT", "40h/sem", "CT-PET-CLT-03", 11.0, 2300.00, 215.00, 1225.0, "2026-01-08", None, 430.0, "Demitido", "2026-06-30", 2950.0, "Pedido de demissão"),
        ],
    },
    {
        "base_contratante": "Fundo Municipal de Saúde de Santa Cruz do Capibaribe/PE",
        "titulo_contrato": "Contrato nº 019/2026 — Santa Cruz do Capibaribe/PE",
        "contratante_nome": "Fundo Municipal de Saúde de Santa Cruz do Capibaribe/PE",
        "cnpj_contratante": "10.091.569/0001-63",
        "municipio": "Santa Cruz do Capibaribe",
        "uf": "PE",
        "instrumento_contrato": "Termo de Colaboração nº 019/2026",
        "processo_licitatorio": "Processo nº 029/2026",
        "credenciamento": "Credenciamento nº 009/2026",
        "vigencia_inicio": "2026-01-01",
        "vigencia_fim": "2026-12-31",
        "valor_global": 1600000.00,
        "pct_op": 11.0,
        "conta_corrente": "Banco do Brasil — Ag. 1425-7 / C/C 52.104-8",
        "conta_aplicacao": "Banco do Brasil — BB Rende Fácil 52.104-8",
        "responsavel_tecnico": "Dr. Vinícius Moraes",
        "registro_profissional": "CRM-PE 20330",
        "status": "Suspenso",
        "repasse_mensal": 65000.00,
        "unidades": [
            ("HM_SCC", "Hospital Municipal Raymundo Francelino", "Atenção Hospitalar", "2635101", "São Cristóvão", "Coord. Hospitalar"),
            ("AME_SCC", "AME Santa Cruz", "Ambulatorial Especializada", "2635102", "Centro", "Coord. Ambulatorial"),
        ],
        "profs": [
            ("HM_SCC", "Dr. Henrique Duarte", "45.111.222/0001-90", "CRM-PE 19880", "Ortopedista", "PJ", "PJ / Prestação de Serviços", "Plantão 12h", "CT-SCC-PJ-01", 15.0, 12000.00, 1000.00, 0.0, "2026-01-12", "2026-12-31", 320.0, "Ativo", None, 0.0, None),
            ("AME_SCC", "Enf. Priscila Tavares", "202.303.404-55", "COREN-PE 455888", "Enfermeira Plantonista", "PF", "CLT", "36h/sem", "CT-SCC-CLT-01", 11.0, 3900.00, 340.00, 950.0, "2026-01-15", None, 460.0, "Ativo", None, 0.0, None),
            ("AME_SCC", "Téc. Enf. Fábio Ribeiro", "303.404.505-66", "COREN-PE 877111", "Técnico de Enfermagem", "PF", "CLT", "40h/sem", "CT-SCC-CLT-02", 11.0, 2150.00, 195.00, 1225.0, "2026-01-20", None, 420.0, "Ativo", None, 0.0, None),
        ],
    },
]


def seed_simulacao():
    init_db()
    criados = 0
    pulados = 0

    with get_conn() as conn:
        with conn.cursor() as cur:
            # 1. Contratantes
            ct_ids = {}
            for ct in CONTRATANTES_SIMULACAO:
                cur.execute("SELECT id FROM contratantes WHERE nome = %s", (ct["nome"],))
                row = cur.fetchone()
                if row:
                    ct_ids[ct["nome"]] = row["id"]
                else:
                    cur.execute(
                        """
                        INSERT INTO contratantes (
                            nome, cnpj, municipio, uf, endereco, responsavel_legal, email, telefone, observacoes
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                        """,
                        (
                            ct["nome"], ct["cnpj"], ct["municipio"], ct["uf"],
                            ct["endereco"], ct["responsavel_legal"], ct["email"],
                            ct["telefone"], ct["observacoes"],
                        ),
                    )
                    ct_ids[ct["nome"]] = cur.fetchone()["id"]

            # 2. Contratos e toda a estrutura operacional/financeira
            for c in CONTRATOS_SIMULACAO:
                cur.execute("SELECT id FROM contratos WHERE titulo_contrato = %s", (c["titulo_contrato"],))
                if cur.fetchone():
                    pulados += 1
                    continue

                cur.execute(
                    """
                    INSERT INTO contratos (
                        contratante_id, titulo_contrato, contratante_nome, cnpj_contratante,
                        municipio, uf, executora, cnpj_executora, instrumento_contrato,
                        processo_licitatorio, credenciamento, vigencia_inicio, vigencia_fim,
                        valor_global, percentual_operacionalizacao_padrao, conta_corrente,
                        conta_aplicacao, responsavel_tecnico, registro_profissional, status
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s,
                        'INOVAS PE - Instituto de Inovação e Assistência em Saúde de Pernambuco',
                        '05.391.279/0001-03', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                    )
                    RETURNING id
                    """,
                    (
                        ct_ids[c["base_contratante"]],
                        c["titulo_contrato"],
                        c["contratante_nome"],
                        c["cnpj_contratante"],
                        c["municipio"],
                        c["uf"],
                        c["instrumento_contrato"],
                        c["processo_licitatorio"],
                        c["credenciamento"],
                        c["vigencia_inicio"],
                        c["vigencia_fim"],
                        c["valor_global"],
                        c["pct_op"],
                        c["conta_corrente"],
                        c["conta_aplicacao"],
                        c["responsavel_tecnico"],
                        c["registro_profissional"],
                        c["status"],
                    ),
                )
                contrato_id = cur.fetchone()["id"]

                # Unidades assistenciais (locais de trabalho)
                u_ids = {}
                for cod, nome_u, nivel, cnes, end, resp in c["unidades"]:
                    cur.execute(
                        """
                        INSERT INTO unidades_saude (
                            contrato_id, cod_unidade, nome_unidade, nivel_atencao, cnes, endereco_bairro, responsavel_local
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                        """,
                        (contrato_id, cod, nome_u, nivel, cnes, end, resp),
                    )
                    u_ids[cod] = cur.fetchone()["id"]

                # Metas contratuais
                metas = [
                    ("META_01", "Consultas Especializadas", "Especialidades Médicas", "Atos Consolidados", 450, "Comparar com Meta", "Cláusula Contratual"),
                    ("META_02", "Atenção Hospitalar / Plantões", "Equipe Médica e Enfermagem", "Atos Consolidados", 120, "Comparar com Meta", "Escala Assistencial"),
                    ("META_03", "Atenção Primária (ESF)", "Médico / Enfermeiro ESF", "Atos Consolidados", 0, "Demanda Aberta / Regulação", "Produção APS"),
                ]
                for m in metas:
                    cur.execute(
                        """
                        INSERT INTO metas_contratuais (
                            contrato_id, id_meta, frente_assistencial, categoria_profissional,
                            tipo_metrica, meta_mensal, regra_comparacao, base_legal
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (contrato_id, *m),
                    )

                # Profissionais PF e Prestadores PJ
                p_records = []
                for (
                    u_cod, nome_p, doc_p, cons, func, vinc, tipo_ct, carga, num_ct,
                    pct_imp, sal_base, val_pl, piso, dt_adm, dt_fim_ct, custo_adm,
                    status_v, dt_dem, custo_dem, motivo_dem,
                ) in c["profs"]:
                    cur.execute(
                        """
                        INSERT INTO profissionais (
                            contrato_id, unidade_id, nome_completo, cpf_cnpj, conselho_uf, funcao,
                            tipo_vinculo, tipo_contrato_trabalho, carga_horaria, numero_contrato_trabalho,
                            percentual_imposto, salario_base_bruto, valor_plantao_unitario,
                            complemento_piso_enfermagem, data_admissao, data_fim_contrato,
                            custo_admissao, obs_admissao, data_demissao, custo_demissao,
                            motivo_demissao, status_vinculo
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                        )
                        RETURNING id
                        """,
                        (
                            contrato_id, u_ids[u_cod], nome_p, doc_p, cons, func,
                            vinc, tipo_ct, carga, num_ct, pct_imp, sal_base, val_pl,
                            piso, dt_adm, dt_fim_ct, custo_adm, f"Admissão simulada — {tipo_ct}",
                            dt_dem, custo_dem, motivo_dem, status_v,
                        ),
                    )
                    p_records.append({
                        "id": cur.fetchone()["id"],
                        "uid": u_ids[u_cod],
                        "func": func,
                        "vinc": vinc,
                        "pct_imp": pct_imp,
                        "sal_base": sal_base,
                        "val_pl": val_pl,
                        "piso": piso,
                        "status": status_v,
                    })

                # Duas competências (2026-08 fechada e 2026-09 aberta)
                comp_ids = {}
                repasse = c["repasse_mensal"]
                pct_op = c["pct_op"]
                for ano, mes, status_f in [(2026, 8, "Fechada"), (2026, 9, "Aberta")]:
                    comp_str = f"{ano:04d}-{mes:02d}"
                    s_ant_cc = 15000.0 if mes == 8 else 18400.0
                    s_ant_ap = 40000.0 if mes == 8 else 46200.0
                    rend = 310.50 if mes == 8 else 365.80
                    tar = 45.00
                    tx_op = round(repasse * (pct_op / 100.0), 2)
                    custo_oper = 5200.0
                    s_calc = round(s_ant_cc + s_ant_ap + repasse + rend - tx_op - custo_oper - tar, 2)
                    s_real_cc = round(s_calc * 0.35, 2)
                    s_real_ap = round(s_calc - s_real_cc, 2)
                    cur.execute(
                        """
                        INSERT INTO competencias (
                            contrato_id, ano, mes, competencia_str, valor_repasse_folha,
                            percentual_operacionalizacao, saldo_anterior_cc, saldo_anterior_aplicacao,
                            rendimentos_aplicacao, tarifas_bancarias, saldo_final_real_cc,
                            saldo_final_real_aplicacao, status_fechamento, observacoes_gerais
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                        """,
                        (
                            contrato_id, ano, mes, comp_str, repasse, pct_op,
                            s_ant_cc, s_ant_ap, rend, tar, s_real_cc, s_real_ap,
                            status_f, f"Competência simulada ({status_f.lower()}) para {c['municipio']}/{c['uf']}.",
                        ),
                    )
                    comp_id = cur.fetchone()["id"]
                    comp_ids[comp_str] = comp_id

                    # Folha de pagamento para profissionais ativos
                    ativos = [p for p in p_records if p["status"] == "Ativo"]
                    total_imp_folha = 0.0
                    for idx, pr in enumerate(ativos):
                        qtd_p = 2 if idx % 2 == 0 else 1
                        tot_p = round(qtd_p * pr["val_pl"], 2)
                        bruto_trib = round(pr["sal_base"] + tot_p, 2)
                        val_imp = round(bruto_trib * (pr["pct_imp"] / 100.0), 2)
                        total_imp_folha += val_imp
                        liq = round((bruto_trib - val_imp) + pr["piso"], 2)
                        bloco = "Bloco 01 - Atenção Hospitalar" if pr["vinc"] == "PJ" else "Bloco 02 - Atenção Primária (ESF)"
                        tipo_ent = "Plantonista / Cirúrgico" if pr["vinc"] == "PJ" else "Enfermagem / Piso"
                        cur.execute(
                            """
                            INSERT INTO folha_pagamentos (
                                competencia_id, contrato_id, unidade_id, profissional_id, funcao_snapshot,
                                tipo_vinculo, valor_bruto_base, qtd_plantoes_extras, valor_unitario_plantao,
                                valor_total_plantoes, valor_bruto_tributavel, percentual_imposto, valor_imposto,
                                complemento_piso_enfermagem, valor_liquido, bloco_relatorio, tipo_entrada, status_pagamento
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """,
                            (
                                comp_id, contrato_id, pr["uid"], pr["id"], pr["func"],
                                pr["vinc"], pr["sal_base"], qtd_p, pr["val_pl"], tot_p,
                                bruto_trib, pr["pct_imp"], val_imp, pr["piso"], liq,
                                bloco, tipo_ent, "Pago" if status_f == "Fechada" else "Pendente",
                            ),
                        )

                    # Movimentações financeiras
                    movs = [
                        (f"{comp_str}-05", "Entrada", "Repasses Contratuais", "Repasse Mensal Folha", c["contratante_nome"], c["cnpj_contratante"], f"OB-{ano}/{mes:02d}{contrato_id}", repasse, 0.0, repasse),
                        (f"{comp_str}-10", "Saida", "Taxa de Operacionalização", f"Taxa Administrativa ({pct_op}%)", "INOVAS PE", "05.391.279/0001-03", f"REC-{mes:02d}/{ano}", tx_op, 0.0, tx_op),
                        (f"{comp_str}-15", "Saida", "Recolhimento de Impostos", "INSS / ISS / IRRF Retidos na Fonte", "Receita Federal / Município", "00.394.460/0058-87", f"GUIA-{mes:02d}/{ano}", round(total_imp_folha, 2), 0.0, round(total_imp_folha, 2)),
                        (f"{comp_str}-20", "Saida", "Custos Operacionais", "Serviços de Apoio e Auditoria", "Apoio Saúde Nordeste Ltda", "33.444.555/0001-99", f"NFS-e {2000 + contrato_id * 10 + mes}", custo_oper, 0.0, custo_oper),
                    ]
                    for m in movs:
                        cur.execute(
                            """
                            INSERT INTO movimentacoes_financeiras (
                                competencia_id, contrato_id, data_mov, tipo_mov, categoria_bloco, rubrica,
                                favorecido_fornecedor, cpf_cnpj, num_documento_nf, valor_bruto,
                                valor_imposto_retido, valor_liquido
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """,
                            (comp_id, contrato_id, *m),
                        )

                    # Produção assistencial
                    first_u = c["unidades"][0][0]
                    first_p = p_records[0]["id"]
                    cur.execute(
                        """
                        INSERT INTO producao_assistencial (
                            competencia_id, contrato_id, unidade_id, profissional_id, frente_meta,
                            codigo_sigtap, descricao_procedimento, qtd_participacoes, fator_ato_unico,
                            qtd_atos_consolidados, doc_origem, obs_auditoria
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            comp_id, contrato_id, u_ids[first_u], first_p,
                            "Consultas Especializadas", "03.01.01.007-2",
                            "Consulta médica em atenção especializada", 180 + mes * 5, 1.0,
                            180 + mes * 5, "BDP", "Produção simulada para auditoria",
                        ),
                    )

                    # Visita técnica
                    cur.execute(
                        """
                        INSERT INTO visitas_pendencias (
                            competencia_id, contrato_id, registro_tipo, unidade_nome, data_registro,
                            equipe_ou_responsavel, descricao, nao_conformidade_ou_doc,
                            providencia_encaminhamento, ref_fotos_ou_prazo, status
                        ) VALUES (%s, %s, 'Visita', %s, %s, %s, %s, 'Nenhuma', %s, %s, 'Conferido')
                        """,
                        (
                            comp_id, contrato_id, c["unidades"][0][1], f"{comp_str}-12",
                            c["responsavel_tecnico"],
                            f"Acompanhamento regular da escala e registros assistenciais em {c['municipio']}/{c['uf']}.",
                            "Manter fluxo de conferência mensal",
                            f"FOTO_{mes:02d}_01 a FOTO_{mes:02d}_03",
                        ),
                    )

                # Atividades de saúde (1 vinculada à competência 2026-09 e 1 geral do contrato)
                first_uid = u_ids[c["unidades"][0][0]]
                cur.execute(
                    """
                    INSERT INTO atividades_saude (
                        contrato_id, competencia_id, unidade_id, tipo_atividade, titulo, data_realizacao,
                        publico_atendido, valor_repasse, percentual_operacionalizacao,
                        valor_operacionalizacao, custo_execucao, saldo_atividade, descricao_detalhada
                    ) VALUES (%s, %s, %s, 'Campanha', %s, '2026-09-18', 210, 12000.00, %s, %s, 9400.00, %s, %s)
                    """,
                    (
                        contrato_id, comp_ids["2026-09"], first_uid,
                        f"Campanha de Prevenção e Acolhimento — {c['municipio']}",
                        pct_op, round(12000.0 * pct_op / 100.0, 2),
                        round(12000.0 - round(12000.0 * pct_op / 100.0, 2) - 9400.0, 2),
                        "Ação intensiva de prevenção, triagem e orientação à população.",
                    ),
                )
                cur.execute(
                    """
                    INSERT INTO atividades_saude (
                        contrato_id, competencia_id, unidade_id, tipo_atividade, titulo, data_realizacao,
                        publico_atendido, valor_repasse, percentual_operacionalizacao,
                        valor_operacionalizacao, custo_execucao, saldo_atividade, descricao_detalhada
                    ) VALUES (%s, NULL, %s, 'Mutirão', %s, '2026-10-15', 320, 18000.00, %s, %s, 14500.00, %s, %s)
                    """,
                    (
                        contrato_id, first_uid,
                        f"Mutirão Anual de Saúde Especializada — {c['municipio']}",
                        pct_op, round(18000.0 * pct_op / 100.0, 2),
                        round(18000.0 - round(18000.0 * pct_op / 100.0, 2) - 14500.0, 2),
                        "Atividade geral do contrato sem vínculo a competência específica.",
                    ),
                )

                criados += 1

        conn.commit()

    print(f"Simulação concluída: {criados} contratos criados, {pulados} já existentes.")


if __name__ == "__main__":
    seed_simulacao()

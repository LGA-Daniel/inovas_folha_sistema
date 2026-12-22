import os
from contextlib import contextmanager
from decimal import Decimal
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

_pool: ConnectionPool | None = None


def _float_dict_row(cursor):
    make_row = dict_row(cursor)

    def _row(values):
        row = make_row(values)
        if row is None:
            return None
        return {k: (float(v) if isinstance(v, Decimal) else v) for k, v in row.items()}

    return _row


def get_database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if url:
        return url
    host = os.environ.get("POSTGRES_HOST", "localhost")
    port = os.environ.get("POSTGRES_PORT", "5432")
    db = os.environ.get("POSTGRES_DB", "inovas_folha")
    user = os.environ.get("POSTGRES_USER", "inovas")
    password = os.environ.get("POSTGRES_PASSWORD", "inovas_secret_2026")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


def get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=get_database_url(),
            min_size=1,
            max_size=10,
            kwargs={"row_factory": _float_dict_row},
            open=True,
        )
    return _pool


@contextmanager
def get_conn():
    """Fornece uma conexão do pool PostgreSQL com commit/rollback automático."""
    pool = get_pool()
    with pool.connection() as conn:
        yield conn


def _table_exists(cur, table_name: str) -> bool:
    cur.execute(
        "SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = %s) AS ex",
        (table_name,),
    )
    return bool(cur.fetchone()["ex"])


def _column_exists(cur, table_name: str, column_name: str) -> bool:
    cur.execute(
        """
        SELECT EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s AND column_name = %s
        ) AS ex
        """,
        (table_name, column_name),
    )
    return bool(cur.fetchone()["ex"])


def _migrate_legacy_schema(cur):
    """Migra bases legadas baseadas em municipios/municipio_id para contratantes/contratos/contrato_id."""
    if _table_exists(cur, "municipios"):
        cur.execute("SELECT COUNT(*) AS total FROM contratos")
        contratos_count = cur.fetchone()["total"]
        if contratos_count == 0:
            cur.execute("SELECT * FROM municipios ORDER BY id")
            for m in cur.fetchall():
                nome_cont = m.get("contratante") or f"Prefeitura / Fundo Municipal de {m['nome']}"
                cur.execute(
                    """
                    INSERT INTO contratantes (nome, cnpj, municipio, uf)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id
                    """,
                    (nome_cont, m.get("cnpj_contratante") or "", m["nome"], m.get("uf") or "PE"),
                )
                contratante_id = cur.fetchone()["id"]
                titulo = m.get("instrumento_contrato") or f"Contrato {m['nome']}/{m.get('uf') or 'PE'}"
                cur.execute(
                    """
                    INSERT INTO contratos (
                        id, contratante_id, titulo_contrato, contratante_nome, cnpj_contratante,
                        municipio, uf, executora, cnpj_executora, instrumento_contrato,
                        processo_licitatorio, credenciamento, vigencia_inicio, vigencia_fim,
                        valor_global, percentual_operacionalizacao_padrao, conta_corrente,
                        conta_aplicacao, responsavel_tecnico, registro_profissional, status
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Ativo')
                    """,
                    (
                        m["id"],
                        contratante_id,
                        titulo,
                        nome_cont,
                        m.get("cnpj_contratante") or "",
                        m["nome"],
                        m.get("uf") or "PE",
                        m.get("executora") or "INOVAS PE - Instituto de Inovação e Assistência em Saúde de Pernambuco",
                        m.get("cnpj_executora") or "05.391.279/0001-03",
                        m.get("instrumento_contrato") or "",
                        m.get("processo_licitatorio") or "",
                        m.get("credenciamento") or "",
                        m.get("vigencia_inicio") or "",
                        m.get("vigencia_fim") or "",
                        float(m.get("valor_global") or 0.0),
                        float(m.get("percentual_operacionalizacao_padrao") or 0.0),
                        m.get("conta_corrente") or "",
                        m.get("conta_aplicacao") or "",
                        m.get("responsavel_tecnico") or "",
                        m.get("registro_profissional") or "",
                    ),
                )
            cur.execute("SELECT setval(pg_get_serial_sequence('contratos', 'id'), COALESCE((SELECT MAX(id) FROM contratos), 1))")

    child_tables = [
        "unidades_saude",
        "metas_contratuais",
        "profissionais",
        "competencias",
        "folha_pagamentos",
        "movimentacoes_financeiras",
        "atividades_saude",
        "producao_assistencial",
        "visitas_pendencias",
    ]
    for tbl in child_tables:
        if not _table_exists(cur, tbl):
            continue
        if not _column_exists(cur, tbl, "contrato_id"):
            cur.execute(f"ALTER TABLE {tbl} ADD COLUMN contrato_id INTEGER REFERENCES contratos(id) ON DELETE CASCADE")
        if _column_exists(cur, tbl, "municipio_id"):
            cur.execute(f"UPDATE {tbl} SET contrato_id = municipio_id WHERE contrato_id IS NULL")
            cur.execute(f"ALTER TABLE {tbl} ALTER COLUMN municipio_id DROP NOT NULL")

    if _table_exists(cur, "competencias"):
        cur.execute("ALTER TABLE competencias DROP CONSTRAINT IF EXISTS competencias_municipio_id_ano_mes_key")
        cur.execute("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint WHERE conname = 'competencias_contrato_id_ano_mes_key'
                ) THEN
                    ALTER TABLE competencias ADD CONSTRAINT competencias_contrato_id_ano_mes_key UNIQUE (contrato_id, ano, mes);
                END IF;
            END $$;
        """)

    if _table_exists(cur, "atividades_saude"):
        cur.execute("ALTER TABLE atividades_saude ALTER COLUMN competencia_id DROP NOT NULL")

    if _table_exists(cur, "movimentacoes_financeiras"):
        cur.execute("ALTER TABLE movimentacoes_financeiras ADD COLUMN IF NOT EXISTS origem_ref TEXT")
        cur.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_mov_origem_ref_unique
            ON movimentacoes_financeiras (origem_ref)
            WHERE origem_ref IS NOT NULL AND origem_ref <> ''
        """)

    if _table_exists(cur, "folha_pagamentos"):
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS tipo_folha TEXT")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS descontos_tributaveis NUMERIC(14, 2) DEFAULT 0.0")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS base_inss NUMERIC(14, 2) DEFAULT 0.0")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS inss_retido NUMERIC(14, 2) DEFAULT 0.0")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS base_irrf NUMERIC(14, 2) DEFAULT 0.0")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS irrf_retido NUMERIC(14, 2) DEFAULT 0.0")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS csrf_retido NUMERIC(14, 2) DEFAULT 0.0")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS iss_retido NUMERIC(14, 2) DEFAULT 0.0")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS fgts_patronal NUMERIC(14, 2) DEFAULT 0.0")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS inss_patronal NUMERIC(14, 2) DEFAULT 0.0")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS provisao_ferias NUMERIC(14, 2) DEFAULT 0.0")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS provisao_13 NUMERIC(14, 2) DEFAULT 0.0")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS regime_tributario TEXT")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS num_documento TEXT")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS conta_contabil TEXT")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS centro_custo TEXT")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS comprovante_ref TEXT")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS banco_snapshot TEXT")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS agencia_snapshot TEXT")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS conta_snapshot TEXT")
        cur.execute("ALTER TABLE folha_pagamentos ADD COLUMN IF NOT EXISTS chave_pix_snapshot TEXT")
        cur.execute("""
            UPDATE folha_pagamentos f
            SET tipo_folha = CASE
                WHEN f.tipo_vinculo = 'PJ' THEN 'PJ'
                WHEN p.tipo_contrato_trabalho IN ('RPA / Autônomo', 'Prestador PF (Não CLT)', 'Credenciado PF') THEN 'PF'
                ELSE 'CLT'
            END
            FROM profissionais p
            WHERE f.profissional_id = p.id AND f.tipo_folha IS NULL
        """)
        cur.execute("UPDATE folha_pagamentos SET tipo_folha = CASE WHEN tipo_vinculo = 'PJ' THEN 'PJ' ELSE 'CLT' END WHERE tipo_folha IS NULL")

    if _table_exists(cur, "profissionais"):
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS tipo_contrato_trabalho TEXT DEFAULT 'CLT'")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS carga_horaria TEXT")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS numero_contrato_trabalho TEXT")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS data_fim_contrato TEXT")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS telefone TEXT")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS email TEXT")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS endereco TEXT")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS observacoes_pessoais TEXT")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS banco TEXT")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS agencia TEXT")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS conta TEXT")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS tipo_conta TEXT")
        cur.execute("ALTER TABLE profissionais ADD COLUMN IF NOT EXISTS chave_pix TEXT")


def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            # 1 - Cadastro de Contratantes
            cur.execute("""
            CREATE TABLE IF NOT EXISTS contratantes (
                id SERIAL PRIMARY KEY,
                nome TEXT NOT NULL,
                cnpj TEXT,
                municipio TEXT NOT NULL,
                uf TEXT NOT NULL DEFAULT 'PE',
                endereco TEXT,
                responsavel_legal TEXT,
                email TEXT,
                telefone TEXT,
                observacoes TEXT,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            # 2 - Contratos (cada contratante pode ter vários contratos e alterar seus dados por contrato)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS contratos (
                id SERIAL PRIMARY KEY,
                contratante_id INTEGER REFERENCES contratantes(id) ON DELETE SET NULL,
                titulo_contrato TEXT NOT NULL,
                contratante_nome TEXT NOT NULL,
                cnpj_contratante TEXT,
                municipio TEXT NOT NULL,
                uf TEXT NOT NULL DEFAULT 'PE',
                executora TEXT DEFAULT 'INOVAS PE - Instituto de Inovação e Assistência em Saúde de Pernambuco',
                cnpj_executora TEXT DEFAULT '05.391.279/0001-03',
                instrumento_contrato TEXT,
                processo_licitatorio TEXT,
                credenciamento TEXT,
                vigencia_inicio TEXT,
                vigencia_fim TEXT,
                valor_global NUMERIC(14, 2) DEFAULT 0.0,
                percentual_operacionalizacao_padrao NUMERIC(8, 4) DEFAULT 0.0,
                conta_corrente TEXT,
                conta_aplicacao TEXT,
                responsavel_tecnico TEXT,
                registro_profissional TEXT,
                status TEXT DEFAULT 'Ativo',
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            # 3 - Locais de Trabalho (Unidades Assistenciais) vinculados ao Contrato
            cur.execute("""
            CREATE TABLE IF NOT EXISTS unidades_saude (
                id SERIAL PRIMARY KEY,
                contrato_id INTEGER NOT NULL REFERENCES contratos(id) ON DELETE CASCADE,
                cod_unidade TEXT,
                nome_unidade TEXT NOT NULL,
                nivel_atencao TEXT,
                cnes TEXT,
                endereco_bairro TEXT,
                responsavel_local TEXT,
                status TEXT DEFAULT 'Ativa'
            )
            """)

            # 4 - Frentes Assistenciais e Metas Contratuais por Contrato
            cur.execute("""
            CREATE TABLE IF NOT EXISTS metas_contratuais (
                id SERIAL PRIMARY KEY,
                contrato_id INTEGER NOT NULL REFERENCES contratos(id) ON DELETE CASCADE,
                id_meta TEXT,
                frente_assistencial TEXT NOT NULL,
                categoria_profissional TEXT,
                tipo_metrica TEXT DEFAULT 'Atos Consolidados',
                meta_mensal NUMERIC(14, 2) DEFAULT 0.0,
                regra_comparacao TEXT DEFAULT 'Comparar com Meta',
                base_legal TEXT
            )
            """)

            # 5 - Recursos Humanos: Profissionais, Admissões, Demissões e Contrato de Trabalho
            cur.execute("""
            CREATE TABLE IF NOT EXISTS profissionais (
                id SERIAL PRIMARY KEY,
                contrato_id INTEGER NOT NULL REFERENCES contratos(id) ON DELETE CASCADE,
                unidade_id INTEGER REFERENCES unidades_saude(id) ON DELETE SET NULL,
                nome_completo TEXT NOT NULL,
                cpf_cnpj TEXT,
                conselho_uf TEXT,
                telefone TEXT,
                email TEXT,
                endereco TEXT,
                observacoes_pessoais TEXT,
                banco TEXT,
                agencia TEXT,
                conta TEXT,
                tipo_conta TEXT,
                chave_pix TEXT,
                funcao TEXT NOT NULL,
                tipo_vinculo TEXT NOT NULL CHECK(tipo_vinculo IN ('PF', 'PJ')),
                tipo_contrato_trabalho TEXT DEFAULT 'CLT',
                carga_horaria TEXT,
                numero_contrato_trabalho TEXT,
                percentual_imposto NUMERIC(8, 4) NOT NULL DEFAULT 11.0,
                salario_base_bruto NUMERIC(14, 2) DEFAULT 0.0,
                valor_plantao_unitario NUMERIC(14, 2) DEFAULT 0.0,
                complemento_piso_enfermagem NUMERIC(14, 2) DEFAULT 0.0,
                data_admissao TEXT,
                data_fim_contrato TEXT,
                custo_admissao NUMERIC(14, 2) DEFAULT 0.0,
                obs_admissao TEXT,
                data_demissao TEXT,
                custo_demissao NUMERIC(14, 2) DEFAULT 0.0,
                motivo_demissao TEXT,
                status_vinculo TEXT DEFAULT 'Ativo' CHECK(status_vinculo IN ('Ativo', 'Demitido', 'Afastado'))
            )
            """)

            # 6 - Competências (Mês/Ano por Contrato) com Repasses e Taxa de Operacionalização
            cur.execute("""
            CREATE TABLE IF NOT EXISTS competencias (
                id SERIAL PRIMARY KEY,
                contrato_id INTEGER NOT NULL REFERENCES contratos(id) ON DELETE CASCADE,
                ano INTEGER NOT NULL,
                mes INTEGER NOT NULL,
                competencia_str TEXT NOT NULL,
                valor_repasse_folha NUMERIC(14, 2) DEFAULT 0.0,
                percentual_operacionalizacao NUMERIC(8, 4) DEFAULT 0.0,
                saldo_anterior_cc NUMERIC(14, 2) DEFAULT 0.0,
                saldo_anterior_aplicacao NUMERIC(14, 2) DEFAULT 0.0,
                rendimentos_aplicacao NUMERIC(14, 2) DEFAULT 0.0,
                tarifas_bancarias NUMERIC(14, 2) DEFAULT 0.0,
                saldo_final_real_cc NUMERIC(14, 2) DEFAULT 0.0,
                saldo_final_real_aplicacao NUMERIC(14, 2) DEFAULT 0.0,
                status_fechamento TEXT DEFAULT 'Aberta',
                observacoes_gerais TEXT,
                UNIQUE(contrato_id, ano, mes)
            )
            """)

            # 7 - Lançamentos da Folha de Pagamento por Competência e Contrato
            cur.execute("""
            CREATE TABLE IF NOT EXISTS folha_pagamentos (
                id SERIAL PRIMARY KEY,
                competencia_id INTEGER NOT NULL REFERENCES competencias(id) ON DELETE CASCADE,
                contrato_id INTEGER NOT NULL REFERENCES contratos(id) ON DELETE CASCADE,
                unidade_id INTEGER REFERENCES unidades_saude(id) ON DELETE SET NULL,
                profissional_id INTEGER NOT NULL REFERENCES profissionais(id) ON DELETE CASCADE,
                funcao_snapshot TEXT,
                tipo_vinculo TEXT NOT NULL CHECK(tipo_vinculo IN ('PF', 'PJ')),
                tipo_folha TEXT DEFAULT 'CLT',
                valor_bruto_base NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                qtd_plantoes_extras NUMERIC(10, 2) NOT NULL DEFAULT 0.0,
                valor_unitario_plantao NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                valor_total_plantoes NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                valor_bruto_tributavel NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                percentual_imposto NUMERIC(8, 4) NOT NULL DEFAULT 11.0,
                valor_imposto NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                complemento_piso_enfermagem NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                outros_acrescimos NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                descontos_tributaveis NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                outros_descontos NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                base_inss NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                inss_retido NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                base_irrf NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                irrf_retido NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                csrf_retido NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                iss_retido NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                fgts_patronal NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                inss_patronal NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                provisao_ferias NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                provisao_13 NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                valor_liquido NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                bloco_relatorio TEXT DEFAULT 'Folha Regular',
                tipo_entrada TEXT DEFAULT 'Mensalista / Plantonista',
                regime_tributario TEXT,
                num_documento TEXT,
                conta_contabil TEXT,
                centro_custo TEXT,
                comprovante_ref TEXT,
                banco_snapshot TEXT,
                agencia_snapshot TEXT,
                conta_snapshot TEXT,
                chave_pix_snapshot TEXT,
                status_pagamento TEXT DEFAULT 'Pendente',
                data_pagamento TEXT,
                observacao TEXT
            )
            """)

            # 8 - Movimentações Financeiras
            cur.execute("""
            CREATE TABLE IF NOT EXISTS movimentacoes_financeiras (
                id SERIAL PRIMARY KEY,
                competencia_id INTEGER NOT NULL REFERENCES competencias(id) ON DELETE CASCADE,
                contrato_id INTEGER NOT NULL REFERENCES contratos(id) ON DELETE CASCADE,
                data_mov TEXT NOT NULL,
                tipo_mov TEXT NOT NULL CHECK(tipo_mov IN ('Entrada', 'Saida')),
                categoria_bloco TEXT NOT NULL,
                rubrica TEXT NOT NULL,
                favorecido_fornecedor TEXT,
                cpf_cnpj TEXT,
                num_documento_nf TEXT,
                valor_bruto NUMERIC(14, 2) DEFAULT 0.0,
                valor_imposto_retido NUMERIC(14, 2) DEFAULT 0.0,
                valor_liquido NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                comprovante_anexo TEXT DEFAULT 'Sim',
                origem_ref TEXT,
                observacao TEXT
            )
            """)

            # 9 - Atividades de Saúde (Campanhas, Eventos e Ações associadas ao Contrato)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS atividades_saude (
                id SERIAL PRIMARY KEY,
                contrato_id INTEGER NOT NULL REFERENCES contratos(id) ON DELETE CASCADE,
                competencia_id INTEGER REFERENCES competencias(id) ON DELETE SET NULL,
                unidade_id INTEGER REFERENCES unidades_saude(id) ON DELETE SET NULL,
                tipo_atividade TEXT NOT NULL CHECK(tipo_atividade IN ('Campanha', 'Evento', 'Ação de Saúde', 'Mutirão')),
                titulo TEXT NOT NULL,
                data_realizacao TEXT,
                publico_atendido INTEGER DEFAULT 0,
                valor_repasse NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                percentual_operacionalizacao NUMERIC(8, 4) NOT NULL DEFAULT 0.0,
                valor_operacionalizacao NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                custo_execucao NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                saldo_atividade NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
                descricao_detalhada TEXT
            )
            """)

            # 10 - Produção Assistencial
            cur.execute("""
            CREATE TABLE IF NOT EXISTS producao_assistencial (
                id SERIAL PRIMARY KEY,
                competencia_id INTEGER NOT NULL REFERENCES competencias(id) ON DELETE CASCADE,
                contrato_id INTEGER NOT NULL REFERENCES contratos(id) ON DELETE CASCADE,
                unidade_id INTEGER REFERENCES unidades_saude(id) ON DELETE SET NULL,
                profissional_id INTEGER REFERENCES profissionais(id) ON DELETE SET NULL,
                frente_meta TEXT NOT NULL,
                codigo_sigtap TEXT,
                descricao_procedimento TEXT,
                qtd_participacoes INTEGER DEFAULT 0,
                fator_ato_unico NUMERIC(8, 4) DEFAULT 1.0,
                qtd_atos_consolidados NUMERIC(14, 2) DEFAULT 0.0,
                doc_origem TEXT DEFAULT 'BDP',
                obs_auditoria TEXT
            )
            """)

            # 11 - Visitas e Pendências
            cur.execute("""
            CREATE TABLE IF NOT EXISTS visitas_pendencias (
                id SERIAL PRIMARY KEY,
                competencia_id INTEGER NOT NULL REFERENCES competencias(id) ON DELETE CASCADE,
                contrato_id INTEGER NOT NULL REFERENCES contratos(id) ON DELETE CASCADE,
                registro_tipo TEXT NOT NULL CHECK(registro_tipo IN ('Visita', 'Pendencia')),
                unidade_nome TEXT,
                data_registro TEXT,
                equipe_ou_responsavel TEXT,
                descricao TEXT,
                nao_conformidade_ou_doc TEXT,
                providencia_encaminhamento TEXT,
                ref_fotos_ou_prazo TEXT,
                status TEXT DEFAULT 'Conferido'
            )
            """)

            _migrate_legacy_schema(cur)

        conn.commit()
        seed_demo_if_empty(conn)


def seed_demo_if_empty(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS total FROM contratos")
        if cur.fetchone()["total"] > 0:
            return

        # 1. Contratante exemplo
        cur.execute("""
        INSERT INTO contratantes (nome, cnpj, municipio, uf, endereco, responsavel_legal)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
        """, (
            "Fundo Municipal de Saúde de Toritama/PE",
            "11.256.054/0001-39",
            "Toritama",
            "PE",
            "Centro - Toritama/PE",
            "Secretaria Municipal de Saúde de Toritama",
        ))
        contratante_id = cur.fetchone()["id"]

        # 2. Contrato exemplo
        cur.execute("""
        INSERT INTO contratos (
            contratante_id, titulo_contrato, contratante_nome, cnpj_contratante, municipio, uf,
            executora, cnpj_executora, instrumento_contrato, processo_licitatorio, credenciamento,
            vigencia_inicio, vigencia_fim, valor_global, percentual_operacionalizacao_padrao,
            conta_corrente, conta_aplicacao, responsavel_tecnico, registro_profissional, status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Ativo')
        RETURNING id
        """, (
            contratante_id,
            "Contrato nº 014/2026 — Toritama/PE",
            "Fundo Municipal de Saúde de Toritama/PE",
            "11.256.054/0001-39",
            "Toritama",
            "PE",
            "INOVAS PE - Instituto de Inovação e Assistência em Saúde de Pernambuco",
            "05.391.279/0001-03",
            "Contrato de Gestão / Termo de Colaboração nº 014/2026",
            "Processo Licitatório nº 032/2026",
            "Credenciamento nº 005/2026",
            "2026-01-01", "2026-12-31", 2400000.00, 10.0,
            "Banco do Brasil — Ag. 3412-6 / C/C 45.890-2",
            "Banco do Brasil — BB Rende Fácil 45.890-2",
            "Dr. Responsável Técnico INOVAS", "CRA-PE 00000",
        ))
        contrato_id = cur.fetchone()["id"]

        unidades = [
            ("HMNSF", "Hospital Municipal Nossa Senhora de Fátima", "Atenção Hospitalar", "2639181", "Centro - Toritama/PE", "Coordenação Hospitalar"),
            ("POLI", "Policlínica Municipal de Toritama", "Ambulatorial Especializada", "7412589", "Centro - Toritama/PE", "Coordenação Ambulatorial"),
            ("CE_NEURO", "Centro de Atendimento Especializado / Neuropediatria", "Ambulatorial Especializada", "9123456", "Bairro Novo - Toritama/PE", "Coordenação Especialidades"),
            ("EMULTI", "Equipe Multiprofissional (E-Multi)", "E-Multi", "8521479", "Rede Municipal", "Coordenação APS"),
            ("ESF_01", "Unidade de Saúde da Família — ESF 01", "APS / ESF", "2639203", "Cohab - Toritama/PE", "Enf. Coord. ESF 01"),
            ("ESF_02", "Unidade de Saúde da Família — ESF 02", "APS / ESF", "2639211", "Independente - Toritama/PE", "Enf. Coord. ESF 02"),
        ]
        u_ids = {}
        for cod, nome, nivel, cnes, end, resp in unidades:
            cur.execute("""
            INSERT INTO unidades_saude (contrato_id, cod_unidade, nome_unidade, nivel_atencao, cnes, endereco_bairro, responsavel_local)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """, (contrato_id, cod, nome, nivel, cnes, end, resp))
            u_ids[cod] = cur.fetchone()["id"]

        metas = [
            ("META_01", "Cirurgia Geral", "Cirurgião Geral", "Atos Consolidados", 40, "Comparar com Meta", "Cláusula Contratual - Cirurgias eletivas e urgência"),
            ("META_02", "Anestesiologia", "Anestesista", "Participações Individuais", 40, "Comparar com Meta", "Acompanhamento anestésico"),
            ("META_03", "Obstetrícia / Neonatal", "Obstetra / Pediatra", "Atos Consolidados", 35, "Comparar com Meta", "Assistência ao parto"),
            ("META_04", "Consultas Especializadas", "Especialidades Médicas", "Atos Consolidados", 600, "Comparar com Meta", "Meta agregada mensal"),
            ("META_05", "Exames Diagnósticos", "Mamografia", "Atos Consolidados", 150, "Comparar com Meta", "Exames laudados"),
            ("META_06", "Atenção Primária (ESF)", "Médico / Enfermeiro ESF", "Atos Consolidados", 0, "Demanda Aberta / Regulação", "Produção UBS"),
            ("META_07", "Equipe Multiprofissional", "E-Multi", "Atos Consolidados", 0, "Demanda Aberta / Regulação", "Atendimentos E-Multi"),
        ]
        for m in metas:
            cur.execute("""
            INSERT INTO metas_contratuais (contrato_id, id_meta, frente_assistencial, categoria_profissional, tipo_metrica, meta_mensal, regra_comparacao, base_legal)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (contrato_id, *m))

        profs = [
            (u_ids["HMNSF"], "Dr. João Carlos Silva", "12.345.678/0001-90", "CRM-PE 18450", "Cirurgião Geral", "PJ", "PJ / Prestação de Serviços", "Plantão 24h", "CT-PJ-001/2026", 15.0, 14000.00, 1200.00, 0.0, "2026-02-01", "2026-12-31", 350.00, "Credenciamento PJ", None, 0.0, None, "Ativo"),
            (u_ids["HMNSF"], "Dra. Maria Helena Souza", "23.456.789/0001-10", "CRM-PE 19210", "Anestesista", "PJ", "PJ / Prestação de Serviços", "Plantão 24h", "CT-PJ-002/2026", 15.0, 12500.00, 1100.00, 0.0, "2026-02-01", "2026-12-31", 350.00, "Credenciamento PJ", None, 0.0, None, "Ativo"),
            (u_ids["HMNSF"], "Enf. Carla Patrícia Mendes", "123.456.789-00", "COREN-PE 452110", "Enfermeiro(a) Plantonista", "PF", "CLT", "36h/sem", "CT-CLT-003/2026", 11.0, 3800.00, 350.00, 950.00, "2026-03-01", None, 480.00, "Exame admissional + registro", None, 0.0, None, "Ativo"),
            (u_ids["ESF_01"], "Téc. Enf. José Roberto Alves", "234.567.890-11", "COREN-PE 889120", "Técnico(a) de Enfermagem", "PF", "CLT", "40h/sem", "CT-CLT-004/2026", 11.0, 2100.00, 200.00, 1225.00, "2026-03-01", None, 420.00, "Admissão ESF 01", None, 0.0, None, "Ativo"),
            (u_ids["POLI"], "Dr. Carlos Eduardo Lima", "34.567.890/0001-22", "CRM-PE 21340", "Neuropediatra", "PJ", "PJ / Prestação de Serviços", "20h/sem", "CT-PJ-005/2026", 15.0, 11000.00, 950.00, 0.0, "2026-04-01", "2026-12-31", 300.00, "Contrato Ambulatorial", None, 0.0, None, "Ativo"),
            (u_ids["ESF_02"], "Enf. Marcos Vinícius Rocha", "345.678.901-22", "COREN-PE 512300", "Enfermeiro(a) ESF", "PF", "CLT", "40h/sem", "CT-CLT-006/2026", 11.0, 3800.00, 350.00, 950.00, "2026-01-15", None, 450.00, "Admissão inicial", "2026-08-30", 2850.00, "Rescisão a pedido / Encerramento ciclo", "Demitido"),
        ]
        p_ids = []
        for p in profs:
            cur.execute("""
            INSERT INTO profissionais (
                contrato_id, unidade_id, nome_completo, cpf_cnpj, conselho_uf, funcao,
                tipo_vinculo, tipo_contrato_trabalho, carga_horaria, numero_contrato_trabalho,
                percentual_imposto, salario_base_bruto, valor_plantao_unitario,
                complemento_piso_enfermagem, data_admissao, data_fim_contrato, custo_admissao, obs_admissao,
                data_demissao, custo_demissao, motivo_demissao, status_vinculo
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """, (contrato_id, *p))
            p_ids.append(cur.fetchone()["id"])

        cur.execute("""
        INSERT INTO competencias (
            contrato_id, ano, mes, competencia_str, valor_repasse_folha, percentual_operacionalizacao,
            saldo_anterior_cc, saldo_anterior_aplicacao, rendimentos_aplicacao, tarifas_bancarias,
            saldo_final_real_cc, saldo_final_real_aplicacao, status_fechamento
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """, (contrato_id, 2026, 9, "2026-09", 95000.00, 10.0, 12500.00, 45000.00, 385.40, 42.50, 20250.90, 52000.00, "Aberta"))
        comp_id = cur.fetchone()["id"]

        folhas_demo = [
            (u_ids["HMNSF"], p_ids[0], "Cirurgião Geral", "PJ", 14000.00, 2, 1200.00, 15.0, 0.0, "Bloco 01 - Atenção Hospitalar", "Plantonista / Cirúrgico"),
            (u_ids["HMNSF"], p_ids[1], "Anestesista", "PJ", 12500.00, 2, 1100.00, 15.0, 0.0, "Bloco 01 - Atenção Hospitalar", "Plantonista / Cirúrgico"),
            (u_ids["HMNSF"], p_ids[2], "Enfermeiro(a) Plantonista", "PF", 3800.00, 3, 350.00, 11.0, 950.0, "Bloco 01 - Atenção Hospitalar", "Enfermagem / Piso"),
            (u_ids["ESF_01"], p_ids[3], "Técnico(a) de Enfermagem", "PF", 2100.00, 2, 200.00, 11.0, 1225.00, "Bloco 02 - Atenção Primária (ESF)", "Enfermagem / Piso"),
            (u_ids["POLI"], p_ids[4], "Neuropediatra", "PJ", 11000.00, 1, 950.00, 15.0, 0.0, "Bloco 03 - Ambulatório Especializado", "Ambulatorial Especializado"),
        ]
        for uid, pid, func, vinc, base, qtd_p, val_p, imp_pct, piso, bloco, t_ent in folhas_demo:
            tot_p = round(qtd_p * val_p, 2)
            bruto_trib = round(base + tot_p, 2)
            val_imp = round(bruto_trib * (imp_pct / 100.0), 2)
            liq = round((bruto_trib - val_imp) + piso, 2)
            cur.execute("""
            INSERT INTO folha_pagamentos (
                competencia_id, contrato_id, unidade_id, profissional_id, funcao_snapshot,
                tipo_vinculo, valor_bruto_base, qtd_plantoes_extras, valor_unitario_plantao,
                valor_total_plantoes, valor_bruto_tributavel, percentual_imposto, valor_imposto,
                complemento_piso_enfermagem, valor_liquido, bloco_relatorio, tipo_entrada, status_pagamento
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Pago')
            """, (comp_id, contrato_id, uid, pid, func, vinc, base, qtd_p, val_p, tot_p, bruto_trib, imp_pct, val_imp, piso, liq, bloco, t_ent))

        movs = [
            ("2026-09-05", "Entrada", "Repasses Contratuais", "Repasse Mensal Folha SMS", "Fundo Municipal de Saúde de Toritama", "11.256.054/0001-39", "OB-2026/0891", 95000.00, 0.0, 95000.00),
            ("2026-09-10", "Saida", "Taxa de Operacionalização", "Taxa Administrativa INOVAS PE (10%)", "INOVAS PE", "05.391.279/0001-03", "REC-09/2026", 9500.00, 0.0, 9500.00),
            ("2026-09-15", "Saida", "Recolhimento de Impostos", "DARF / ISS / INSS Retido na Fonte (11% PF / 15% PJ)", "Receita Federal / Fazenda Municipal", "00.394.460/0058-87", "GUIA-09/2026", 7406.50, 0.0, 7406.50),
            ("2026-09-20", "Saida", "Custos Operacionais", "Consultoria e Auditoria Técnica Assistencial", "Consultoria Saúde PE Ltda", "45.123.789/0001-55", "NFS-e 1042", 4500.00, 0.0, 4500.00),
        ]
        for m in movs:
            cur.execute("""
            INSERT INTO movimentacoes_financeiras (
                competencia_id, contrato_id, data_mov, tipo_mov, categoria_bloco, rubrica,
                favorecido_fornecedor, cpf_cnpj, num_documento_nf, valor_bruto, valor_imposto_retido, valor_liquido
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (comp_id, contrato_id, *m))

        cur.execute("""
        INSERT INTO atividades_saude (
            contrato_id, competencia_id, unidade_id, tipo_atividade, titulo, data_realizacao,
            publico_atendido, valor_repasse, percentual_operacionalizacao, valor_operacionalizacao,
            custo_execucao, saldo_atividade, descricao_detalhada
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            contrato_id, comp_id, u_ids["POLI"], "Campanha",
            "Mutirão Setembro Amarelo e Prevenção em Saúde da Mulher",
            "2026-09-19", 240, 15000.00, 10.0, 1500.00, 11800.00, 1700.00,
            "Ação intensiva de consultas especializadas, mamografias e acolhimento multiprofissional."
        ))

        prods = [
            (u_ids["HMNSF"], p_ids[0], "Cirurgia Geral", "04.07.04.010-2", "Hernioplastia / Cirurgia Geral", 28, 1.0, 28.0, "Descrição Cirúrgica", "Atos principais contabilizados"),
            (u_ids["HMNSF"], p_ids[1], "Anestesiologia", "04.17.01.001-0", "Anestesia geral / bloqueio", 28, 0.0, 0.0, "Ficha Anestésica", "Coexecução fator 0,0"),
            (u_ids["POLI"], p_ids[4], "Consultas Especializadas", "03.01.01.007-2", "Consulta em Neuropediatria", 142, 1.0, 142.0, "BDP", "Agenda regulada SMS"),
        ]
        for pr in prods:
            cur.execute("""
            INSERT INTO producao_assistencial (
                competencia_id, contrato_id, unidade_id, profissional_id, frente_meta,
                codigo_sigtap, descricao_procedimento, qtd_participacoes, fator_ato_unico,
                qtd_atos_consolidados, doc_origem, obs_auditoria
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (comp_id, contrato_id, *pr))

        cur.execute("""
        INSERT INTO visitas_pendencias (
            competencia_id, contrato_id, registro_tipo, unidade_nome, data_registro,
            equipe_ou_responsavel, descricao, nao_conformidade_ou_doc, providencia_encaminhamento,
            ref_fotos_ou_prazo, status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            comp_id, contrato_id, "Visita", "Hospital Municipal Nossa Senhora de Fátima", "2026-09-08",
            "Cirurgião Geral, Anestesista, Enfermagem CC",
            "Centro cirúrgico organizado, mapa cirúrgico conferido, fluxo regular.",
            "Nenhuma", "Manter rotina de conferência pré-operatória", "FOTO_01 a FOTO_04", "Conferido"
        ))

    conn.commit()

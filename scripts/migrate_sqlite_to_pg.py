"""Script utilitário para migrar dados de inovas_folha.db (SQLite) para PostgreSQL."""
import os
import sqlite3
from database import get_conn, init_db

TABLES_IN_ORDER = [
    "municipios",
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


def migrate(sqlite_path: str = "inovas_folha.db"):
    if not os.path.exists(sqlite_path):
        print(f"Arquivo SQLite não encontrado: {sqlite_path}")
        return

    init_db()
    sq = sqlite3.connect(sqlite_path)
    sq.row_factory = sqlite3.Row

    with get_conn() as pg:
        with pg.cursor() as cur:
            # Limpa dados demo para importar exatamente o SQLite
            for tbl in reversed(TABLES_IN_ORDER):
                cur.execute(f"TRUNCATE TABLE {tbl} RESTART IDENTITY CASCADE")

            for tbl in TABLES_IN_ORDER:
                rows = sq.execute(f"SELECT * FROM {tbl}").fetchall()
                if not rows:
                    continue
                cols = list(rows[0].keys())
                col_list = ", ".join(cols)
                placeholders = ", ".join(["%s"] * len(cols))
                sql = f"INSERT INTO {tbl} ({col_list}) VALUES ({placeholders})"
                for row in rows:
                    cur.execute(sql, tuple(row[c] for c in cols))

                cur.execute(
                    f"SELECT setval(pg_get_serial_sequence('{tbl}', 'id'), COALESCE((SELECT MAX(id) FROM {tbl}), 1), true)"
                )
                print(f"Migrados {len(rows)} registros para {tbl}.")
        pg.commit()

    sq.close()
    print("Migração SQLite -> PostgreSQL concluída com sucesso!")


if __name__ == "__main__":
    migrate()


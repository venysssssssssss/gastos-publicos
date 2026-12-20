"""Carrega data/gold/*.parquet no Postgres (schema gold). Recarga completa numa transação: idempotente."""
import os

import duckdb
import psycopg

from collectors.common import DATA_DIR
from pipeline.transform import GOLD_TABELAS


def dsn() -> str:
    e = os.environ
    return (f"host={e.get('POSTGRES_HOST', 'localhost')} port={e.get('POSTGRES_PORT', '5432')} "
            f"dbname={e.get('POSTGRES_DB', 'praondefoi')} user={e.get('POSTGRES_USER', 'praondefoi')} "
            f"password={e['POSTGRES_PASSWORD']}")


def main() -> None:
    gold = DATA_DIR / "gold"
    with psycopg.connect(dsn()) as pg, pg.cursor() as cur:
        # filhas antes da mãe por causa da FK; CASCADE cobre tabelas gold ainda vazias
        cur.execute("TRUNCATE " + ", ".join(f"gold.{t}" for t in reversed(GOLD_TABELAS)) + " CASCADE")
        for t in GOLD_TABELAS:
            rel = duckdb.read_parquet(str(gold / f"{t}.parquet"))
            colunas = ", ".join(rel.columns)
            with cur.copy(f"COPY gold.{t} ({colunas}) FROM STDIN") as copy:
                for linha in rel.fetchall():
                    copy.write_row(linha)
            print(f"gold.{t}: {len(rel)} linhas carregadas")
    # o `with` faz commit só se tudo deu certo


if __name__ == "__main__":
    main()

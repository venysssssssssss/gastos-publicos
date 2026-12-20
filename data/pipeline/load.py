"""Carrega data/gold/*.parquet no Postgres (schema gold).

Uma transação: TRUNCATE das tabelas gold + COPY + registro no carga_log. Ou entra tudo, ou nada.
Recarga completa, então rodar de novo não duplica (o carga_log é histórico e só acrescenta).
"""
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


def copiar(cur: psycopg.Cursor, tabela: str, rel: duckdb.DuckDBPyRelation) -> None:
    colunas = ", ".join(rel.columns)
    with cur.copy(f"COPY {tabela} ({colunas}) FROM STDIN") as copy:
        for linha in rel.fetchall():
            copy.write_row(linha)


def main() -> None:
    gold = DATA_DIR / "gold"
    with psycopg.connect(dsn()) as pg, pg.cursor() as cur:
        cur.execute("TRUNCATE " + ", ".join(f"gold.{t}" for t in GOLD_TABELAS) + " RESTART IDENTITY")
        for t in GOLD_TABELAS:
            rel = duckdb.read_parquet(str(gold / f"{t}.parquet"))
            copiar(cur, f"gold.{t}", rel)
            print(f"gold.{t}: {len(rel)} linhas carregadas", flush=True)
        copiar(cur, "gold.carga_log", duckdb.read_parquet(str(gold / "carga_log.parquet")))
    # o `with` faz commit só se tudo deu certo


if __name__ == "__main__":
    main()

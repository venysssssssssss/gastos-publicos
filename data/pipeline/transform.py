"""Roda transform.sql sobre o bronze e grava as tabelas gold em Parquet."""
import sys
from pathlib import Path

import duckdb

from collectors.common import DATA_DIR

GOLD_TABELAS = ["municipio", "gasto_area_ano"]


def transformar(bronze: Path) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET VARIABLE bronze = ?", [str(bronze)])
    con.execute((Path(__file__).parent / "transform.sql").read_text())
    return con


def main() -> None:
    bronze = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA_DIR / "bronze"
    gold = DATA_DIR / "gold"
    gold.mkdir(exist_ok=True)
    con = transformar(bronze)
    for t in GOLD_TABELAS:
        con.execute(f"COPY gold_{t} TO '{gold / t}.parquet' (FORMAT parquet)")
        print(f"gold.{t}: {con.execute(f'SELECT count(*) FROM gold_{t}').fetchone()[0]} linhas")


if __name__ == "__main__":
    main()

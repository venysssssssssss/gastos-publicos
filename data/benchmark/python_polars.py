"""Mesma tarefa do normalizador Rust, em Polars: Latin-1 + `;` + valor pt-BR → Parquet."""
import sys

import polars as pl

entrada, saida = sys.argv[1:]
df = pl.read_csv(entrada, separator=";", encoding="latin1", infer_schema=False)
valores = [c for c in df.columns if "VALOR" in c.upper()]
df = df.with_columns(
    pl.col(c).str.replace_all(".", "", literal=True).str.replace(",", ".", literal=True)
    .cast(pl.Decimal(18, 2)) for c in valores
)
df.write_parquet(saida)

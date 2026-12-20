"""Mesma tarefa do normalizador Rust, em pandas: Latin-1 + `;` + valor pt-BR → Parquet."""
import sys
from decimal import Decimal

import pandas as pd

entrada, saida = sys.argv[1:]
df = pd.read_csv(entrada, sep=";", encoding="latin-1", dtype=str, keep_default_na=False)
for c in [c for c in df.columns if "VALOR" in c.upper()]:
    df[c] = [Decimal(v.replace(".", "").replace(",", ".")) if v else None for v in df[c]]
df.to_parquet(saida)

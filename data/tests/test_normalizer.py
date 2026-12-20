"""O Parquet gerado pelo normalizador Rust é lido pelo Python com os tipos certos (#20)."""
import subprocess
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from pipeline.normalizar import NORMALIZER

FIXTURE = Path(__file__).parent.parent / "normalizer" / "tests" / "fixtures" / "amostra_latin1.csv"


@pytest.mark.skipif(not NORMALIZER.exists(), reason="rode `cargo build --release` em data/normalizer")
def test_parquet_do_rust_lido_pelo_python(tmp_path):
    saida = tmp_path / "amostra.parquet"
    subprocess.run([NORMALIZER, FIXTURE, saida], check=True)
    rel = duckdb.read_parquet(str(saida))
    assert dict(zip(rel.columns, map(str, rel.types))) == {
        "ANO / MÊS": "VARCHAR", "NOME MUNICÍPIO": "VARCHAR",
        "DATA PUBLICAÇÃO": "DATE", "VALOR TRANSFERIDO": "DECIMAL(18,2)"}
    linhas = rel.fetchall()
    assert linhas[0][1] == "VITÓRIA DA CONQUISTA"
    assert [l[3] for l in linhas] == [Decimal("1234.56"), Decimal("-10.50"), None]

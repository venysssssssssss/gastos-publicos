"""Roda transform.sql sobre o bronze, valida o gold e grava tudo em Parquet (data/gold/).

Validação quebrada = erro, nada é gravado. A carga nunca recebe dado que falhou.
"""
import sys
from pathlib import Path

import duckdb

from collectors.common import ANOS, DATA_DIR, UF_NOME, UF_SIGLA

# Ordem de carga: tabela mãe (municipio) antes das filhas.
GOLD_TABELAS = ["municipio", "gasto_area_ano", "resumo_municipio_ano", "transferencia_ano", "emenda", "obra"]
COLUNAS_VALOR = {
    "gasto_area_ano": ["valor_pago"],
    "resumo_municipio_ano": ["total_pago"],
    "transferencia_ano": ["valor"],
    "emenda": ["valor_empenhado", "valor_pago"],
    "obra": ["valor_previsto"],
}
COM_ANO = ["gasto_area_ano", "resumo_municipio_ano", "transferencia_ano", "emenda"]


def validacoes() -> list[tuple[str, str]]:
    """(descrição, SELECT das linhas inválidas)."""
    v = [
        ("código IBGE com 7 dígitos", "SELECT * FROM gold_municipio WHERE NOT regexp_full_match(cod_ibge, '\\d{7}')"),
        ("população positiva", "SELECT * FROM gold_municipio WHERE populacao IS NULL OR populacao <= 0"),
        ("todo nome de município casou com o IBGE", "SELECT * FROM nomes_nao_casados"),
    ]
    for t in GOLD_TABELAS[1:]:
        v.append((f"{t}: cod_ibge existe em municipio",
                  f"SELECT * FROM gold_{t} WHERE cod_ibge NOT IN (SELECT cod_ibge FROM gold_municipio)"))
        for c in COLUNAS_VALOR.get(t, []):
            v.append((f"{t}.{c} ≥ 0", f"SELECT * FROM gold_{t} WHERE {c} < 0"))
    for t in COM_ANO:
        v.append((f"{t}: ano dentro do recorte", f"SELECT * FROM gold_{t} WHERE ano NOT IN (SELECT unnest(getvariable('anos')))"))
    return v


def transformar(bronze: Path, anos: list[int] = ANOS) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    for nome, valor in {"bronze": str(bronze), "alias": str(Path(__file__).parent / "municipio_alias.csv"),
                        "anos": anos, "uf_sigla": UF_SIGLA, "uf_nome": UF_NOME}.items():
        con.execute(f"SET VARIABLE {nome} = ?", [valor])
    con.execute((Path(__file__).parent / "transform.sql").read_text())
    return con


def validar(con: duckdb.DuckDBPyConnection) -> None:
    falhas = []
    for descricao, sql in validacoes():
        rel = con.sql(sql)
        if n := len(rel):
            falhas.append(f"- {descricao}: {n} linha(s) inválida(s), ex.: {rel.limit(3).fetchall()}")
    if falhas:
        raise ValueError("validação do gold falhou:\n" + "\n".join(falhas))


def main() -> None:
    bronze = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA_DIR / "bronze"
    gold = DATA_DIR / "gold"
    gold.mkdir(exist_ok=True)
    con = transformar(bronze)
    validar(con)
    for t in GOLD_TABELAS + ["carga_log"]:
        con.execute(f"COPY {'gold_' + t if t != 'carga_log' else t} TO '{gold / t}.parquet' (FORMAT parquet)")
    for fonte, tabela, lidas, rejeitadas, carregadas, _ in con.execute("SELECT * FROM carga_log").fetchall():
        print(f"{tabela} ({fonte}): {lidas} lidas, {rejeitadas} rejeitadas, {carregadas} no gold")


if __name__ == "__main__":
    main()

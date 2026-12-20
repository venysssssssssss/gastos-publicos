"""Checagens ponta a ponta no Postgres depois de `make pipeline`. Sai com erro na primeira falha."""
import os
import subprocess
import sys
from decimal import Decimal

import psycopg

from pipeline.load import dsn
from pipeline.transform import GOLD_TABELAS

SALVADOR = "2927408"
ANOS = [int(a) for a in os.environ.get("ANOS", "2023,2024,2025").split(",")]
# Conferido na API do Siconfi (DCA 2025, Anexo I-E, "10 - Saúde", Despesas Pagas).
SALVADOR_SAUDE_2025 = Decimal("2871734595.06")


def um(cur, sql, *args):
    return cur.execute(sql, args).fetchone()[0]


def checar(cur) -> None:
    assert um(cur, "SELECT count(*) FROM gold.municipio") == 417, "esperado 417 municípios na BA"
    assert um(cur, "SELECT populacao FROM gold.municipio WHERE cod_ibge = %s", SALVADOR) > 0

    for ano in ANOS:
        areas = {r[0] for r in cur.execute(
            "SELECT area FROM gold.gasto_area_ano WHERE cod_ibge = %s AND ano = %s", (SALVADOR, ano))}
        assert {"Saúde", "Educação"} <= areas, f"Salvador {ano} sem saúde/educação: {areas}"

    if 2025 in ANOS:
        assert um(cur, "SELECT valor_pago FROM gold.gasto_area_ano WHERE cod_ibge = %s AND ano = 2025 "
                       "AND area = 'Saúde'", SALVADOR) == SALVADOR_SAUDE_2025

    assert um(cur, "SELECT count(*) FROM gold.gasto_area_ano WHERE por_habitante IS NULL "
                   "OR media_estado_ph IS NULL OR fonte_url IS NULL OR valor_pago < 0") == 0
    # resumo, porte, transferências, emendas, obras
    assert um(cur, "SELECT count(*) FROM gold.municipio WHERE porte IS NULL") == 0
    assert um(cur, "SELECT count(*) FROM gold.gasto_area_ano WHERE media_porte_ph IS NULL") == 0
    assert um(cur, "SELECT top_areas[1] FROM gold.resumo_municipio_ano WHERE cod_ibge = %s AND ano = %s",
              SALVADOR, ANOS[-1]) is not None
    assert um(cur, """SELECT count(DISTINCT cod_ibge) FROM gold.transferencia_ano""") == 417, \
        "todo município da BA recebe FPM: esperado 417 com transferência"
    assert um(cur, """SELECT sum(valor) FROM gold.transferencia_ano WHERE cod_ibge = %s AND ano = %s
                      AND programa LIKE %s""", SALVADOR, ANOS[-1], "%FPM%") > 0
    assert um(cur, "SELECT count(*) FROM gold.emenda") > 0
    assert um(cur, "SELECT count(*) FROM gold.obra") > 0
    assert um(cur, """SELECT count(*) FROM gold.obra WHERE situacao NOT IN
                      ('cadastrada', 'em execução', 'concluída', 'paralisada', 'cancelada')""") == 0
    fontes = {r[0] for r in cur.execute("SELECT DISTINCT fonte FROM gold.carga_log")}
    assert fontes == {"ibge", "siconfi", "transparencia", "obrasgov"}, f"carga_log sem as 4 fontes: {fontes}"

    errado = um(cur, """
        SELECT count(*) FROM gold.gasto_area_ano g
        JOIN gold.municipio m USING (cod_ibge)
        WHERE g.ano = m.ano_pop AND g.por_habitante <> round(g.valor_pago / m.populacao, 2)""")
    assert errado == 0, f"{errado} linhas com per capita diferente de valor/população"


def checar_app_reader() -> None:
    leitor = dsn().replace(f"user={os.environ.get('POSTGRES_USER', 'praondefoi')}", "user=app_reader") \
                  .replace(f"password={os.environ['POSTGRES_PASSWORD']}",
                           f"password={os.environ['APP_READER_PASSWORD']}")
    with psycopg.connect(leitor) as pg:
        for tabela in ["gasto_area_ano", "resumo_municipio_ano", "transferencia_ano", "emenda", "obra", "carga_log"]:
            assert um(pg.cursor(), f"SELECT count(*) FROM gold.{tabela}") > 0, f"app_reader não lê gold.{tabela}"
        try:
            pg.execute("INSERT INTO gold.municipio (cod_ibge, nome, uf) VALUES ('0000000', 'x', 'XX')")
        except psycopg.errors.InsufficientPrivilege:
            return
    raise AssertionError("app_reader conseguiu escrever em gold")


def main() -> None:
    with psycopg.connect(dsn()) as pg:
        cur = pg.cursor()
        checar(cur)
        antes = [um(cur, f"SELECT count(*) FROM gold.{t}") for t in GOLD_TABELAS]
    subprocess.run([sys.executable, "-m", "pipeline.load"], check=True)  # recarga não pode duplicar
    with psycopg.connect(dsn()) as pg:
        depois = [um(pg.cursor(), f"SELECT count(*) FROM gold.{t}") for t in GOLD_TABELAS]
    assert antes == depois, f"recarga mudou contagem: {antes} → {depois}"
    checar_app_reader()
    print("e2e verde: " + ", ".join(f"gold.{t}={n}" for t, n in zip(GOLD_TABELAS, depois)))


if __name__ == "__main__":
    main()

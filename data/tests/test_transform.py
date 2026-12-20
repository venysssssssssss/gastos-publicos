"""Transformação bronze → gold sobre amostra real gravada (Salvador e Feira de Santana, 2024–2025). Offline."""
from decimal import Decimal
from pathlib import Path

import pytest

from pipeline.transform import transformar

SALVADOR, FEIRA = "2927408", "2910800"


@pytest.fixture(scope="module")
def con():
    return transformar(Path(__file__).parent / "fixtures" / "bronze")


def linhas(con, sql, *args):
    return con.execute(sql, list(args)).fetchall()


def test_municipio_com_codigo_7_digitos_e_populacao_mais_recente(con):
    assert linhas(con, "SELECT cod_ibge, nome, uf, ano_pop FROM gold_municipio ORDER BY 1") == [
        (FEIRA, "Feira de Santana", "BA", 2025), (SALVADOR, "Salvador", "BA", 2025)]


def test_area_vem_da_funcao_sem_subfuncao(con):
    areas = {a for (a,) in linhas(con, "SELECT DISTINCT area FROM gold_gasto_area_ano")}
    assert {"Saúde", "Educação"} <= areas
    assert not any(a[0].isdigit() or " - " in a for a in areas)


def test_valor_pago_igual_ao_siconfi(con):
    assert linhas(con, "SELECT valor_pago FROM gold_gasto_area_ano WHERE cod_ibge = ? AND ano = 2025 "
                       "AND area = 'Saúde'", SALVADOR) == [(Decimal("2871734595.06"),)]


def test_por_habitante_usa_populacao_do_ano(con):
    for ano in (2024, 2025):
        (valor, ph), = linhas(con, "SELECT valor_pago, por_habitante FROM gold_gasto_area_ano "
                                   "WHERE cod_ibge = ? AND ano = ? AND area = 'Saúde'", SALVADOR, ano)
        (pop,), = linhas(con, "SELECT populacao FROM silver_populacao WHERE cod_ibge = ? AND ano = ?",
                         SALVADOR, ano)
        assert ph == round(valor / pop, 2)


def test_media_estado_ponderada_pela_populacao(con):
    rows = linhas(con, """SELECT g.valor_pago, p.populacao, g.media_estado_ph FROM gold_gasto_area_ano g
                          JOIN silver_populacao p USING (cod_ibge, ano)
                          WHERE g.ano = 2025 AND g.area = 'Educação'""")
    assert len(rows) == 2
    esperada = round(sum(v for v, _, _ in rows) / sum(p for _, p, _ in rows), 2)
    assert {m for _, _, m in rows} == {esperada}


def test_sem_duplicata_nem_valor_negativo(con):
    assert linhas(con, "SELECT count(*) - count(DISTINCT (cod_ibge, ano, area)) FROM gold_gasto_area_ano") == [(0,)]
    assert linhas(con, "SELECT count(*) FROM gold_gasto_area_ano WHERE valor_pago < 0") == [(0,)]


def test_fonte_aponta_para_consulta_siconfi(con):
    (url,), = linhas(con, "SELECT DISTINCT fonte_url FROM gold_gasto_area_ano WHERE cod_ibge = ? AND ano = 2025",
                     SALVADOR)
    assert url.startswith("https://apidatalake.tesouro.gov.br/") and "id_ente=2927408" in url

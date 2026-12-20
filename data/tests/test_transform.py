"""Transformação bronze → gold sobre amostra real gravada. Offline.

Amostra: Salvador e Feira de Santana (Siconfi 2024–2025), Muquém do São Francisco (caso de alias no
Portal da Transparência), fundos estaduais sem município, emendas sem município único e de fora do
recorte, projeto do Obrasgov sem geometria e com coordenada suja.
"""
from decimal import Decimal
from pathlib import Path

import pytest

from pipeline.transform import transformar, validar

SALVADOR, FEIRA, MUQUEM = "2927408", "2910800", "2922250"


@pytest.fixture(scope="module")
def con():
    return transformar(Path(__file__).parent / "fixtures" / "bronze", anos=[2024, 2025])


def linhas(con, sql, *args):
    return con.execute(sql, list(args)).fetchall()


def test_municipio_com_codigo_7_digitos_e_populacao_mais_recente(con):
    assert linhas(con, "SELECT cod_ibge, nome, uf, ano_pop FROM gold_municipio ORDER BY 1") == [
        (FEIRA, "Feira de Santana", "BA", 2025), (MUQUEM, "Muquém do São Francisco", "BA", 2025),
        (SALVADOR, "Salvador", "BA", 2025)]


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


def test_validacoes_passam_na_amostra(con):
    validar(con)


def test_validacao_falha_alto(con):
    con.execute("CREATE TEMP TABLE backup AS SELECT * FROM gold_emenda")
    con.execute("UPDATE gold_emenda SET valor_pago = -1 WHERE rowid = (SELECT min(rowid) FROM gold_emenda)")
    try:
        with pytest.raises(ValueError, match="emenda.valor_pago"):
            validar(con)
    finally:
        con.execute("DELETE FROM gold_emenda; INSERT INTO gold_emenda SELECT * FROM backup; DROP TABLE backup")


def test_porte_e_media_ponderada_da_faixa(con):
    portes = dict(linhas(con, "SELECT cod_ibge, porte FROM gold_municipio"))
    assert portes == {SALVADOR: "Mais de 500 mil", FEIRA: "Mais de 500 mil", MUQUEM: "10 a 20 mil"}
    # Salvador e Feira na mesma faixa: média = Σ valor / Σ população das duas
    rows = linhas(con, """SELECT g.valor_pago, p.populacao, g.media_porte_ph FROM gold_gasto_area_ano g
                          JOIN silver_populacao p USING (cod_ibge, ano)
                          WHERE g.ano = 2025 AND g.area = 'Saúde'""")
    esperada = round(sum(v for v, _, _ in rows) / sum(p for _, p, _ in rows), 2)
    assert {m for _, _, m in rows} == {esperada}


def test_resumo_total_e_top_3(con):
    (total, ph, top, pop), = linhas(con, "SELECT total_pago, total_por_habitante, top_areas, populacao "
                                         "FROM gold_resumo_municipio_ano WHERE cod_ibge = ? AND ano = 2025", SALVADOR)
    (soma,), = linhas(con, "SELECT sum(valor_pago) FROM gold_gasto_area_ano WHERE cod_ibge = ? AND ano = 2025", SALVADOR)
    assert total == soma and ph == round(total / pop, 2)
    esperado = [a for (a,) in linhas(con, "SELECT area FROM gold_gasto_area_ano WHERE cod_ibge = ? AND ano = 2025 "
                                          "ORDER BY valor_pago DESC, area LIMIT 3", SALVADOR)]
    assert top == esperado


def test_transferencia_casa_nome_e_alias(con):
    assert linhas(con, "SELECT * FROM nomes_nao_casados") == []
    cods = {c for (c,) in linhas(con, "SELECT DISTINCT cod_ibge FROM gold_transferencia_ano")}
    assert cods == {SALVADOR, FEIRA, MUQUEM}  # Muquém só casa pela tabela de alias
    tipos = {t for (t,) in linhas(con, "SELECT DISTINCT tipo FROM gold_transferencia_ano")}
    assert tipos <= {"obrigatória", "legal, voluntária ou específica"}


def test_transferencia_soma_por_acao_e_descarta_estado(con):
    (bruto,), = linhas(con, "SELECT sum(valor) FROM silver_transferencia WHERE cod_ibge IS NOT NULL")
    (gold,), = linhas(con, "SELECT sum(valor) FROM gold_transferencia_ano")
    assert bruto == gold
    (rejeitadas,), = linhas(con, "SELECT linhas_rejeitadas FROM carga_log WHERE tabela = 'gold.transferencia_ano'")
    assert rejeitadas == 3  # os 3 repasses a fundos estaduais da amostra


def test_emenda_so_com_municipio_e_no_recorte(con):
    assert linhas(con, "SELECT count(*) FROM gold_emenda WHERE ano NOT IN (2024, 2025)") == [(0,)]
    assert {c for (c,) in linhas(con, "SELECT DISTINCT cod_ibge FROM gold_emenda")} <= {SALVADOR, FEIRA}
    (url,), = linhas(con, "SELECT fonte_url FROM gold_emenda LIMIT 1")
    assert url.startswith("https://portaldatransparencia.gov.br/emendas/detalhe?codigoEmenda=")
    (rejeitadas,), = linhas(con, "SELECT linhas_rejeitadas FROM carga_log WHERE tabela = 'gold.emenda'")
    assert rejeitadas == 3


def test_obra_situacao_padronizada_e_coordenada_suja(con):
    situacoes = {s for (s,) in linhas(con, "SELECT DISTINCT situacao FROM gold_obra")}
    assert situacoes <= {"cadastrada", "em execução", "concluída", "paralisada", "cancelada"}
    assert linhas(con, "SELECT latitude, longitude FROM gold_obra WHERE id LIKE '72740.29-97/%'") == [(None, None)]
    assert linhas(con, "SELECT count(*) FROM gold_obra WHERE id LIKE '60132.29-45/%'") == [(0,)]  # sem geometria
    (rejeitadas,), = linhas(con, "SELECT linhas_rejeitadas FROM carga_log WHERE tabela = 'gold.obra'")
    assert rejeitadas == 1


def test_carga_log_cobre_as_4_fontes(con):
    assert {f for (f,) in linhas(con, "SELECT DISTINCT fonte FROM carga_log")} == \
        {"ibge", "siconfi", "transparencia", "obrasgov"}

-- bronze (JSON cru) → silver → gold, em DuckDB. Variável `bronze` = pasta do bronze.

-- silver: municípios do IBGE
CREATE TEMP TABLE silver_municipio AS
SELECT lpad(m->>'$.id', 7, '0') AS cod_ibge,
       m->>'$.nome' AS nome,
       coalesce(m->>'$."regiao-imediata"."regiao-intermediaria".UF.sigla',
                m->>'$.microrregiao.mesorregiao.UF.sigla') AS uf
FROM (SELECT unnest(from_json(content::JSON->'$.payload', '["JSON"]')) AS m
      FROM read_text(getvariable('bronze') || '/ibge/municipios.json'));

-- silver: população por município e ano (Censo 2022 + estimativas). Ignora "-", "..." etc.
CREATE TEMP TABLE silver_populacao AS
SELECT DISTINCT lpad(s->>'$.localidade.id', 7, '0') AS cod_ibge,
       k::INTEGER AS ano,
       ((s->'$.serie')->>k)::INTEGER AS populacao
FROM (SELECT unnest(from_json(content::JSON->'$.payload[0].resultados[0].series', '["JSON"]')) AS s
      FROM read_text(getvariable('bronze') || '/ibge/populacao_*.json')),
     unnest(json_keys(s->'$.serie')) AS t(k)
WHERE regexp_full_match((s->'$.serie')->>k, '\d+');

-- silver: despesa paga por função ("10 - Saúde" → "Saúde"); subfunções ("10.301 - ...") ficam de fora.
CREATE TEMP TABLE silver_despesa_funcao AS
SELECT lpad(i->>'$.cod_ibge', 7, '0') AS cod_ibge,
       (i->>'$.exercicio')::INTEGER AS ano,
       regexp_extract(i->>'$.conta', '^\d{2} - (.+)$', 1) AS area,
       (i->>'$.valor')::DECIMAL(16, 2) AS valor_pago,
       url AS fonte_url
FROM (SELECT content::JSON->>'$.url' AS url,
             unnest(from_json(content::JSON->'$.payload.items', '["JSON"]')) AS i
      FROM read_text(getvariable('bronze') || '/siconfi/*/*.json'))
WHERE i->>'$.coluna' = 'Despesas Pagas'
  AND regexp_matches(i->>'$.conta', '^\d{2} - ');

-- gold.municipio: população mais recente disponível
CREATE TEMP TABLE gold_municipio AS
SELECT m.cod_ibge, m.nome, m.uf, p.populacao, p.ano AS ano_pop
FROM silver_municipio m
LEFT JOIN (SELECT * FROM silver_populacao
           QUALIFY row_number() OVER (PARTITION BY cod_ibge ORDER BY ano DESC) = 1) p
       USING (cod_ibge);

-- gold.gasto_area_ano: per capita com a população do ano (ou a mais recente anterior);
-- média do estado ponderada: Σ valor / Σ população dos municípios que declararam a área no ano.
CREATE TEMP TABLE gold_gasto_area_ano AS
WITH d AS (
    SELECT d.*, p.populacao
    FROM silver_despesa_funcao d
    ASOF LEFT JOIN silver_populacao p ON d.cod_ibge = p.cod_ibge AND d.ano >= p.ano
)
SELECT cod_ibge, ano, area, valor_pago,
       round(valor_pago / populacao, 2)::DECIMAL(10, 2) AS por_habitante,
       round(sum(valor_pago) FILTER (WHERE populacao IS NOT NULL) OVER w
             / sum(populacao) OVER w, 2)::DECIMAL(10, 2) AS media_estado_ph,
       fonte_url
FROM d
WINDOW w AS (PARTITION BY ano, area);

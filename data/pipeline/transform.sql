-- bronze → silver → gold, em DuckDB.
-- Variáveis (definidas em transform.py): bronze, alias (CSV), anos (lista), uf_sigla, uf_nome.

-- Nome comparável entre fontes: sem acento, maiúsculo, só letras/dígitos separados por um espaço.
CREATE MACRO nome_norm(n) AS trim(regexp_replace(upper(strip_accents(n)), '[^A-Z0-9]+', ' ', 'g'));

-- Faixas de porte por população (classes de tamanho usadas pelo IBGE).
CREATE MACRO porte(pop) AS CASE
    WHEN pop IS NULL THEN NULL
    WHEN pop <= 5000 THEN 'Até 5 mil'
    WHEN pop <= 10000 THEN '5 a 10 mil'
    WHEN pop <= 20000 THEN '10 a 20 mil'
    WHEN pop <= 50000 THEN '20 a 50 mil'
    WHEN pop <= 100000 THEN '50 a 100 mil'
    WHEN pop <= 500000 THEN '100 a 500 mil'
    ELSE 'Mais de 500 mil' END;

------------------------------------------------------------------ IBGE
CREATE TEMP TABLE silver_municipio AS
SELECT lpad(m->>'$.id', 7, '0') AS cod_ibge,
       m->>'$.nome' AS nome,
       coalesce(m->>'$."regiao-imediata"."regiao-intermediaria".UF.sigla',
                m->>'$.microrregiao.mesorregiao.UF.sigla') AS uf
FROM (SELECT unnest(from_json(content::JSON->'$.payload', '["JSON"]')) AS m
      FROM read_text(getvariable('bronze') || '/ibge/municipios.json'));

-- População por município e ano (Censo 2022 + estimativas). Ignora "-", "..." etc.
CREATE TEMP TABLE silver_populacao AS
SELECT DISTINCT lpad(s->>'$.localidade.id', 7, '0') AS cod_ibge,
       k::INTEGER AS ano,
       ((s->'$.serie')->>k)::INTEGER AS populacao
FROM (SELECT unnest(from_json(content::JSON->'$.payload[0].resultados[0].series', '["JSON"]')) AS s
      FROM read_text(getvariable('bronze') || '/ibge/populacao_*.json')),
     unnest(json_keys(s->'$.serie')) AS t(k)
WHERE regexp_full_match((s->'$.serie')->>k, '\d+');

------------------------------------------------------------------ Siconfi
-- Despesa paga por função ("10 - Saúde" → "Saúde"); subfunções ("10.301 - ...") ficam de fora.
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

-- Cada despesa com a população do ano (ou a mais recente anterior) e o porte correspondente.
CREATE TEMP TABLE silver_despesa_pop AS
SELECT d.*, p.populacao, porte(p.populacao) AS porte
FROM silver_despesa_funcao d
ASOF LEFT JOIN silver_populacao p ON d.cod_ibge = p.cod_ibge AND d.ano >= p.ano;

------------------------------------------------------------------ gold: municípios e gastos
CREATE TEMP TABLE gold_municipio AS
SELECT m.cod_ibge, m.nome, m.uf, p.populacao, p.ano AS ano_pop, porte(p.populacao) AS porte
FROM silver_municipio m
LEFT JOIN (SELECT * FROM silver_populacao
           QUALIFY row_number() OVER (PARTITION BY cod_ibge ORDER BY ano DESC) = 1) p
       USING (cod_ibge);

-- Médias ponderadas: Σ valor / Σ população, no estado e na faixa de porte, por área e ano.
CREATE TEMP TABLE gold_gasto_area_ano AS
SELECT cod_ibge, ano, area, valor_pago,
       round(valor_pago / populacao, 2)::DECIMAL(10, 2) AS por_habitante,
       round(sum(valor_pago) FILTER (WHERE populacao IS NOT NULL) OVER estado
             / sum(populacao) OVER estado, 2)::DECIMAL(10, 2) AS media_estado_ph,
       round(sum(valor_pago) OVER faixa / sum(populacao) OVER faixa, 2)::DECIMAL(10, 2) AS media_porte_ph,
       fonte_url
FROM silver_despesa_pop
WINDOW estado AS (PARTITION BY ano, area),
       faixa AS (PARTITION BY ano, area, porte);

-- Visão geral por município e ano: total pago, per capita e as 3 áreas com mais gasto.
CREATE TEMP TABLE gold_resumo_municipio_ano AS
SELECT cod_ibge, ano,
       any_value(populacao) AS populacao,
       sum(valor_pago)::DECIMAL(16, 2) AS total_pago,
       round(sum(valor_pago) / any_value(populacao), 2)::DECIMAL(10, 2) AS total_por_habitante,
       list(area ORDER BY valor_pago DESC, area)[1:3] AS top_areas,
       any_value(fonte_url) AS fonte_url
FROM silver_despesa_pop
GROUP BY cod_ibge, ano;

------------------------------------------------------------------ Portal da Transparência
CREATE TEMP TABLE alias AS SELECT * FROM read_csv(getvariable('alias'), all_varchar = true);

-- Transferências para a prefeitura e seus fundos (favorecido da administração pública municipal).
-- A fonte traz código SIAFI e nome: o cod_ibge sai do nome normalizado ou da tabela de alias.
CREATE TEMP TABLE silver_transferencia AS
SELECT substr(t."ANO / MÊS", 1, 4)::INTEGER AS ano,
       t."TIPO TRANSFERÊNCIA" AS tipo_origem,
       t."NOME AÇÃO" AS programa,
       t."VALOR TRANSFERIDO" AS valor,
       t."NOME MUNICÍPIO" AS nome_fonte,
       coalesce(a.cod_ibge, m.cod_ibge) AS cod_ibge
FROM read_parquet(getvariable('bronze') || '/transparencia/parquet/transferencias/*.parquet') t
LEFT JOIN alias a ON a.fonte = 'transparencia' AND a.nome_fonte = t."NOME MUNICÍPIO"
LEFT JOIN silver_municipio m ON nome_norm(m.nome) = nome_norm(t."NOME MUNICÍPIO")
WHERE t.UF = getvariable('uf_sigla')
  AND t."TIPO FAVORECIDO" IN ('Administração Pública Municipal', 'Administração Pública')
  AND substr(t."ANO / MÊS", 1, 4)::INTEGER IN (SELECT unnest(getvariable('anos')));

CREATE TEMP TABLE nomes_nao_casados AS
SELECT 'transparencia' AS fonte, nome_fonte, count(*) AS linhas
FROM silver_transferencia WHERE nome_fonte IS NOT NULL AND cod_ibge IS NULL GROUP BY ALL;

-- Tipo: a CGU separa "Constitucionais e Royalties" (obrigatórias) do resto. Categoria nova = erro.
CREATE TEMP TABLE gold_transferencia_ano AS
SELECT cod_ibge, ano,
       CASE tipo_origem
           WHEN 'Constitucionais e Royalties' THEN 'obrigatória'
           WHEN 'Legais, Voluntárias e Específicas' THEN 'legal, voluntária ou específica'
           ELSE error('tipo de transferência desconhecido: ' || tipo_origem) END AS tipo,
       programa,
       sum(valor)::DECIMAL(16, 2) AS valor,
       'https://portaldatransparencia.gov.br/download-de-dados/transferencias' AS fonte_url
FROM silver_transferencia
WHERE cod_ibge IS NOT NULL
GROUP BY ALL;

-- Emendas com município de aplicação definido. "Múltiplo" e as estaduais não têm uma cidade só.
CREATE TEMP TABLE silver_emenda AS
SELECT * FROM read_parquet(getvariable('bronze') || '/transparencia/parquet/emendas/*.parquet')
WHERE UF = getvariable('uf_nome')
  AND "Ano da Emenda"::INTEGER IN (SELECT unnest(getvariable('anos')));

CREATE TEMP TABLE gold_emenda AS
SELECT "Código Município IBGE" AS cod_ibge,
       "Ano da Emenda"::INTEGER AS ano,
       "Tipo de Emenda" AS tipo_emenda,
       "Nome do Autor da Emenda" AS autor,
       "Nome Função" AS area,
       "Valor Empenhado" AS valor_empenhado,
       "Valor Pago" AS valor_pago,
       'https://portaldatransparencia.gov.br/emendas/detalhe?codigoEmenda=' || "Código da Emenda" AS fonte_url
FROM silver_emenda
WHERE "Código Município IBGE" <> 'Sem informação';

------------------------------------------------------------------ Obrasgov
CREATE TEMP TABLE silver_projeto AS
SELECT DISTINCT ON (p->>'$.id_projeto_investimento') p
FROM (SELECT unnest(from_json(content::JSON->'$.payload.data', '["JSON"]')) AS p
      FROM read_text(getvariable('bronze') || '/obrasgov/projeto-investimento/*.json'));

CREATE TEMP TABLE silver_geometria AS
SELECT DISTINCT g->>'$.id_projeto_investimento' AS id_projeto, lpad(g->>'$.cod_ibge', 7, '0') AS cod_ibge
FROM (SELECT unnest(from_json(content::JSON->'$.payload.data', '["JSON"]')) AS g
      FROM read_text(getvariable('bronze') || '/obrasgov/geometria/*.json'))
WHERE g->>'$.sg_uf' = getvariable('uf_sigla') AND g->>'$.cod_ibge' IS NOT NULL;

-- Uma linha por projeto × município (obra que passa por várias cidades aparece em cada uma).
-- valor_previsto é o do projeto inteiro. Situação padronizada num conjunto fechado; valor novo = erro.
CREATE TEMP TABLE gold_obra AS
SELECT pr.p->>'$.id_projeto_investimento' || '/' || g.cod_ibge AS id,
       g.cod_ibge,
       pr.p->>'$.desc_nome' AS descricao,
       CASE lower(pr.p->>'$.situacao')
           WHEN 'cadastrada' THEN 'cadastrada'
           WHEN 'em execução' THEN 'em execução'
           WHEN 'concluída' THEN 'concluída'
           WHEN 'paralisada' THEN 'paralisada'
           WHEN 'inacabada' THEN 'paralisada'  -- obra parada sem conclusão (apareceu em 2026-12)
           WHEN 'cancelada' THEN 'cancelada'
           ELSE error('situação de obra desconhecida: ' || (pr.p->>'$.situacao')) END AS situacao,
       (SELECT sum((v->>'$.vl_investimento_previsto')::DECIMAL(16, 2))
        FROM (SELECT unnest(from_json(pr.p->'$.investimentos_previstos', '["JSON"]')) AS v)) AS valor_previsto,
       coalesce(pr.p->>'$.dt_inicial_efetiva', pr.p->>'$.dt_inicial_prevista')::DATE AS data_inicio,
       -- coordenadas da fonte às vezes vêm sujas ("12.4850123)"): fora do Brasil ou ilegível vira nulo
       CASE WHEN lat BETWEEN -34 AND 6 AND lon BETWEEN -74 AND -32 THEN lat END AS latitude,
       CASE WHEN lat BETWEEN -34 AND 6 AND lon BETWEEN -74 AND -32 THEN lon END AS longitude,
       'https://api-publica.obrasgov.gestao.gov.br/obras/projeto-investimento?id_projeto_investimento='
           || (pr.p->>'$.id_projeto_investimento') AS fonte_url
FROM (SELECT p,
             try_cast(p->'$.pins[0]'->>'$.latitude' AS DECIMAL(9, 6)) AS lat,
             try_cast(p->'$.pins[0]'->>'$.longitude' AS DECIMAL(9, 6)) AS lon
      FROM silver_projeto) pr
JOIN silver_geometria g ON g.id_projeto = pr.p->>'$.id_projeto_investimento';

------------------------------------------------------------------ log de carga
-- Lidas = linhas da fonte no recorte (UF e anos). Rejeitadas = lidas que a regra documentada deixa de fora.
-- Carregadas = linhas na tabela gold (pode agregar várias lidas).
CREATE TEMP TABLE carga_log AS
SELECT * FROM (VALUES
    ('ibge', 'gold.municipio',
     (SELECT count(*) FROM silver_municipio), 0,
     (SELECT count(*) FROM gold_municipio),
     'municípios da UF; população: estimativa do ano ou Censo 2022'),
    ('siconfi', 'gold.gasto_area_ano',
     (SELECT count(*) FROM silver_despesa_funcao), 0,
     (SELECT count(*) FROM gold_gasto_area_ano),
     'DCA Anexo I-E, despesas pagas por função'),
    ('siconfi', 'gold.resumo_municipio_ano',
     (SELECT count(*) FROM silver_despesa_funcao), 0,
     (SELECT count(*) FROM gold_resumo_municipio_ano),
     'agregado de gasto_area_ano por município e ano'),
    ('transparencia', 'gold.transferencia_ano',
     (SELECT count(*) FROM silver_transferencia),
     (SELECT count(*) FROM silver_transferencia WHERE nome_fonte IS NULL),
     (SELECT count(*) FROM gold_transferencia_ano),
     'rejeitadas: fundos estaduais sem município; agregado por tipo e ação'),
    ('transparencia', 'gold.emenda',
     (SELECT count(*) FROM silver_emenda),
     (SELECT count(*) FROM silver_emenda WHERE "Código Município IBGE" = 'Sem informação'),
     (SELECT count(*) FROM gold_emenda),
     'rejeitadas: emendas sem município único (múltiplo ou estadual)'),
    ('obrasgov', 'gold.obra',
     (SELECT count(*) FROM silver_projeto),
     (SELECT count(*) FROM silver_projeto pr
      WHERE NOT EXISTS (SELECT 1 FROM silver_geometria g WHERE g.id_projeto = pr.p->>'$.id_projeto_investimento')),
     (SELECT count(*) FROM gold_obra),
     'rejeitadas: projetos sem município na geometria; uma linha por projeto × município')
) AS t(fonte, tabela, linhas_lidas, linhas_rejeitadas, linhas_carregadas, detalhe);

-- #14 resumo + carga_log, #31 porte, #30 validações também no banco (segunda rede além do pipeline).

ALTER TABLE gold.municipio ADD COLUMN porte TEXT;  -- faixa de população (ver data/README.md)
ALTER TABLE gold.gasto_area_ano ADD COLUMN media_porte_ph NUMERIC(10,2);  -- média ponderada da faixa de porte

CREATE TABLE gold.resumo_municipio_ano (
    cod_ibge            CHAR(7) REFERENCES gold.municipio,
    ano                 SMALLINT,
    populacao           INTEGER,
    total_pago          NUMERIC(16,2),
    total_por_habitante NUMERIC(10,2),
    top_areas           TEXT[],          -- as 3 áreas com maior valor pago, em ordem
    fonte_url           TEXT,
    PRIMARY KEY (cod_ibge, ano)
);

-- Histórico: cada carga acrescenta linhas, nunca apaga. Mostra a data da última atualização.
CREATE TABLE gold.carga_log (
    id                BIGSERIAL PRIMARY KEY,
    fonte             TEXT NOT NULL,
    tabela            TEXT NOT NULL,
    linhas_lidas      INTEGER NOT NULL,
    linhas_rejeitadas INTEGER NOT NULL,
    linhas_carregadas INTEGER NOT NULL,
    detalhe           TEXT,
    carregado_em      TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE gold.municipio
    ADD CONSTRAINT municipio_cod_ibge_7_digitos CHECK (cod_ibge ~ '^[0-9]{7}$'),
    ADD CONSTRAINT municipio_populacao_positiva CHECK (populacao > 0);
ALTER TABLE gold.gasto_area_ano
    ADD CONSTRAINT gasto_valor_nao_negativo CHECK (valor_pago >= 0),
    ADD CONSTRAINT gasto_ano_coerente CHECK (ano BETWEEN 2000 AND 2100);
ALTER TABLE gold.resumo_municipio_ano
    ADD CONSTRAINT resumo_total_nao_negativo CHECK (total_pago >= 0),
    ADD CONSTRAINT resumo_ano_coerente CHECK (ano BETWEEN 2000 AND 2100);
ALTER TABLE gold.transferencia_ano
    ADD CONSTRAINT transferencia_valor_nao_negativo CHECK (valor >= 0),
    ADD CONSTRAINT transferencia_ano_coerente CHECK (ano BETWEEN 2000 AND 2100);
ALTER TABLE gold.emenda
    ADD CONSTRAINT emenda_valores_nao_negativos CHECK (valor_empenhado >= 0 AND valor_pago >= 0),
    ADD CONSTRAINT emenda_ano_coerente CHECK (ano BETWEEN 2000 AND 2100);
ALTER TABLE gold.obra
    ADD CONSTRAINT obra_valor_nao_negativo CHECK (valor_previsto >= 0),
    ADD CONSTRAINT obra_situacao_padronizada
        CHECK (situacao IN ('cadastrada', 'em execução', 'concluída', 'paralisada', 'cancelada'));

CREATE INDEX ON gold.transferencia_ano (cod_ibge, ano);
CREATE INDEX ON gold.carga_log (tabela, carregado_em DESC);

-- As tabelas novas herdam o SELECT do app_reader pelo ALTER DEFAULT PRIVILEGES da V1;
-- o GRANT explícito deixa isso visível e cobre bancos migrados por outro usuário.
GRANT SELECT ON ALL TABLES IN SCHEMA gold TO app_reader;

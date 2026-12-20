-- Contrato do banco (docs/PLANO.md, seção 7). O pipeline escreve em gold; o app só lê.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA gold;
CREATE SCHEMA semantic;

CREATE TABLE gold.municipio (
    cod_ibge    CHAR(7) PRIMARY KEY,
    nome        TEXT NOT NULL,
    uf          CHAR(2) NOT NULL,
    populacao   INTEGER,
    ano_pop     SMALLINT
);

CREATE TABLE gold.gasto_area_ano (
    cod_ibge        CHAR(7) REFERENCES gold.municipio,
    ano             SMALLINT,
    area            TEXT,
    valor_pago      NUMERIC(16,2),
    por_habitante   NUMERIC(10,2),
    media_estado_ph NUMERIC(10,2),
    fonte_url       TEXT,
    PRIMARY KEY (cod_ibge, ano, area)
);

CREATE TABLE gold.transferencia_ano (
    cod_ibge        CHAR(7) REFERENCES gold.municipio,
    ano             SMALLINT,
    tipo            TEXT,
    programa        TEXT,
    valor           NUMERIC(16,2),
    fonte_url       TEXT
);

CREATE TABLE gold.emenda (
    id              BIGSERIAL PRIMARY KEY,
    cod_ibge        CHAR(7) REFERENCES gold.municipio,
    ano             SMALLINT,
    tipo_emenda     TEXT,
    autor           TEXT,
    area            TEXT,
    valor_empenhado NUMERIC(16,2),
    valor_pago      NUMERIC(16,2),
    fonte_url       TEXT
);

CREATE TABLE gold.obra (
    id              TEXT PRIMARY KEY,
    cod_ibge        CHAR(7) REFERENCES gold.municipio,
    descricao       TEXT,
    situacao        TEXT,
    valor_previsto  NUMERIC(16,2),
    data_inicio     DATE,
    latitude        NUMERIC,
    longitude       NUMERIC,
    fonte_url       TEXT
);

CREATE TABLE semantic.glossario (
    id          SERIAL PRIMARY KEY,
    termo       TEXT NOT NULL,
    definicao   TEXT NOT NULL,
    fonte_url   TEXT,
    embedding   vector(1536)   -- ajustar à dimensão do modelo escolhido
);

CREATE INDEX ON gold.municipio (uf, nome);
CREATE INDEX ON gold.emenda (cod_ibge, ano);
CREATE INDEX ON gold.obra (cod_ibge, situacao);

-- Senha vem do placeholder do Flyway (APP_READER_PASSWORD no .env), nunca do repositório.
CREATE ROLE app_reader LOGIN PASSWORD '${app_reader_password}';
GRANT USAGE ON SCHEMA gold, semantic TO app_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA gold, semantic TO app_reader;
-- Tabelas de migrações futuras também ficam legíveis.
ALTER DEFAULT PRIVILEGES IN SCHEMA gold, semantic GRANT SELECT ON TABLES TO app_reader;

# Fatia fina de dados: IBGE + Siconfi → gold no Postgres

**Data:** 2026-12-20 · **Issues:** #4, #5, #8, #9, #10, #12, #13 (parte de dados)

## Objetivo

Substituir a base fictícia da Sprint 01 por dados reais da Bahia (417 municípios, 2023–2025) no contrato do banco (`docs/PLANO.md`, seção 7). O app passa a ler `gold` via JDBC numa sessão em dupla. Esta fatia não altera `app/`.

## Fluxo

```
IBGE (municípios, Censo 2022, estimativas) ─┐
Siconfi DCA Anexo I-E (município × ano) ────┴→ data/bronze/*.json (cru + url + coletado_em)
  → DuckDB (pipeline/transform.sql): silver → gold → data/gold/*.parquet
  → pipeline/load.py: TRUNCATE + COPY numa transação → Postgres gold.*
```

## Decisões

- **Stack:** `uv` + `httpx` + `duckdb` + `psycopg`. As transformações ficam em SQL.
- **Área:** linhas `conta` no formato `NN - Nome` (função) e `coluna = 'Despesas Pagas'`. As subfunções são descartadas.
- **População:** usa a estimativa do ano. Se ela não existir, usa o ano mais recente anterior (por exemplo, o Censo 2022 para 2023). `gold.municipio` guarda a população mais recente e `ano_pop`.
- **Per capita:** `round(valor_pago / populacao_do_ano, 2)`.
- **Média do estado:** é ponderada (Σ valor / Σ população dos municípios que declararam a área no ano), e não a média simples dos per capita.
- **Fonte:** `fonte_url` é a URL exata da consulta ao Siconfi.
- **Sem DCA no ano:** o município fica sem linhas. O app deve responder que o dado está indisponível.
- **Duplicatas:** não há deduplicação silenciosa. A PK do Postgres rejeita a carga e o teste falha.
- **Carga:** recarga completa e idempotente. O pipeline escreve com o usuário dono do banco, e o app lê com `app_reader` (somente SELECT).
- **Coleta:** pode ser retomada (pula arquivos que já existem), com 4 conexões e backoff exponencial em 429/5xx.

## Verificação

- `make test` (offline): amostra real gravada (Salvador e Feira, 2024–2025). Confere área, código de 7 dígitos, per capita, média ponderada, ausência de duplicatas e de valores negativos, e a fonte.
- `make e2e` (rede + Docker): sobe o Postgres, roda a migração Flyway V1, coleta, transforma e carrega. Depois confere 417 municípios, saúde e educação de Salvador nos 3 anos, valor de saúde 2025 igual ao Siconfi, ausência de nulos, per capita consistente, recarga idempotente e `app_reader` sem permissão de escrita.

## Ampliação: todo o lado de dados

Depois da fatia fina, entraram as demais issues de dados. As regras completas estão em `data/README.md`.

- **#14:** `gold.resumo_municipio_ano` (total, per capita e 3 maiores áreas) e `gold.carga_log` (histórico por fonte: lidas, rejeitadas e carregadas).
- **#20 e #21:** normalizador Rust para os CSVs do Portal (Latin-1 com `;`, valor pt-BR para Decimal, data para Date, erro informando a linha). O benchmark está em `docs/benchmark.md`.
- **#22 e #23:** downloads do Portal sem chave (36 meses de transferências, emendas e convênios). As transferências têm o município casado pelo nome normalizado, com a tabela de alias `pipeline/municipio_alias.csv` (2 casos). Um nome sem casamento faz a carga falhar.
- **#29:** Obrasgov pela API pública nova (`api-publica.obrasgov.gestao.gov.br/obras`, porque a antiga responde 503). Há uma linha por projeto × município, a situação segue um conjunto fechado e coordenadas sujas viram nulas.
- **#30:** validações no pipeline (falham alto) e `CHECK` no banco (migração V2).
- **#31:** faixas de porte do IBGE e `media_porte_ph` ponderada.
- **#39:** `data/README.md` e `make tudo` do zero, que gera o `.env` sozinho.
- **CI:** `.github/workflows/dados.yml` roda os testes offline, as migrações e a carga da amostra.

## Fora do escopo

Glossário com embeddings (#24 e #25, dela) e a troca de `GastoTools` para JDBC (#15, #16 e #18, em dupla).

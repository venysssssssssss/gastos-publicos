# Pipeline de dados — Pra Onde Foi?

Coleta dados públicos da Bahia (2023–2025), padroniza tudo pelo código IBGE do município e grava as tabelas `gold` no Postgres. O app só lê essas tabelas, com o usuário `app_reader`.

## Como rodar

Pré-requisitos: Docker, [uv](https://docs.astral.sh/uv/), Rust (`cargo`) e internet.

```bash
cd data
make tudo    # do zero: .env, Postgres + Flyway, coleta, normalização, transformação, carga e checagens
make test    # testes offline (Python com amostra real gravada + Rust)
```

`make tudo` cria o `../.env` com senhas aleatórias se ele não existir. Se a porta 5432 já estiver ocupada, mude `POSTGRES_PORT` no `.env`.

Etapas avulsas: `make db`, `make coletar`, `make normalizar`, `make transformar`, `make carregar`, `make e2e` e `make benchmark`.

A primeira coleta baixa cerca de 1.250 respostas do Siconfi, 36 ZIPs mensais de transferências, emendas, convênios e cerca de 350 páginas do Obrasgov. Leva de 20 a 30 minutos, a maior parte no Siconfi. Todo coletor pode ser retomado: o que já foi baixado é pulado. Se uma API falhar, rode de novo.

## Fontes

| Fonte | O que vem | Como | Chave |
|---|---|---|---|
| IBGE | Municípios da UF, Censo 2022 e estimativas de população | API de localidades e SIDRA (agregados 4709 e 6579) | não |
| Siconfi (Tesouro) | Despesa por função (DCA Anexo I-E), por município e ano | `apidatalake.tesouro.gov.br` | não |
| Portal da Transparência (CGU) | Transferências (mensal), emendas parlamentares e convênios | Arquivos de download em ZIP (CSV Latin-1 `;`) | não |
| Obrasgov.br (MGI) | Projetos de investimento e geometrias (município, coordenadas) | `api-publica.obrasgov.gestao.gov.br/obras` | não |

Os downloads do Portal da Transparência não precisam da chave da API, então `TRANSPARENCIA_API_KEY` não é usada.

## Camadas

```
bronze/            dado bruto como veio (JSON com url + coletado_em, ZIPs do Portal)
bronze/transparencia/parquet/   CSVs do Portal já normalizados pelo Rust
     │  pipeline/transform.sql (DuckDB): silver → gold, mais validações em pipeline/transform.py
gold/*.parquet     tabelas prontas + carga_log
     │  pipeline/load.py: TRUNCATE + COPY numa transação só
Postgres gold.*    contrato do banco (db/migrations, Flyway)
```

- **Normalizador Rust** (`normalizer/`): converte Latin-1 (ou UTF-8) com `;` para Parquet. Colunas com "VALOR" no nome viram `Decimal(18,2)` e colunas com "DATA" viram `Date`. Valor fora do formato interrompe e informa a linha. Uso: `normalizer <entrada.csv | -> <saida.parquet>`.
- **Validações** (#30): o pipeline para com erro e nada é carregado se alguma falhar.
  - Código IBGE com 7 dígitos e existente em `municipio`.
  - População positiva.
  - Valores ≥ 0.
  - Ano dentro do recorte.
  - Todo nome de município casado com o IBGE.

  As mesmas regras existem como `CHECK` no banco (migração V2), como segunda rede.
- **`gold.carga_log`**: a cada carga, registra por fonte e tabela as linhas lidas, rejeitadas (pela regra documentada no campo `detalhe`) e carregadas, com a data. É o histórico de cargas e serve para mostrar a data da última atualização.

## Tabelas gold e regras

| Tabela | Regra |
|---|---|
| `municipio` | 417 municípios. População mais recente (`ano_pop`) e `porte`. |
| `gasto_area_ano` | Despesa paga por função (subfunções ficam de fora). Per capita usa a população do ano: a estimativa do ano ou, sem ela, a mais recente anterior (2023 → Censo 2022). `media_estado_ph` e `media_porte_ph` são médias ponderadas: Σ valor / Σ população, por área e ano. |
| `resumo_municipio_ano` | Total pago, per capita e `top_areas` (as 3 áreas com mais gasto). |
| `transferencia_ano` | Repasses federais à prefeitura e aos seus fundos (favorecido "Administração Pública Municipal" ou "Administração Pública"), somados por ano, tipo e ação (`programa` = nome da ação, como FPM ou FUNDEB). `tipo`: "obrigatória" para Constitucionais e Royalties, "legal, voluntária ou específica" para o resto. Categoria nova faz a carga falhar. |
| `emenda` | Emendas com município de aplicação definido. `fonte_url` aponta para o detalhe da emenda no Portal. |
| `obra` | Uma linha por projeto × município (`id` = `projeto/cod_ibge`). `valor_previsto` é o do projeto inteiro. A situação segue um conjunto fechado (veja abaixo). Coordenada ilegível ou fora do Brasil fica nula. |

### Faixas de porte (#31)

São as classes de tamanho da população usadas pelo IBGE: até 5 mil, 5 a 10 mil, 10 a 20 mil, 20 a 50 mil, 50 a 100 mil, 100 a 500 mil e mais de 500 mil habitantes. O porte em `gasto_area_ano` usa a população do mesmo ano do gasto.

### Situação das obras (#29)

| Obrasgov | gold |
|---|---|
| Cadastrada | cadastrada |
| Em execução | em execução |
| Concluída | concluída |
| Paralisada, Inacabada | paralisada |
| Cancelada | cancelada |

Situação nova na fonte faz a carga falhar até ser mapeada aqui e em `pipeline/transform.sql`.

### Nomes de município entre fontes (#23)

As transferências trazem o código SIAFI e o nome do município, mas não o código IBGE. O casamento é feito pelo nome normalizado (sem acento, maiúsculo, só letras e dígitos). Os casos que não casam ficam em `pipeline/municipio_alias.csv`, com o motivo:

| Nome na fonte | Nome no IBGE |
|---|---|
| MUQUEM DE SAO FRANCISCO | Muquém do São Francisco |
| SANTA TERESINHA | Santa Terezinha |

Com essa tabela, nenhum nome fica sem casar. Se aparecer um nome novo sem casamento, a carga para e lista o nome.

## Limitações conhecidas

- **Siconfi**: município que não entregou a DCA no ano fica sem linhas (6 ou 7 respostas vazias em 2023–2025, conforme o dia da coleta). O app deve responder que o dado está indisponível.
- **Emendas**: cerca de 75% das emendas da BA no recorte são "Múltiplo" ou estaduais, sem uma cidade só, e ficam de fora (contadas como rejeitadas no `carga_log`).
- **Transferências**: repasses a fundos estaduais não têm município e ficam de fora. Os estornos (valores negativos) entram na soma anual.
- **Obras**: projetos sem município na geometria ficam de fora. Em obras que passam por várias cidades, o `valor_previsto` se repete em cada cidade, então não some esse valor entre municípios.
- **Convênios**: ficam só no bronze, porque o contrato do banco ainda não tem tabela para eles.
- **População de 2023**: não há estimativa do IBGE para 2023, então usa o Censo 2022.

Benchmark do normalizador: [docs/benchmark.md](../docs/benchmark.md).

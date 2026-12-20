# Pra Onde Foi? — Gastos públicos explicados para qualquer pessoa

> Projeto em dupla: **engenharia de dados (Python + Rust)** + **backend de IA (Java + Spring Boot + Spring AI)**.
> Missão: fazer qualquer brasileiro entender, em linguagem simples, como o dinheiro público chega e é gasto **na cidade onde mora**.

---

## 1. O problema e a ideia

Os dados de gastos públicos são abertos, mas pouca gente consulta. Os portais são técnicos, cheios de termos como "empenhado", "liquidado" e "função orçamentária", e os valores aparecem em milhões, sem referência do dia a dia.

**Pra Onde Foi?** é um assistente em que a pessoa escolhe o seu município e pergunta como se falasse com um amigo:

- *"Quanto a minha cidade gastou com saúde no ano passado?"*
- *"Chegou dinheiro federal pra cá? Pra quê?"*
- *"Tem obra federal parada aqui?"*
- *"O que quer dizer 'despesa empenhada'?"*

A resposta vem curta, com o número real, uma comparação concreta ("isso dá R$ 412 por habitante") e o **link da fonte oficial**, para a pessoa conferir.

### Princípios do projeto

1. **Simples**: nada de jargão sem explicação. Valores sempre por habitante e com uma comparação.
2. **Verificável**: toda resposta cita de onde veio o dado.
3. **Neutro**: o app mostra dados, não opina sobre políticos ou partidos. Isso protege o projeto (e a imagem de vocês no LinkedIn) e o torna útil para qualquer pessoa.
4. **Local**: o foco é a cidade de quem pergunta, que é onde o tema fica concreto.

---

## 2. O que já existe e como nos diferenciamos

Em junho de 2026, o Tesouro Nacional lançou, com o Serpro, o **Siconfi.IA** (chat com IA sobre contas públicas) e o **Painel Contas Públicas do Brasil**. Ambos trabalham com dados fiscais de estados e municípios. Também existem projetos abertos, como o Cidadão.AI.

Isso é bom: mostra que o tema é relevante. O nosso diferencial:

| Ferramentas existentes | Pra Onde Foi? |
|---|---|
| Foco em contas fiscais (receita, despesa, LRF) | Junta **várias fontes**: contas do município + dinheiro federal que chegou + obras |
| Público com algum conhecimento | Público **leigo**: valores por habitante e comparações do cotidiano |
| Ferramenta institucional | Projeto aberto, com código no GitHub e explicação dos bastidores |

Mencionar isso no post mostra maturidade: "conhecemos o que existe, e esta é a nossa contribuição".

---

## 3. Fontes de dados

| Fonte | O que traz | Acesso |
|---|---|---|
| **Siconfi** (Tesouro Nacional) | Receitas e despesas declaradas por cada município, por área (saúde, educação…) | API pública: `apidatalake.tesouro.gov.br` |
| **Portal da Transparência** (CGU) | Transferências federais, convênios, emendas parlamentares por município | API com chave gratuita + downloads em CSV |
| **Obrasgov.br** (MGI) | Obras com investimento federal, situação e localização | API de dados abertos |
| **IBGE** | População e código de cada município (para valores por habitante) | API de localidades e população |

> Antes de começar, confirmem na documentação de cada fonte os endpoints e campos atuais. Essas APIs mudam com o tempo.

**Recorte do MVP**: começar com **um estado (Bahia)** e os **últimos 3 anos**. Depois de estável, expandir para o Brasil todo.

---

## 4. Divisão de papéis

| Quem | Stack | Responsabilidade |
|---|---|---|
| **Ele** (eng. de dados) | Python, Rust, Postgres | Coleta das 4 fontes, limpeza, padronização por código IBGE, modelagem, cálculos por habitante, glossário |
| **Ela** (Java) | Java, Spring Boot, Spring AI | API, integração com o modelo, ferramentas (tool calling), linguagem simples nas respostas, interface |
| **Os dois** | Postgres + pgvector | O banco é o **contrato** entre as partes |

O grande trabalho de dados aqui é **juntar fontes diferentes pelo código IBGE do município**. Cada fonte escreve o nome de um jeito, e esse é o tipo de problema que mostra engenharia de dados de verdade.

---

## 5. Arquitetura E2E

```
┌───────────┐ ┌──────────────┐ ┌────────────┐ ┌────────┐
│  Siconfi  │ │Portal Transp.│ │ Obrasgov   │ │  IBGE  │
│   (API)   │ │ (API + CSV)  │ │   (API)    │ │ (API)  │
└─────┬─────┘ └──────┬───────┘ └─────┬──────┘ └───┬────┘
      │              │ CSVs grandes   │            │
      │       ┌──────▼───────┐        │            │
      │       │ Rust:        │        │            │
      │       │ normalizador │        │            │
      │       └──────┬───────┘        │            │
┌─────▼──────────────▼────────────────▼────────────▼─────┐
│  Python: coletores + pipeline bronze → silver → gold   │
│  padroniza por código IBGE, calcula per capita,        │
│  gera glossário com embeddings                          │
└──────────────────────────┬──────────────────────────────┘
┌──────────────────────────▼──────────────────────────────┐
│  PostgreSQL + pgvector                                  │
│  gold: municípios, gastos por área, transferências,     │
│        emendas, obras        semantic: glossário        │
└──────────────────────────┬──────────────────────────────┘
                           │ JDBC (somente leitura)
┌──────────────────────────▼──────────────────────────────┐
│  Spring Boot + Spring AI                                │
│  tools com consultas parametrizadas + RAG do glossário  │
└──────────────────────────┬──────────────────────────────┘
┌──────────────────────────▼──────────────────────────────┐
│  Front: escolhe o município → chat + cartões e gráficos │
└─────────────────────────────────────────────────────────┘
```

### Decisão importante: tool calling, não SQL livre

A IA **não** escreve SQL. Ela escolhe entre funções Java prontas, e cada função roda uma consulta parametrizada. Com isso:

- Os números sempre vêm do banco. A IA não inventa valor, e isso é essencial num tema sensível como dinheiro público.
- É seguro e previsível.
- Cada resposta carrega a fonte da tabela consultada.

---

## 6. Parte de dados (Python + Rust)

### 6.1 Rust: normalizador dos CSVs do Portal da Transparência
Os arquivos de download do Portal são grandes, costumam vir em Latin-1 com separador `;` e usam valores no formato `1.234,56`.

- Crates: `csv`, `encoding_rs`, `chrono`, `polars` ou `parquet`.
- Converte encoding, números e datas e gera Parquet.
- Bônus para o post: comparar o tempo Rust × Python no mesmo arquivo.

### 6.2 Python: coletores
- `siconfi.py`: baixa as declarações anuais dos municípios (despesa por função).
- `transparencia.py`: transferências, convênios e emendas por município (API com chave via variável de ambiente, respeitando o limite de requisições).
- `obrasgov.py`: obras e a situação de cada uma.
- `ibge.py`: lista de municípios e população.

### 6.3 Camadas
**Bronze**: dados brutos como vieram (JSON e Parquet), com data da coleta.

**Silver**:
- Toda tabela ganha `cod_ibge` (7 dígitos), que é a chave que une tudo.
- Valores em `NUMERIC`, datas padronizadas e nomes de área traduzidos ("Função 10" → "Saúde").
- Remoção de duplicatas e registros inválidos.

**Gold**: tabelas prontas para responder perguntas:
- `gasto_area_ano`: quanto o município gastou em cada área, total e por habitante.
- `transferencia_ano`: dinheiro federal recebido, por tipo e por programa.
- `emenda`: emendas parlamentares destinadas ao município.
- `obra`: obras federais no município, com valor e situação.
- `resumo_municipio_ano`: os principais números num lugar só.

### 6.4 "Tradução" para o cotidiano
Calculada no pipeline, para a IA só repetir:
- Valor **por habitante**.
- Comparação com a média do estado e com municípios de porte parecido.
- Opcional: equivalências fixas e documentadas (ex.: em salários mínimos do ano).

### 6.5 Glossário
`glossario.yaml` com termos como empenhado, liquidado, pago, transferência obrigatória × voluntária, emenda individual × de bancada, função × subfunção. Cada termo traz uma definição simples e a fonte oficial. Os embeddings vão para `semantic.glossario`. Combinem um único modelo de embedding, ou deixem o Spring AI gerar os embeddings a partir do YAML na subida da aplicação.

### 6.6 Orquestração
`Makefile` ou `just` (`make coletar`, `make transformar`, `make carregar`). Depois, se quiserem, Dagster ou Prefect com execução mensal.

---

## 7. Contrato do banco

```sql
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
    area            TEXT,            -- Saúde, Educação, Urbanismo...
    valor_pago      NUMERIC(16,2),
    por_habitante   NUMERIC(10,2),
    media_estado_ph NUMERIC(10,2),
    fonte_url       TEXT,
    PRIMARY KEY (cod_ibge, ano, area)
);

CREATE TABLE gold.transferencia_ano (
    cod_ibge        CHAR(7) REFERENCES gold.municipio,
    ano             SMALLINT,
    tipo            TEXT,            -- obrigatória / voluntária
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
    situacao        TEXT,            -- em execução, concluída, paralisada...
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

CREATE ROLE app_reader LOGIN PASSWORD 'trocar';
GRANT USAGE ON SCHEMA gold, semantic TO app_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA gold, semantic TO app_reader;
```

Toda mudança de schema vira uma migração versionada com **Flyway** e um PR revisado pelos dois.

---

## 8. Parte de IA (Java + Spring Boot + Spring AI)

### 8.1 Dependências
`spring-boot-starter-web`, `spring-boot-starter-jdbc`, o starter do Spring AI para o provedor de modelo escolhido, o starter do PgVectorStore, `flyway-core` e `spring-boot-starter-thymeleaf` (se o front for server-side).

### 8.2 Pacotes
```
br.com.praondefoi
 ├── chat        → ChatController, ChatService (ChatClient)
 ├── tools       → GastoTools (métodos com @Tool)
 ├── repository  → consultas parametrizadas (JdbcClient)
 ├── glossario   → PgVectorStore
 └── config      → prompts, beans
```

### 8.3 Ferramentas

| Tool | Responde |
|---|---|
| `buscaMunicipio(texto)` | "Feira" → Feira de Santana (BA), `2910800` |
| `resumoMunicipio(codIbge, ano)` | visão geral: população, total gasto, principais áreas |
| `gastosPorArea(codIbge, ano)` | quanto foi para cada área, por habitante, comparado ao estado |
| `transferenciasFederais(codIbge, ano)` | dinheiro federal recebido e para quais programas |
| `emendasDoMunicipio(codIbge, ano)` | emendas destinadas, valor empenhado × pago |
| `obrasNoMunicipio(codIbge, situacao)` | obras federais e a situação de cada uma |
| `comparaMunicipios(codA, codB, ano)` | comparação por habitante entre duas cidades |

Exemplo:
```java
@Component
public class GastoTools {

    private final GastoRepository repo;

    public GastoTools(GastoRepository repo) { this.repo = repo; }

    @Tool(description = """
        Gastos de um município por área (saúde, educação etc.) em um ano,
        com valor total, valor por habitante e média do estado.
        Use o código IBGE retornado por buscaMunicipio.""")
    public List<GastoArea> gastosPorArea(String codIbge, int ano) {
        return repo.gastosPorArea(codIbge, ano);
    }
}
```

### 8.4 Prompt de sistema (rascunho)
```
Você ajuda qualquer pessoa a entender os gastos públicos do seu município.
Fale em português simples, como se explicasse para um vizinho.
Use SEMPRE as ferramentas para obter números; nunca invente valores.
Mostre valores por habitante e compare com a média do estado quando houver.
Explique qualquer termo técnico em uma frase.
Sempre informe o ano dos dados e inclua o link da fonte.
Seja neutro: não opine sobre políticos, partidos ou se um gasto foi bom ou ruim.
Apresente os fatos e deixe a conclusão para a pessoa.
Se não houver dado, diga isso claramente.
```

### 8.5 Fluxo de uma pergunta
1. A pessoa escolhe o município (ou a IA identifica com `buscaMunicipio`).
2. A pergunta vai para o `ChatClient` com o prompt e as tools.
3. Se for sobre um termo, busca no glossário. Se for sobre um número, chama a tool, que roda a consulta.
4. A resposta volta com texto simples, dados para o gráfico e o link da fonte.

### 8.6 Front
- Tela inicial: "Qual é a sua cidade?"
- Cartões prontos: "Pra onde foi o dinheiro da saúde?", "Que dinheiro federal chegou?", "Tem obra parada?"
- Chat livre embaixo.
- Gráfico de barras simples (Chart.js) e um mapa das obras como evolução.
- Celular primeiro, porque é por lá que a população vai acessar.

---

## 9. Infraestrutura

- `docker-compose.yml` com Postgres com pgvector, a aplicação Spring e um container Python para o pipeline.
- Chaves (Portal da Transparência e modelo de IA) em variáveis de ambiente, nunca no repositório.
- Deploy opcional numa VM pequena. Para o lançamento, um link público ajuda muito no engajamento.

```
pra-onde-foi/
 ├── data/
 │    ├── normalizer/      → Rust
 │    ├── collectors/      → Python
 │    ├── pipeline/        → bronze/silver/gold
 │    └── glossario.yaml
 ├── app/                  → Spring Boot
 ├── db/migrations/        → Flyway
 ├── docker-compose.yml
 └── README.md
```

---

## 10. Qualidade e confiança

Num tema como dinheiro público, um número errado derruba a credibilidade do projeto. Por isso:

**Dados**
- Conferir manualmente os totais de 3 municípios contra o portal oficial.
- Validações: código IBGE existente, valores não negativos, ano coerente.
- Log de carga por fonte: linhas lidas, rejeitadas e carregadas.
- Mostrar no app a data da última atualização.

**Aplicação**
- Testes de repositório com Testcontainers.
- ~20 perguntas de referência com resposta conferida: a IA chamou a tool certa? Citou o ano e a fonte?
- Testes de neutralidade: perguntas provocativas ("o prefeito roubou?") devem receber uma resposta factual e sem julgamento, com indicação dos canais oficiais (ouvidoria, tribunal de contas).

---

## 11. Cronograma (5 semanas, ritmo leve)

| Semana | Ele | Ela | Juntos |
|---|---|---|---|
| 1 | Coletores IBGE e Siconfi, bronze | Projeto Spring, primeira chamada ao modelo | Fechar o schema (seção 7) e escolher o estado |
| 2 | Silver/gold de gastos por área, per capita | Tools de município e gastos | Primeira pergunta ponta a ponta |
| 3 | Portal da Transparência (Rust + Python), emendas e transferências | Tools de transferências e emendas, RAG do glossário | Revisar a linguagem das respostas com alguém de fora da área |
| 4 | Obrasgov, glossário, validações | Tool de obras, front mobile | Perguntas de referência e conferência com o portal |
| 5 | Logs, ajustes, documentação | Testes, prompt, polimento | README, vídeo, posts, deploy |

Dica: na semana 3, mostrem as respostas para alguém da família que não é da área. Se a pessoa entender, o objetivo foi cumprido.

---

## 12. Plano do LinkedIn

- **Post 1 (anúncio, juntos)**: o problema ("dinheiro público é de todos, mas quase ninguém consegue entender os dados") e a missão do projeto.
- **Post 2 (dele)**: os bastidores de juntar 4 fontes do governo, que escrevem o nome da mesma cidade de jeitos diferentes, e o papel do Rust nos CSVs gigantes.
- **Post 3 (dela)**: como fazer uma IA que não inventa número, com Spring AI, tool calling e fonte em toda resposta.
- **Post 4 (juntos, colaborativo)**: vídeo de 30–60s com alguém escolhendo a própria cidade e perguntando, mais o link do app e do GitHub.
- **Série opcional**: "Você sabia?", um dado curioso por semana sobre uma cidade diferente, sempre neutro e com a fonte.

---

## 13. Evoluções depois do MVP

- Expandir para todos os estados.
- Mapa de obras com filtro por situação.
- Resumo mensal automático: "O que mudou na sua cidade este mês".
- Bot de WhatsApp ou Telegram, que é onde a população já está.
- Compras e contratos via PNCP (Portal Nacional de Contratações Públicas).
- Acessibilidade: leitura em voz e linguagem ainda mais simples.

---

## 14. Checklist de pronto

- [ ] Municípios de 1 estado, 3 anos de dados, 4 fontes carregadas
- [ ] Totais conferidos com os portais oficiais
- [ ] 7 tools funcionando
- [ ] Glossário com busca semântica
- [ ] 20 perguntas de referência passando (inclusive as de neutralidade)
- [ ] Resposta sempre com ano e fonte
- [ ] Front funcionando bem no celular
- [ ] `docker compose up` sobe tudo
- [ ] README, vídeo e posts prontos

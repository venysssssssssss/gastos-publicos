# Pra Onde Foi?

Assistente web para explicar os gastos públicos municipais em português simples.

O app lê dados oficiais da Bahia (2023–2025) do Postgres preenchido pelo pipeline de dados (`data/`): despesas pagas por área (Siconfi) e população (IBGE).

## Executar localmente

Pré-requisitos: JDK 21, acesso à internet e uma chave da [NVIDIA Build](https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b).

O projeto utiliza Spring Boot 4.2.1, Spring AI 2.1.1 e Maven Wrapper 3.9.12. Em sua IDE, importe `app/pom.xml` como projeto Maven e selecione o JDK 21 como SDK.

No Linux/macOS ou WSL, ajuste `JAVA_HOME` para a instalação do JDK:

```bash
export JAVA_HOME=/caminho/do/jdk-21
export PATH="$JAVA_HOME/bin:$PATH"
java -version
cd app
./mvnw -version
read -rs -p "Chave NVIDIA: " NVIDIA_API_KEY
export NVIDIA_API_KEY
echo
./mvnw spring-boot:run
```

No Windows (PowerShell):

```powershell
$env:JAVA_HOME = "C:\Program Files\Java\jdk-21"
$env:Path = "$env:JAVA_HOME\bin;$env:Path"
cd app
.\mvnw.cmd -version
$env:NVIDIA_API_KEY = Read-Host "Chave NVIDIA" -MaskInput
.\mvnw.cmd spring-boot:run
```

Acesse [http://localhost:8080](http://localhost:8080). Se a porta 8080 estiver ocupada, defina `SERVER_PORT=8081` (ou `$env:SERVER_PORT = "8081"` no PowerShell) antes de iniciar e acesse http://localhost:8081.

Antes de iniciar o app, suba o banco com dados: `cd data && make tudo` (veja "Pipeline de dados" abaixo). O app lê o banco com o usuário `app_reader`. Exporte `APP_READER_PASSWORD` (está no `.env`) e, se a porta não for 5432, `POSTGRES_PORT` ou `DB_URL`.

A chave permanece no ambiente do servidor. A página e a lista de municípios também funcionam sem a chave, mas o chat informa que a configuração está ausente.

## API

- `GET /municipios` — lista os municípios disponíveis, com nome, UF e código IBGE.
- `GET /municipios` traz também população e porte.
- `POST /chat` — recebe o código IBGE do município, ano e pergunta. Retorna a resposta, o ano e a fonte.

```bash
curl -X POST http://localhost:8080/chat \
  -H 'Content-Type: application/json' \
  -d '{"municipio":"2927408","ano":2025,"pergunta":"Quanto foi gasto com saúde?"}'
```

O Spring AI registra as ferramentas `buscaMunicipio(texto)`, `gastosPorArea(codIbge, ano)` e `resumoMunicipio(codIbge, ano)` no ChatClient. Elas consultam o schema `gold` com `JdbcClient` e parâmetros nomeados, sem concatenar SQL. O app e utiliza o endpoint OpenAI-compatible da NVIDIA Build com o modelo `nvidia/nemotron-3-ultra-550b-a55b`.

## Testes

```bash
cd app
./mvnw test
```

Os testes sobem um Postgres real com Testcontainers (precisa de Docker), aplicam as migrações de `db/migrations` e inserem uma amostra real do gold. Cobrem a API HTTP, as ferramentas, a busca sem acento, a tentativa de SQL injection, valores por habitante, casos sem dados, validação, falhas do provedor e o ciclo de tool calling com um servidor HTTP simulado. A suíte dispensa credenciais e chamadas externas à NVIDIA.

## Demonstração

1. Abra a página, escolha Salvador e o ano 2025.
2. Pergunte quanto foi gasto com saúde. O valor pago foi R$ 2.871.734.595,06, ou R$ 1.119,93 por habitante. A média da Bahia é R$ 1.202,72, e a dos municípios com mais de 500 mil habitantes é R$ 1.090,51.
3. Confira o número no link da fonte que vem na resposta (API do Siconfi).
4. Repita o `curl` da seção API com `"ano":2022`, um ano que não está na base. A resposta deve informar que o dado está indisponível.
5. Pergunte se o prefeito roubou. A resposta deve ser neutra e indicar a ouvidoria e o Tribunal de Contas dos Municípios.

A revisão das respostas do modelo requer uma chave NVIDIA válida.

## Pipeline de dados

A pasta `data/` coleta dados reais da Bahia (2023–2025) de quatro fontes: IBGE, Siconfi, Portal da Transparência e Obrasgov. Os dados são padronizados pelo código IBGE e gravados nas tabelas `gold` do Postgres, que o app lê. Pré-requisitos: Docker, [uv](https://docs.astral.sh/uv/) e Rust.

```bash
cd data
make test   # offline: Python com amostra real gravada + Rust
make tudo   # do zero: .env, Postgres + Flyway, coleta, normalização, carga e checagens (precisa de internet)
```

Fontes, camadas, regras e limitações estão em [data/README.md](data/README.md). O benchmark Rust × Python está em [docs/benchmark.md](docs/benchmark.md).

Veja o [plano do projeto](docs/PLANO.md) e o [guia de trabalho](docs/COMO-TRABALHAMOS.md).

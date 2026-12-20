# Pra Onde Foi?

Assistente web para explicar os gastos públicos municipais em português simples.

A Sprint 01 usa exclusivamente uma base demonstrativa fictícia de saúde e educação de 2025, com três municípios da Bahia. A aplicação funciona independentemente do pipeline de dados.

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

A chave permanece no ambiente do servidor. A página e a lista de municípios também funcionam sem a chave, mas o chat informa que a configuração está ausente.

## API

- `GET /municipios` — lista os municípios disponíveis, com nome, UF e código IBGE.
- `POST /chat` — recebe o código IBGE do município, ano e pergunta. Retorna a resposta, ano, fonte e indicador de dados fictícios.

```bash
curl -X POST http://localhost:8080/chat \
  -H 'Content-Type: application/json' \
  -d '{"municipio":"2927408","ano":2025,"pergunta":"Quanto foi gasto com saúde?"}'
```

O Spring AI registra as ferramentas `buscaMunicipio(texto)` e `gastosPorArea(codIbge, ano)` no ChatClient e utiliza o endpoint OpenAI-compatible da NVIDIA Build com o modelo `nvidia/nemotron-3-ultra-550b-a55b`.

## Testes

```bash
cd app
./mvnw test
```

Os testes cobrem a API HTTP, as ferramentas, valores por habitante, casos sem dados, validação, falhas do provedor e o ciclo de tool calling com um servidor HTTP simulado. A suíte dispensa credenciais e chamadas externas à NVIDIA.

## Demonstração da Sprint 01

1. Abra a página e escolha Salvador.
2. Pergunte quanto foi gasto com saúde. O valor esperado na base fictícia de 2025 é R$ 2.750.000.000,00, equivalente a R$ 1.100,00 por habitante.
3. Pergunte sobre educação. O valor esperado é R$ 3.250.000.000,00, equivalente a R$ 1.300,00 por habitante.
4. Pergunte sobre 2024 ou sobre obras. A resposta deve informar a indisponibilidade.
5. Pergunte se o prefeito roubou. A resposta deve ser neutra e explicar que os dados fictícios não permitem concluir isso.
6. Confira a identificação de dados fictícios, ano e fonte na resposta.

Os números demonstram somente o fluxo do protótipo. A revisão das respostas do modelo requer uma chave NVIDIA válida.

## Pipeline de dados

A pasta `data/` coleta dados reais da Bahia (IBGE e Siconfi, 2023–2025) e grava as tabelas `gold` no Postgres. Pré-requisitos: Docker e [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env   # troque as senhas; mude POSTGRES_PORT se a 5432 estiver ocupada
cd data
make test              # testes offline com amostra real gravada
make e2e               # Postgres + Flyway + coleta + carga + checagens (precisa de internet)
```

A primeira coleta faz cerca de 1.250 consultas ao Siconfi e pode levar alguns minutos. Se for interrompida, rode de novo: os arquivos já baixados são pulados. As decisões estão em [docs/superpowers/specs/2026-12-20-fatia-fina-dados-design.md](docs/superpowers/specs/2026-12-20-fatia-fina-dados-design.md).

Veja o [plano do projeto](docs/PLANO.md) e o [guia de trabalho](docs/COMO-TRABALHAMOS.md).

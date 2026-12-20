# Sprint 01 — Protótipo funcional do Pra Onde Foi?

**Duração:** 1 semana
**Responsável:** @suh-a
**Objetivo:** entregar uma aplicação web integrada à IA, utilizando dados simulados e funcionando independentemente do pipeline de dados.

## Fase 1 — Ambiente e estrutura

**Dia 1**

### Task 01 — Configurar ambiente

- [x] Instalar ou configurar JDK 21.
- [x] Configurar `JAVA_HOME`.
- [x] Validar Java e Maven.
- [ ] Configurar IDE.

### Task 02 — Inicializar backend

- [x] Criar projeto na pasta `app/`.
- [x] Configurar Spring Boot 4.2.1 e Spring AI 2.1.1.
- [x] Adicionar Spring Web, Validation e Spring AI.
- [x] Configurar Maven Wrapper.
- [x] Executar aplicação localmente.

[Documentação Spring AI](https://docs.spring.io/spring-ai/reference/get-started/project-setup.html)

## Fase 2 — Integração com IA

**Dia 2**

### Task 03 — Configurar NVIDIA Build

- [ ] Obter chave da API.
- [ ] Configurar variável `NVIDIA_API_KEY`.
- [x] Integrar Spring AI ao endpoint da NVIDIA.
- [x] Utilizar `nvidia/nemotron-3-ultra-550b-a55b`, disponível para prototipagem e com suporte a tool calling e português brasileiro.
- [ ] Validar primeira resposta do modelo.

[Modelo NVIDIA](https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b/modelcard) · [Integração Spring AI](https://docs.spring.io/spring-ai/reference/integrations/models/openai/chat.html)

### Task 04 — Criar API de chat

- [x] Implementar `ChatController`.
- [x] Implementar `ChatService` com `ChatClient`.
- [x] Criar endpoint `POST /chat` com município, ano e pergunta.
- [x] Validar entradas.
- [x] Tratar falhas, indisponibilidade e limites da API.

## Fase 3 — Dados simulados e tool calling

**Dia 3**

### Task 05 — Criar dados demonstrativos

- [x] Preparar exemplos de municípios da Bahia.
- [x] Simular gastos com saúde e educação em 2025.
- [x] Incluir valores totais e por habitante.
- [x] Identificar todos os valores como fictícios.

### Task 06 — Implementar tools

- [x] `buscaMunicipio(texto)`.
- [x] `gastosPorArea(codIbge, ano)`.
- [x] Criar resposta para dados inexistentes.
- [x] Registrar tools no `ChatClient`.
- [ ] Validar chamadas reais das ferramentas pela IA.

### Task 07 — Configurar prompt

- [x] Responder em português simples.
- [x] Consultar tools para obter números.
- [x] Informar ano e origem dos dados.
- [x] Manter neutralidade política.
- [x] Informar quando dados estiverem indisponíveis.

## Fase 4 — Frontend

**Dia 4**

### Task 08 — Criar interface web

- [x] Implementar HTML, CSS e JavaScript no próprio Spring Boot.
- [x] Criar seleção de município.
- [x] Criar campo de pergunta.
- [x] Exibir histórico visual das respostas.
- [x] Incluir sugestões de perguntas.
- [x] Exibir aviso de dados simulados.
- [x] Adaptar interface para celular.

### Task 09 — Integrar frontend e backend

- [x] Consumir `GET /municipios` e `POST /chat`.
- [x] Exibir carregamento.
- [x] Exibir respostas.
- [x] Tratar erros.

## Fase 5 — Qualidade e documentação

**Dia 5**

### Task 10 — Testar aplicação

- [x] Testar endpoints.
- [x] Testar tools com dados simulados.
- [x] Testar município e ano inexistentes.
- [ ] Testar neutralidade política.
- [ ] Conferir valores retornados pela IA.
- [x] Executar testes automatizados sem depender da API externa.

### Task 11 — Finalizar entrega

- [x] Documentar instalação e execução no README.
- [x] Conferir ausência de credenciais versionadas.
- [ ] Abrir PRs vinculados às issues.
- [x] Preparar demonstração funcional para revisão.

## Critérios de conclusão

- [x] Aplicação executando localmente.
- [ ] Chat web conectado à NVIDIA Build.
- [x] Duas tools funcionando.
- [x] Dados fictícios claramente identificados.
- [x] Testes passando.
- [x] Nenhuma dependência do pipeline de dados.

**Backlog das próximas sprints:** PostgreSQL, dados reais, RAG, demais tools e deploy.

**Verificação local:** sete testes automatizados passaram (incluindo duas chamadas de ferramentas via provedor HTTP simulado, validação e falhas da API). O JDK 21 foi instalado em diretório temporário para esta execução e o README orienta a configuração da IDE e do ambiente.

**Pendente de validação:** chave da NVIDIA Build, chamadas ao modelo real, revisão de neutralidade e conferência dos números gerados pelo modelo.

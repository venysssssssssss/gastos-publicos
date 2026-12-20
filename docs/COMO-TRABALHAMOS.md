# Como a gente trabalha

Guia curto de como o projeto anda. O plano completo está em [PLANO.md](PLANO.md).

## Quem faz o quê

| Quem | GitHub | Foco |
|---|---|---|
| Ele | @venysssssssssss | Dados: Python, Rust, Postgres (pasta `data/`) |
| Ela | @suh-a | IA e app: Java, Spring Boot, Spring AI, front (pasta `app/`) |
| Juntos | os dois | Banco (`db/migrations/`), qualidade, lançamento |

O banco é o **contrato** entre os dois lados. O pipeline de dados escreve no schema `gold`, e o app só lê. Se o contrato muda, os dois revisam.

## Sprints

São 5 sprints de 1 semana, em ritmo leve. Cada sprint é um **milestone** no GitHub, e cada tarefa é uma **issue**.

- [Quadro (Kanban)](https://github.com/users/venysssssssssss/projects/5): todas as issues em Todo / In Progress / Done. Arraste o card quando começar e quando terminar.
- [Milestones](https://github.com/venysssssssssss/gastos-publicos/milestones): mostram quanto falta em cada sprint.
- [Issues](https://github.com/venysssssssssss/gastos-publicos/issues): é nelas que fica cada tarefa, com o contexto, o passo a passo e o critério de pronto.

### Labels

| Label | Significa |
|---|---|
| `ela` / `ele` / `juntos` | de quem é a tarefa |
| `dados` / `ia` / `front` / `infra` / `qualidade` / `docs` / `linkedin` | qual parte do projeto |
| `aprendizado` | tarefa feita para aprender: vale ir devagar |
| `pair` | fazer em dupla, na mesma tela |
| `good first issue` | bom ponto de partida |

### Rituais (curtos, sem burocracia)

- **Planejamento (segunda, 20 min)**: abrir o milestone da semana, ler as issues juntos e tirar dúvidas.
- **Check-in (quarta, 10 min)**: o que andou, o que travou, se alguém precisa de ajuda.
- **Demo + retro (domingo, 30 min)**: cada um mostra o que fez rodando. Depois, três perguntas: o que foi bom, o que foi ruim e o que muda na próxima semana.
- **Troca de conhecimento (1 por sprint)**: um explica a sua parte para o outro. Cada sprint tem uma issue para isso.

## Fluxo de uma tarefa (do início ao merge)

1. Pegue uma issue e coloque-se como responsável (*Assignees*).
2. Atualize a `main` e crie uma branch com o número da issue:
   ```bash
   git checkout main && git pull
   git checkout -b 12-tool-gastos-por-area
   ```
3. Faça commits pequenos, com mensagens no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/v1.0.0/):
   ```
   feat(app): adiciona tool gastosPorArea
   fix(data): corrige código IBGE com 6 dígitos
   docs: explica como rodar o pipeline
   ```
4. Envie a branch e abra o PR, citando a issue (`Closes #12`). Assim, a issue fecha sozinha no merge.
   ```bash
   git push -u origin 12-tool-gastos-por-area
   gh pr create --fill
   ```
5. **O outro revisa.** Todo PR tem revisão, mesmo que pequeno. Revisar código é uma das formas mais rápidas de aprender.
6. Depois de aprovado, faça o merge com *Squash and merge* e apague a branch.

### Como revisar um PR (para os dois)

- Primeiro rode o código. Depois leia.
- Pergunte em vez de mandar: "por que você escolheu X?" ensina mais que "troca por Y".
- Separe o que **bloqueia** (bug, segredo no código, número errado) do que é **sugestão** (nome, estilo).
- Elogie o que ficou bom. Isso também é feedback.

## Definição de pronto

Uma issue só fecha quando:

- [ ] o critério de pronto da issue foi cumprido;
- [ ] o código roda na máquina do outro, seguindo o README;
- [ ] tem teste, quando houver lógica (consulta, cálculo, parser);
- [ ] nenhuma chave ou senha foi commitada (use `.env`, que está no `.gitignore`);
- [ ] o PR foi revisado e aprovado.

## Regras de ouro do projeto

1. **A IA não inventa número.** Todo número vem do banco, via tool.
2. **Toda resposta tem ano e fonte.**
3. **Neutralidade.** O app mostra fatos e não opina sobre políticos.
4. **Travou por mais de 30 minutos? Peça ajuda.** Ninguém ganha nada sofrendo sozinho.

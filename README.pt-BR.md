# Second Brain Kit

[English](README.md)

Um second brain que o [Claude Code](https://code.claude.com) organiza pra você.
Suas notas são Markdown puro num repositório git privado. Você captura durante
o dia, o Claude arquiva tudo e um linter confere cada arquivo que ele escreve.
O StudyBuddy, um complemento opcional, te manda por e-mail todo dia algumas
coisas que você aprendeu, agendadas por repetição espaçada, pra você lembrar o que aprendeu.

Este repositório tem só a estrutura, sem nota de ninguém. Você começa com as
pastas vazias e roda `/setup` pra configurar.

## Como funciona

![Sua captura chega em Inbox/YYYY-MM-DD.md. O /process-inbox arquiva tudo em TASKS.md, Notes/, Projects/, Decisions/ e memory/, e escreve de 1 a 6 cards de revisão por nota em Recall/. O StudyBuddy, que é opcional, escolhe os cards do dia e manda pra você por e-mail.](docs/how-it-works.pt-BR.svg)

1. Você captura o dia inteiro num projeto de chat e, no fim, pede "export".
   Sai um arquivo Markdown. Veja [docs/capture.pt-BR.md](docs/capture.pt-BR.md).
2. O `/process-inbox` manda cada ponto pra sua pasta. Tarefas vão pro
   `TASKS.md`, e notas vão pra `Projects/`, `Decisions/`, `memory/` ou
   `Notes/`. Se você ligar os cards de revisão, ele escreve de 1 a 6 por nota
   em `Recall/`. Depois move a captura original, sem mudar nada, pra
   `Processed/`.
3. Um linter roda depois de toda edição e antes de todo sync. Nota precisa de
   título e data, e tarefa precisa de formato fixo. Arquivo tem que estar numa
   pasta conhecida. Card tem que seguir o schema e não pode citar pessoas nem
   os termos sigilosos que você listar. Cada mensagem de erro diz como corrigir,
   então o Claude corrige sem te perguntar.
4. Se você ligar o sync com git, o Claude Code faz pull quando a sessão
   começa e commit e push quando ela termina, então todo dispositivo tem o
   mesmo vault.
5. Quando você corrige o Claude duas vezes pelo mesmo erro, o
   `/correct-vault` transforma a correção numa regra nova do linter.

## StudyBuddy (opcional)

Toda manhã chega um e-mail com uns 5 cards. Alguns estão na hora da revisão,
e até 2 são novos. Cada card primeiro explica a área do assunto, depois diz o
fato a lembrar e por fim cita a nota de origem. Dá pra rodar de dois jeitos:

| | Lite | Servidor |
|---|---|---|
| Roda em | GitHub Actions, no repositório do seu vault | Seu próprio servidor, com Docker |
| Precisa de | Uma conta de e-mail que envie por SMTP | Um servidor, um domínio e uma conta de e-mail |
| Custo | Grátis no plano gratuito do GitHub | O custo do seu servidor |
| Botões no e-mail | Nenhum. Os cards voltam em intervalos cada vez maiores | Sabia, Esqueci, Parar |
| Guia | [docs/studybuddy-lite.pt-BR.md](docs/studybuddy-lite.pt-BR.md) | [docs/studybuddy-server.pt-BR.md](docs/studybuddy-server.pt-BR.md) |

O StudyBuddy nunca lê suas notas. Ele lê só os cards em `Recall/`. No servidor
ele baixa só essa pasta, com uma chave somente leitura.

## Começando

Você precisa de [Claude Code](https://code.claude.com), git e Python 3.

1. Clique em "Use this template" no GitHub e crie um repositório privado. Ele
   vai guardar suas notas pessoais, então nunca deixe ele público. Você também
   pode clonar este repositório e subir num repositório privado novo.
2. Clone o seu repositório, abra a pasta no Claude Code e rode `/setup`. Ele
   pergunta seu idioma, seus projetos, se você quer cards de revisão, o
   StudyBuddy e o sync com git, e os termos que não podem aparecer nos cards.
   Depois grava a configuração. Responda em português e o vault fica em
   português.
3. Capture alguma coisa hoje e rode `/process-inbox`.

## O que tem dentro

| Caminho | O que é |
|---|---|
| `CLAUDE.md` | As regras do vault e a sua memória de trabalho |
| `vault.config.json` | Suas configurações, descritas em [docs/configuration.pt-BR.md](docs/configuration.pt-BR.md) |
| `.claude/skills/` | `/setup`, `/process-inbox` e `/correct-vault` |
| `.claude/hooks/` | O linter, uma trava que bloqueia edições em `Processed/` e o sync com git |
| `.github/workflows/studybuddy-lite.yml` | O StudyBuddy lite, desligado até você ligar |
| `studybuddy/` | O app do StudyBuddy, em Python com SQLite e FastAPI |
| `docs/` | Guias de captura, da rotina diária, da spec do Recall e do StudyBuddy, em inglês e em português (`*.pt-BR.md`) |
| `Private/` | Seus documentos sensíveis. O git ignora a pasta e o Claude não consegue ler |

## Privacidade

- Seu vault fica no seu próprio repositório privado. O kit não envia
  telemetria nem roda nenhum serviço.
- O `.gitignore` exclui a pasta `Private/`, e as configurações do projeto
  bloqueiam o acesso do Claude a ela.
- Só os cards saem do vault, por e-mail. O linter bloqueia em todo card nomes
  de pessoas e seus termos sigilosos. Se você captura notas de trabalho, o
  `/setup` também bloqueia IDs de ticket e URLs.

## Desenvolvimento

```bash
python3 -I .claude/hooks/vault-lint.py --selftest
cd studybuddy && pip install -r requirements.txt pytest httpx && python -m pytest -q
```

## Licença

[MIT](LICENSE)

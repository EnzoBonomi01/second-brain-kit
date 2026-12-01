# Second Brain Kit

[English](README.md)

Um second brain operado pelo [Claude Code](https://code.claude.com):
Markdown puro num repositório git privado, um hábito diário de captura e
regras garantidas por código, não por boa vontade. Opcionalmente, o
**StudyBuddy** te manda por e-mail, todo dia, algumas coisas que você
aprendeu, agendadas por repetição espaçada.

Este repositório é só a estrutura. Não tem nota de ninguém: você começa do
zero e deixa do seu jeito com `/setup`.

## Como funciona

```
captura (chat, voz)  →  Inbox/2026-12-01.md
                            │  /process-inbox
                            ▼
     TASKS.md · Notes/ · Projects/ · Decisions/ · memory/
                            │  cards de cada nota aprendida
                            ▼
                        Recall/*.json  →  StudyBuddy  →  e-mail de revisão diário
```

1. **Capture** o dia inteiro num projeto de chat e peça "export" no fim: sai
   um arquivo Markdown ([docs/capture.md](docs/capture.md), em inglês).
2. **`/process-inbox`** manda cada ponto pro lugar certo: tarefas, notas de
   projeto, pessoas e termos, decisões, notas soltas.
   Pra cada nota, escreve de 1 a 6 cards de revisão em `Recall/`. O original
   fica arquivado, intocado, em `Processed/`.
3. **Um linter roda depois de toda edição** e antes de todo sync. Nota
   precisa de título e data, tarefa de formato fixo, arquivo de pasta
   conhecida, card de schema válido sem nomes, termos de cliente, IDs de
   ticket ou URLs. Todo erro diz como corrigir, então o Claude corrige
   sozinho.
4. **O sync com git é automático**: pull quando a sessão começa, commit e
   push quando termina. O mesmo vault em todos os dispositivos.
5. **`/correct-vault`**: quando você corrige o Claude duas vezes pela mesma
   coisa, a correção vira uma regra do linter.

## StudyBuddy (opcional)

Toda manhã, um e-mail com uns 5 cards: alguns pra revisar, até 2 novos.
Cada card explica a área do assunto, depois o fato a lembrar, depois a nota
de origem. Dois jeitos de rodar:

| | **Lite** | **Servidor** |
|---|---|---|
| Roda em | GitHub Actions, no repositório do seu vault | Seu próprio servidor (Docker) |
| Precisa de | Uma conta de e-mail (SMTP) | Servidor, domínio, conta de e-mail |
| Custo | Grátis no plano free do GitHub | O do seu servidor |
| Botões no e-mail | Não: os cards voltam em intervalos crescentes | ✅ Sabia · 🔁 Esqueci · 🚫 Parar |
| Guia | [docs/studybuddy-lite.md](docs/studybuddy-lite.md) | [docs/studybuddy-server.md](docs/studybuddy-server.md) |

O StudyBuddy nunca lê suas notas, só os cards em `Recall/`. No servidor ele
baixa só essa pasta, com uma chave somente leitura.

## Começando

Você precisa de [Claude Code](https://code.claude.com), git e Python 3.

1. Clique em **Use this template** no GitHub e crie um repositório
   **privado** (ele vai guardar suas notas pessoais). Ou clone este e suba
   num repositório privado novo.
2. Clone, abra a pasta no Claude Code e rode `/setup`. Ele faz algumas
   perguntas (idioma, projetos, termos a manter em sigilo,
   StudyBuddy) e configura tudo. Responda em português e o vault
   fica em português.
3. Capture alguma coisa hoje e rode `/process-inbox`.

## Privacidade

- Seu vault fica no **seu** repositório privado. O kit não tem telemetria
  nem serviço próprio.
- `Private/` está no `.gitignore` e bloqueado pro Claude nas configurações
  do projeto.
- A única coisa que sai são os cards, por e-mail, e o linter bloqueia neles
  nomes de pessoas, seus termos sigilosos, IDs de ticket e URLs.

## Licença

[MIT](LICENSE)

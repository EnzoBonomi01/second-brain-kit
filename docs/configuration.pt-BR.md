# Configuração

[English](configuration.md)

O `/setup` escreve tudo isso pra você. Edite à mão ou rode `/setup` de novo
quando quiser.

## vault.config.json

```json
{
  "language": "pt",
  "sanitize_terms": ["Acme Corp", "Globex"],
  "rules": {
    "no_em_dash": false,
    "block_ticket_ids": false,
    "block_urls": false
  },
  "recall_cards": true,
  "auto_sync": true,
  "studybuddy": "off"
}
```

| Chave | O que faz |
|---|---|
| `language` | Idioma em que o Claude escreve notas, relatórios e mensagens. |
| `sanitize_terms` | Palavras que nunca podem aparecer num card de revisão (empregadores, clientes, sistemas internos). Não diferencia maiúsculas. Nomes de pessoas vêm de `CLAUDE.md > People` e `memory/people/`. |
| `rules.no_em_dash` | Proíbe o travessão (em dash) no texto do vault e nos cards. |
| `rules.block_ticket_ids` | Proíbe IDs no formato de ticket (`ABC-123`) nos cards. Serve pra notas de trabalho vindas de ferramentas como o Jira. Deixe desligado pra notas de estudo: ele também bloqueia nomes como UTF-8, SHA-256 ou ISO-27001. |
| `rules.block_urls` | Proíbe URLs nos cards, pra que links de sistemas internos nunca saiam por e-mail. |
| `recall_cards` | Escreve cards de revisão em `Recall/` para toda nota de `Notes/` e `Study/`, e faz o linter exigir esses cards. Desligado: nenhum card é escrito nem conferido. |
| `auto_sync` | Faz pull quando uma sessão do Claude Code começa e commit + push quando termina. Desligado: você mesmo roda o git. |
| `studybuddy` | `off`, `lite` ou `server`. Só informativo: o modo lite é ligado pela variável `STUDYBUDDY_MODE` do repositório, e o modo servidor rodando o servidor. |

## CLAUDE.md

A sua memória de trabalho. O linter lê duas seções dele, então mantenha os
títulos exatamente como estão, em inglês, mesmo com o resto em português:

- `## People`: uma linha por pessoa, `- **Nome Completo**: papel`. Nomes em
  negrito ficam proibidos nos cards de revisão.
- `## Projects`: uma linha por projeto, ``- `nome-da-pasta`: o que é``. Só
  projetos listados podem ter pasta em `Projects/`.

## Pastas

| Pasta | Passa pelo linter | Vai pro git |
|---|---|---|
| `Inbox/`, `Notes/`, `Projects/`, `Decisions/`, `memory/`, `Recall/` | sim | sim |
| `Study/` | só localização e cobertura do Recall | sim |
| `Processed/` | imutável depois de arquivado | sim |
| `Private/` | nunca | **nunca** (está no `.gitignore`, e o Claude é proibido de ler) |

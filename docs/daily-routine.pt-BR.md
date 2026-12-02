# Rotina diária (opcional)

[English](daily-routine.md)

Você pode rodar `/process-inbox` à mão sempre que colocar uma captura em
`Inbox/`. Se preferir que aconteça sozinho, agende.

## App desktop do Claude: tarefa agendada

No app desktop do Claude (aba Code), crie uma tarefa agendada que rode uma
vez por dia na pasta do vault, com este prompt:

```
Trabalhe no meu vault em <caminho do seu vault>. Leia o CLAUDE.md dele
primeiro e siga as convenções.

1. Liste os arquivos .md em Inbox/ (ignore .gitkeep). Se não houver nenhum,
   anote "Inbox vazio" e pule para o passo 3.
2. Senão, siga a skill /process-inbox (.claude/skills/process-inbox/SKILL.md)
   por inteiro: distribua cada ponto, escreva ou revalide o Recall/, arquive
   o original em Processed/.
3. Rode python3 -I .claude/hooks/vault-lint.py --changed e --inbox, e também
   --recall se o vault.config.json tiver recall_cards ligado, e corrija o que
   eles apontarem.
4. Se recall_cards estiver ligado e o --recall apontar notas sem recall ou
   com recall desatualizado (mesmo com o Inbox vazio), escreva ou revalide
   até 15 delas, seguindo o passo de Recall do /process-inbox. Rode --recall
   de novo no fim.

Nunca leia Private/. Relate o que fez em poucas linhas.
```

O passo 4 faz a rotina se corrigir sozinha: uma nota que você editou à mão
tem os cards acertados em até um dia.

## Claude Code no terminal

O mesmo prompt funciona com `claude -p "<prompt>"` a partir do cron ou do
launchd, iniciado na pasta do vault. Use um modo de permissão que permita
editar arquivos no vault, e nada além disso.

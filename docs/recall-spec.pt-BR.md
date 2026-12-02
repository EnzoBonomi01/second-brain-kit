# Spec do Recall (schema v1)

[English](recall-spec.md)

O `Recall/` é a camada curada entre as suas notas e o StudyBuddy. É um
arquivo JSON por nota, com "cards" curtos de revisão que o Claude escreve
durante o `/process-inbox`. O StudyBuddy nunca lê as suas notas: ele só lê o
`Recall/`. No servidor, ele baixa só essa pasta.

Tudo aqui vale quando `vault.config.json > recall_cards` está ligado.
Desligado, nenhum card é escrito e o linter não exige nenhum.

Se você mudar este contrato, mude primeiro a versão em inglês
([recall-spec.md](recall-spec.md)), depois o linter
(`.claude/hooks/vault-lint.py`), a skill (`.claude/skills/process-inbox`) e o
StudyBuddy (`studybuddy/studybuddy/recall.py`).

## O que é um card

Cada card vira um bloco no e-mail diário:

```
Bancos de dados rodam muitas transações ao mesmo tempo, então o motor
precisa impedir que leituras e escritas simultâneas se corrompam ou se
bloqueiem. Esse é o trabalho do controle de concorrência.

💡 O MVCC (Multi-Version Concurrency Control) guarda várias versões de cada
   linha, então quem lê vê um retrato consistente e nunca bloqueia quem escreve.

   da nota: MVCC e concorrência · 19/08/2026
```

- **`context`** vem primeiro. Explica o assunto: a que área pertence, que
  problema o conceito resolve, por que importa. Precisa fazer sentido pra
  quem não leu a nota, e nunca fala da nota, da captura, do curso ou da
  data. Conhecimento geral correto pode entrar aqui.
- **`fact`** é a coisa a lembrar: uma afirmação única, atômica e completa,
  que a própria nota sustenta. Nada de fato inventado.
- O rodapé o StudyBuddy monta a partir do `title` e da `date` do arquivo.

## Regras dos cards

1. De 1 a 6 cards por nota. Menos cards, e melhores. Uma nota curta tem 1
   ou 2.
2. `fact`: de 30 a 240 caracteres. `context`: de 80 a 400 caracteres, de 1 a
   3 frases.
3. Uma ideia por card. Se o fato tem um "e", pense em dividir.
4. Texto marcado `==assim==` PRECISA virar card com `"highlight": true`.
   Negrito e seções de "ponto-chave" são bons candidatos.
5. Escreva no idioma da nota (`lang`).
6. Uma nota com `status: unverified` nas primeiras linhas tem
   `"unverified": true` em todos os cards. Uma afirmação duvidosa não vira
   card.
7. **Sanitizar.** Os cards passam por um provedor de e-mail, então nunca
   contêm nomes de pessoas (quem está em `CLAUDE.md > People` ou em
   `memory/people/`), termos de `vault.config.json > sanitize_terms`, nomes
   internos de tabelas ou campos, números internos, nem nada de `Private/`.
   Com `rules.block_ticket_ids` ligado, também nada de IDs de ticket ou
   épico; com `rules.block_urls` ligado, nada de URLs. O `/setup` liga os
   dois pra quem captura notas de trabalho. Ensine o conceito geral, não a
   implementação de um cliente. Documentos do empregador ou de clientes
   (políticas, códigos de conduta, material interno) são pulados como
   `confidential`.
8. Se `rules.no_em_dash` estiver ligado, nenhum travessão em nenhum texto.

## Onde fica

O `Recall/` espelha o caminho da nota, com `.md` trocado por `.json`:

```
Notes/mvcc-e-concorrencia.md       → Recall/Notes/mvcc-e-concorrencia.json
Study/SQL/joins.md                 → Recall/Study/SQL/joins.json
Projects/horta/solo.md (opt-in)    → Recall/Projects/horta/solo.json
```

| Origem | Regra |
|---|---|
| `Notes/**/*.md` | **Obrigatório.** Toda nota tem um arquivo de recall, `active` (com cards) ou `skip` (com motivo). |
| `Study/**/*.md` | **Obrigatório**, igual a Notes. |
| `Projects/**/*.md` | **Opt-in.** Só quando a nota ensina um conceito reaproveitável. Sanitize com rigor. |
| Todo o resto | **Nunca.** |

Exigir um arquivo para toda nota, mesmo um `skip`, é de propósito: "toda
nota foi olhada" passa a ser algo que a máquina confere. Arquivo faltando
quer dizer nota ainda não revisada, e o linter dá erro.

## Schema

JSON em UTF-8, indentação de 2 espaços, chaves nesta ordem, quebra de linha
no fim (`json.dumps(obj, indent=2, ensure_ascii=False) + "\n"`):

```json
{
  "schema": 1,
  "note_key": "7f3a9c1e",
  "source": "Notes/mvcc-e-concorrencia.md",
  "title": "MVCC e concorrência",
  "date": "2026-08-19",
  "source_sha256": "3b1f...(64 caracteres hex)",
  "updated": "2026-11-24",
  "status": "active",
  "skip_reason": null,
  "lang": "pt",
  "domain": "Databases",
  "cards": [
    {
      "id": "mvcc-guarda-versoes-de-linha",
      "context": "Bancos de dados rodam muitas transações ao mesmo tempo, então o motor precisa impedir que leituras e escritas simultâneas se corrompam ou se bloqueiem. Esse é o trabalho do controle de concorrência.",
      "fact": "O MVCC (Multi-Version Concurrency Control) guarda várias versões de cada linha, então quem lê vê um retrato consistente e nunca bloqueia quem escreve.",
      "highlight": false,
      "unverified": true
    }
  ]
}
```

| Campo | Regra |
|---|---|
| `schema` | Sempre `1`. |
| `note_key` | 8 caracteres hex minúsculos, aleatórios, **gerados uma vez e nunca alterados**, mesmo se a nota mudar de lugar. O StudyBuddy guarda a agenda por `note_key` + `id` do card. Único em todo o `Recall/`. |
| `source` | Caminho da nota relativo ao vault. Precisa existir e bater com o local espelhado deste arquivo. |
| `title` | O `# Título` da nota, sem o `# `. |
| `date` | `AAAA-MM-DD` de quando foi aprendido: o `date:` do frontmatter, senão a data de captura no topo. |
| `source_sha256` | sha256 em hex dos bytes exatos da nota da última vez que os cards foram conferidos com ela. |
| `updated` | `AAAA-MM-DD` da última mudança nos cards ou no hash. |
| `status` | `"active"` (de 1 a 6 cards) ou `"skip"` (`cards: []`). |
| `skip_reason` | `null` quando ativo. Senão: `reference` (tabelas, checklists, listas de links), `confidential` (documentos do empregador ou de clientes), `personal` (burocracia, planos de vida), `too-thin` (ainda sem conteúdo de verdade), `duplicate` (coberto em outro lugar), `paused` (fora da rotação por um tempo; registre o motivo em `Decisions/`). |
| `lang` | Código do idioma da nota: `en`, `pt`, `es`... |
| `domain` | Title Case, de 1 a 3 palavras: "Databases", "Data Privacy". Reaproveite domínios existentes. O StudyBuddy limita os cards por domínio em cada e-mail. |
| `cards[].id` | kebab-case `^[a-z0-9]+(-[a-z0-9]+)*$`, no máximo 48 caracteres, único no arquivo, nunca alterado depois de criado. |
| `cards[].highlight` | `true` só se veio de um `==destaque==`. |
| `cards[].unverified` | Espelha o `status: unverified` da nota. |

## Regras de edição (elas preservam o histórico de revisão)

Quando uma nota muda, revalide o arquivo de recall dela:

- Sentido igual: mantenha o `id` do card. Reescrever as palavras pode.
- Sentido mudou bastante: `id` **novo**, e o card antigo sai (o histórico de
  revisão dele recomeça, o que é o certo).
- Ideias novas viram cards novos. Ideias que saíram da nota tiram os cards.
- Nada a mudar: atualize só `source_sha256` e `updated`.
- Nota renomeada ou movida: `git mv` do arquivo de recall para o novo
  caminho espelhado, atualize `source`, **mantenha o `note_key`**.
- Nota apagada: apague o arquivo de recall dela.

## Como é garantido

O `vault-lint.py` confere cada arquivo de recall depois de cada escrita
(schema, limites, sanitização, caminho espelhado, hash), confere a cobertura
das notas alteradas antes de cada sync (`--changed`) e audita tudo com
`--recall`. O StudyBuddy valida cada arquivo de novo por conta própria e pula
um arquivo ruim com um alerta, então um arquivo quebrado nunca impede o
e-mail.

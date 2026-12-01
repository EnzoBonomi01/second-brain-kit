# Configuration

`/setup` writes these for you. Edit them by hand or re-run `/setup` any time.

## vault.config.json

```json
{
  "language": "en",
  "sanitize_terms": ["Acme Corp", "Globex"],
  "rules": {
    "no_em_dash": false
  },
  "studybuddy": "off"
}
```

| Key | What it does |
|---|---|
| `language` | Language Claude writes notes, reports and messages in. |
| `sanitize_terms` | Words that must never appear on a review card (employers, clients, internal systems). Case-insensitive. People's names come from `CLAUDE.md > People` and `memory/people/` instead. |
| `rules.no_em_dash` | Bans the em dash in vault text and cards. |
| `studybuddy` | `off`, `lite` or `server`. Informational: lite mode is switched on by the `STUDYBUDDY_MODE` repo variable, server mode by running the server. |

## CLAUDE.md

Your working memory. The linter reads two of its sections, so keep the
headings exactly as they are:

- `## People`: one line per person, `- **Full Name**: role`. Bold names are
  banned from review cards.
- `## Projects`: one line per project, ``- `folder-name`: what it is``. Only
  listed projects may have a folder under `Projects/`.

## Folders

| Folder | Linted | Synced to git |
|---|---|---|
| `Inbox/`, `Notes/`, `Projects/`, `Decisions/`, `memory/`, `Recall/` | yes | yes |
| `Study/` | location and Recall coverage only | yes |
| `Processed/` | immutable after archiving | yes |
| `Private/` | never | **never** (in `.gitignore`, and Claude is denied reading it) |

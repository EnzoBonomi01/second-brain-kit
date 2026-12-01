# Second Brain Kit

[Português](README.pt-BR.md)

A second brain that [Claude Code](https://code.claude.com) runs for you. Your
notes are plain Markdown in a private git repo. You capture during the day,
Claude files everything, and a linter checks every file Claude writes.
StudyBuddy, an optional add-on, emails you a few things you learned each day,
scheduled by spaced repetition, so you remember what you have learned.

This repo holds the structure only, with no one's notes in it. You start with
empty folders and run `/setup` to configure them.

## How it works

```
capture (chat, voice)  ->  Inbox/YYYY-MM-DD.md
                              |  /process-inbox
                              v
       TASKS.md, Notes/, Projects/, Decisions/, memory/
                              |  cards for every note you learned from
                              v
                          Recall/*.json  ->  StudyBuddy  ->  daily review email
```

1. You capture all day in a chat project, then ask it to "export" one Markdown
   file. See [docs/capture.md](docs/capture.md).
2. `/process-inbox` sends every point to its folder. Tasks go to `TASKS.md`,
   and notes go to `Projects/`, `Decisions/`, `memory/` or `Notes/`. For each
   note it writes 1 to 6 review cards in `Recall/`. It then moves the original
   capture, unchanged, to `Processed/`.
3. A linter runs after every edit and before every sync. Notes need a title
   and a date, and tasks need a fixed format. Files must sit in a known
   folder. Cards must match the schema and contain no names, client terms,
   ticket IDs or URLs. Each error message says how to fix the problem, so
   Claude fixes it without asking you.
4. Git sync runs on its own. Claude Code pulls when a session starts and
   commits and pushes when it ends, so every device has the same vault.
5. When you correct Claude twice for the same mistake, `/correct-vault` turns
   the correction into a new lint rule.

## StudyBuddy (optional)

Every morning you get an email with about 5 cards. Some are due for review,
and up to 2 are new. Each card first explains the field it belongs to, then
states the fact to remember, then names the note it came from. You can run it
in two ways:

| | Lite | Server |
|---|---|---|
| Runs on | GitHub Actions in your vault repo | Your own server, with Docker |
| Needs | An email account that sends over SMTP | A server, a domain and an email account |
| Cost | Free on GitHub's free plan | What your server costs |
| Buttons in the email | None. Cards come back at growing intervals | Knew it, Forgot, Stop |
| Guide | [docs/studybuddy-lite.md](docs/studybuddy-lite.md) | [docs/studybuddy-server.md](docs/studybuddy-server.md) |

StudyBuddy never reads your notes. It reads only the cards in `Recall/`. On a
server it downloads only that folder, with a read-only key.

## Get started

You need [Claude Code](https://code.claude.com), git and Python 3.

1. Click "Use this template" on GitHub and create a private repo. It will hold
   your personal notes, so never make it public. You can also clone this repo
   and push it to a new private one.
2. Clone your repo, open the folder in Claude Code and run `/setup`. It asks
   about your language, your projects, the terms to keep off cards and
   StudyBuddy, then writes the configuration.
3. Capture something today and run `/process-inbox`.

## What's inside

| Path | What it is |
|---|---|
| `CLAUDE.md` | The vault's rules and your working memory |
| `vault.config.json` | Your settings, described in [docs/configuration.md](docs/configuration.md) |
| `.claude/skills/` | `/setup`, `/process-inbox` and `/correct-vault` |
| `.claude/hooks/` | The linter, a guard that blocks edits to `Processed/`, and git sync |
| `.github/workflows/studybuddy-lite.yml` | StudyBuddy lite, off until you switch it on |
| `studybuddy/` | The StudyBuddy app, in Python with SQLite and FastAPI |
| `docs/` | Guides for capture, the daily routine, the Recall spec and StudyBuddy |
| `Private/` | Your sensitive documents. Git ignores it and Claude can't read it |

## Privacy

- Your vault lives in your own private repo. The kit sends no telemetry and
  runs no service.
- `.gitignore` excludes `Private/`, and the project settings deny Claude
  access to it.
- Only the cards leave the vault, by email. The linter blocks people's names,
  your private terms, ticket IDs and URLs on every card.

## Develop

```bash
python3 -I .claude/hooks/vault-lint.py --selftest
cd studybuddy && pip install -r requirements.txt pytest httpx && python -m pytest -q
```

## License

[MIT](LICENSE)

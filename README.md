# Second Brain Kit

[Português](README.pt-BR.md)

A second brain run by [Claude Code](https://code.claude.com): plain Markdown
in a private git repo, a daily capture habit, and rules enforced by code
instead of good intentions. Optionally, **StudyBuddy** emails you a few things
you learned every day, scheduled by spaced repetition.

This repo is the structure only. No one's notes are in it: you start empty
and make it yours with `/setup`.

## How it works

```
capture (chat, voice)  →  Inbox/2026-12-01.md
                              │  /process-inbox
                              ▼
       TASKS.md · Notes/ · Projects/ · Decisions/ · memory/
                              │  cards for every note learned
                              ▼
                          Recall/*.json  →  StudyBuddy  →  daily review email
```

1. **Capture** all day in a chat project, then "export" one Markdown file
   ([docs/capture.md](docs/capture.md)).
2. **`/process-inbox`** routes every point to the right place: tasks, project
   notes, people and terms, decisions, loose notes. For every
   note it writes 1 to 6 review cards in `Recall/`. The original is archived,
   untouched, in `Processed/`.
3. **A linter runs after every edit** and before every sync. Notes need a
   title and date, tasks a fixed format, files a known folder, cards a valid
   schema with no names, client terms, ticket IDs or URLs. Every error says
   how to fix it, so Claude fixes it on its own.
4. **Git sync is automatic**: pull when a session starts, commit and push
   when it ends. Same vault on every device.
5. **`/correct-vault`**: when you correct Claude twice for the same thing,
   it turns the correction into a lint rule.

## StudyBuddy (optional)

Every morning, an email with ~5 cards: some due for review, up to 2 new
ones. Each card explains the field it belongs to, then the fact to remember,
then the note it came from. Two ways to run it:

| | **Lite** | **Server** |
|---|---|---|
| Runs on | GitHub Actions in your vault repo | Your own server (Docker) |
| Needs | An email account (SMTP) | A server, a domain, an email account |
| Cost | Free on GitHub's free plan | Your server |
| Email buttons | No: cards come back at growing intervals | ✅ Knew it · 🔁 Forgot · 🚫 Stop |
| Guide | [docs/studybuddy-lite.md](docs/studybuddy-lite.md) | [docs/studybuddy-server.md](docs/studybuddy-server.md) |

StudyBuddy never reads your notes, only the cards in `Recall/`. On a server
it checks out only that folder, with a read-only key.

## Get started

You need [Claude Code](https://code.claude.com), git and Python 3.

1. Click **Use this template** on GitHub and create a **private** repo (it
   will hold your personal notes). Or clone this repo and push it to a new
   private one.
2. Clone it, open the folder in Claude Code, and run `/setup`. It asks a few
   questions (language, projects, terms to keep private,
   StudyBuddy) and configures everything.
3. Capture something today and run `/process-inbox`.

## What's inside

| Path | What it is |
|---|---|
| `CLAUDE.md` | The vault's rules and your working memory |
| `vault.config.json` | Your settings ([docs/configuration.md](docs/configuration.md)) |
| `.claude/skills/` | `/setup`, `/process-inbox`, `/correct-vault` |
| `.claude/hooks/` | Linter, guard (keeps `Processed/` immutable), git sync |
| `.github/workflows/studybuddy-lite.yml` | StudyBuddy lite (off until you switch it on) |
| `studybuddy/` | The StudyBuddy app (Python, SQLite, FastAPI for the buttons) |
| `docs/` | Capture, daily routine, Recall spec, StudyBuddy guides |
| `Private/` | Your sensitive documents. Never synced, never read by Claude |

## Privacy

- Your vault lives in **your** private repo. The kit has no telemetry and no
  service of its own.
- `Private/` is in `.gitignore` and denied to Claude in the project settings.
- Cards are the only thing that ever leaves, by email, and the linter blocks
  people's names, your sanitized terms, ticket IDs and URLs on them.

## Develop

```bash
python3 -I .claude/hooks/vault-lint.py --selftest
cd studybuddy && pip install -r requirements.txt pytest httpx && python -m pytest -q
```

## License

[MIT](LICENSE)

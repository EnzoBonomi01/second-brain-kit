---
name: setup
description: First-run interview that turns this kit into the user's own second brain (language, projects, terms to keep private, StudyBuddy on/off), and connects it to a private git repo. Use for /setup, when CLAUDE.md still has the "setup:pending" line, or when the user wants to change those settings later.
user-invocable: true
---

# Setup

This vault was created from the Second Brain Kit. Setup makes it the user's
own. It is safe to re-run: on a second run, show the current values and only
change what the user asks for.

Keep it short and friendly. Ask with `AskUserQuestion` (at most 4 questions
per call) where options exist; free-text answers come through "Other".

## 1. Interview

Ask, in this order:

1. **Language** for notes, reports and Claude's messages (e.g. English,
   Português, Español). From here on, talk to the user in that language.
2. **About you**: what you do, what you are learning, what this vault is
   for. One or two sentences is enough.
3. **Projects** you want folders for now (e.g. a side business, a course you
   teach). Each becomes `Projects/<kebab-name>/`. Zero is fine.
4. **Private terms**: names of employers, clients or internal systems that
   must never appear on a review card (cards go out by email). People's names
   are handled separately, through `CLAUDE.md > People`.
5. **Style rules**: ban the em dash? (Some people treat it as an "AI tell".)
6. **StudyBuddy** (daily review email of what they learned):
   - `off`: no email. Recall cards are still written, so it can be turned on
     later.
   - `lite`: runs on GitHub Actions in the vault's own repo. No server, free
     on GitHub's free plan for a daily run. No buttons: cards come back at
     growing intervals on their own. Guide: `docs/studybuddy-lite.md`.
   - `server`: runs on their own server (any VPS with Docker). The email has
     Knew it / Forgot / Stop buttons that adjust each card's schedule. Needs
     a domain for HTTPS. Guide: `docs/studybuddy-server.md`.

## 2. Write the files

- `vault.config.json`: `language` (code like `en`, `pt`, `es`),
  `sanitize_terms`, `rules.no_em_dash`, `studybuddy`
  (`off` | `lite` | `server`). Keep 2-space JSON.
- `CLAUDE.md`: fill **Me**, **Projects** (one line each: ``- `name`: what it
  is``), **Preferences** if they said anything about style. Remove the
  `setup:pending` comment line. If the language is not English, translate
  the prose of CLAUDE.md, but keep these headings exactly as they are, because
  the linter reads them: `## People`, `## Projects`. Keep the `TASKS.md`
  section headings in English too (Active / Waiting On / Someday / Done).
- Create `Projects/<name>/` with a `.gitkeep` for each project.
- StudyBuddy `off`: delete `.github/workflows/studybuddy-lite.yml`,
  `studybuddy/`, `docs/studybuddy-lite.md`, `docs/studybuddy-server.md`
  (ask first; say it can be restored from the kit's repo later).
  `lite`: delete `studybuddy/deploy/`. `server`: delete
  `.github/workflows/studybuddy-lite.yml`.

Then run and fix anything reported:

```
python3 -I .claude/hooks/vault-lint.py --selftest
python3 -I .claude/hooks/vault-lint.py --all
```

## 3. Private git repo (sync between devices)

If `git remote get-url origin` fails, the vault is local only. Explain: the
hooks sync with git, so a **private** GitHub repo gives backup and lets other
devices share the vault. Never a public one: this is their personal data.

If they agree and `gh` is logged in, offer to run (confirm the name first):

```
gh repo create <name> --private --source . --push
```

Otherwise show the steps to create a private repo on github.com and run
`git remote add origin <url>` and `git push -u origin main` themselves.

## 4. Capture

Show `docs/capture.md`: it has the instructions to paste into a claude.ai
project (or any chat assistant) so captures come out in the format
`/process-inbox` expects. Optional: `docs/daily-routine.md` shows how to run
`/process-inbox` automatically every day.

## 5. StudyBuddy

For `lite` or `server`, walk through the matching guide step by step. The
user types every password, app password and secret themselves (in GitHub's
settings page, in `gh secret set NAME` which prompts for the value, or in the
server's `.env`). Never ask them to paste a secret into the chat, and never
type one yourself.

## 6. Report

A short summary: what was created, the settings chosen, and the next step
("capture something today and run /process-inbox").

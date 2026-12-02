---
name: setup
description: First-run interview that turns this kit into the user's own second brain (language, projects, review cards, card privacy, git sync, StudyBuddy), and connects it to a private git repo. Use for /setup, when CLAUDE.md still has the "setup:pending" line, or when the user wants to change those settings later.
user-invocable: true
---

# Setup

This vault was created from the Second Brain Kit. Setup makes it the user's
own. Every behavior that is a matter of taste is decided here, by the user,
not by the kit. It is safe to re-run: on a second run, show the current values
and only change what the user asks for.

Keep it short and friendly. Ask with `AskUserQuestion` (at most 4 questions
per call) where options exist; free-text answers come through "Other". Don't
recommend an option unless the user asks which one you'd pick.

## 1. Interview

Ask, in this order:

1. **Language** for notes, reports and Claude's messages (e.g. English,
   Português, Español). From here on, talk to the user in that language.
2. **About you**: what you do, what you are learning, what this vault is
   for. One or two sentences is enough.
3. **Projects** you want folders for now (e.g. a side business, a course you
   teach). Each becomes `Projects/<kebab-name>/`. Zero is fine.
4. **Review cards**: should `/process-inbox` write review cards in `Recall/`
   for every note in `Notes/` and `Study/`? They are what StudyBuddy emails.
   With cards on, the linter won't let a note sync without its cards; with
   cards off, nothing is written or checked.
5. **StudyBuddy** (daily review email), only if cards are on:
   - `off`: no email for now. Cards are still written, so it can start later.
   - `lite`: runs on GitHub Actions in the vault's own repo. No server, free
     on GitHub's free plan for a daily run. No buttons: cards come back at
     growing intervals on their own. Guide: `docs/studybuddy-lite.md`.
   - `server`: runs on their own server (any VPS with Docker). The email has
     Knew it / Forgot / Stop buttons that adjust each card's schedule. Needs
     a domain for HTTPS. Guide: `docs/studybuddy-server.md`.
   For `lite` or `server`, also ask their **time zone** and the **time** they
   want the email.
6. **Card privacy**, only if cards are on. Cards go out by email, so:
   - Will they capture notes from work (clients, internal systems, ticket
     trackers)? A yes turns on two extra card checks: no ticket-like IDs
     (`ABC-123`) and no URLs. A no leaves them off; the ID check would also
     block standard names like UTF-8, SHA-256 or ISO-27001.
   - Private terms: names of employers, clients or internal systems that must
     never appear on a card. An empty list is fine. People's names are
     handled separately, through `CLAUDE.md > People`.
7. **Git sync**: should every session pull at the start and commit + push at
   the end, automatically? A yes keeps devices in sync with no git commands.
   A no leaves git to them.
8. **Style rules**: ban the em dash? (Some people treat it as an "AI tell".)

## 2. Write the files

- `vault.config.json`, 2-space JSON:
  - `language`: a code like `en`, `pt`, `es`.
  - `recall_cards`: `true` or `false`.
  - `sanitize_terms`: the private terms, or `[]`.
  - `rules.block_ticket_ids` and `rules.block_urls`: `true` only for work
    notes.
  - `rules.no_em_dash`: their answer.
  - `auto_sync`: their answer.
  - `studybuddy`: `off`, `lite` or `server` (`off` when cards are off).
- `CLAUDE.md`: fill **Me**, **Projects** (one line each: ``- `name`: what it
  is``), **Preferences** if they said anything about style. Remove the
  `setup:pending` comment line. If the language is not English, translate
  the prose of CLAUDE.md, but keep these headings exactly as they are, because
  the linter reads them: `## People`, `## Projects`. Keep the `TASKS.md`
  section headings in English too (Active / Waiting On / Someday / Done).
- Create `Projects/<name>/` with a `.gitkeep` for each project.
- StudyBuddy `off`: ask whether to delete `.github/workflows/studybuddy-lite.yml`,
  `studybuddy/`, `docs/studybuddy-lite.md` and `docs/studybuddy-server.md`
  (they can be restored from the kit's repo later). `lite`: delete
  `studybuddy/deploy/`. `server`: delete `.github/workflows/studybuddy-lite.yml`.
- StudyBuddy `lite`: set the `cron` line in
  `.github/workflows/studybuddy-lite.yml` to their send time converted to
  UTC (`minute hour * * *`). If their time zone has daylight saving, say the
  email will shift by an hour when the clocks change, because GitHub's
  schedule is always UTC.
- StudyBuddy `server`: their send time goes in `SEND_AT` and their time zone
  in `TZ_NAME`, in the server's `.env` (step 5).

Then run and fix anything reported:

```
python3 -I .claude/hooks/vault-lint.py --selftest
python3 -I .claude/hooks/vault-lint.py --all
```

## 3. Private git repo

If `git remote get-url origin` fails, the vault is local only. Explain that a
**private** GitHub repo gives backup and lets other devices share the vault,
and that StudyBuddy needs one. Never a public one: this is their personal data.

If they agree and `gh` is logged in, offer to run (confirm the name first):

```
gh repo create <name> --private --source . --push
```

Otherwise show the steps to create a private repo on github.com and run
`git remote add origin <url>` and `git push -u origin main` themselves.

## 4. Capture and permissions

Show `docs/capture.md`: it has the instructions to paste into a claude.ai
project (or any chat assistant) so captures come out in the format
`/process-inbox` expects. Optional: `docs/daily-routine.md` shows how to run
`/process-inbox` automatically every day. Every guide in `docs/` also has a
Portuguese version (`*.pt-BR.md`); point Portuguese speakers to that one.

Mention that `/process-inbox` writes many files at once, so Claude Code will
ask to approve each edit. If they'd rather not, they can switch this project
to accept edits themselves (Shift+Tab in the terminal, or the mode picker in
the app). Never change the permission mode or `.claude/settings.json`
permissions for them.

## 5. StudyBuddy

For `lite` or `server`, walk through the matching guide step by step. The
user types every password, app password and secret themselves (in GitHub's
settings page, in `gh secret set NAME` which prompts for the value, or in the
server's `.env`). Never ask them to paste a secret into the chat, and never
type one yourself.

## 6. Report

A short summary: what was created, the settings chosen, and the next step
("capture something today and run /process-inbox").

# Second Brain

<!-- setup:pending  Run /setup once: it interviews you, fills this file in and removes this line. -->

A personal vault, synced through a private git repo across every device.
This file exists so any Claude Code session, on any device, follows the
same conventions.

## Structure

- `Inbox/`: raw capture, no triage. Usually one file per day
  (`YYYY-MM-DD.md`), exported from your capture project (see
  `docs/capture.md`).
- `Processed/`: captures already digested, archived as the raw record
  (never edited after archiving).
- `Projects/<name>/`: one folder per active project, listed under Projects
  below.
- `Study/`: study material (courses, certifications, PDFs).
- `Decisions/`: one decision per file (`YYYY-MM-DD-slug.md`), with context,
  decision and why. A new decision that changes an old one: the old one gets
  "Superseded by" at the top, it is not deleted.
- `Private/`: sensitive personal documents. Local only, in `.gitignore`:
  never goes to git and does not exist on other devices. Not read or quoted
  unless asked.
- `Notes/`: loose ideas and references that are not a task or project.
- `Recall/`: review cards (JSON) generated from Notes/, Study/ and, opt-in,
  Projects/, when `vault.config.json > recall_cards` is on. Read by
  StudyBuddy, if enabled. Always written by Claude, never by hand. Contract:
  `docs/recall-spec.md`.
- `TASKS.md`: task list (Active / Waiting On / Someday / Done).
- `memory/` + the sections below: long-term memory (people, terms,
  projects).
- `docs/`, `studybuddy/`: the kit itself (how-tos and the optional review
  app).

## Daily flow

1. Capture during the day in your capture project (a claude.ai project, or
   any chat), then say "export" to get one grouped `.md`.
2. Paste the export here, saved as `Inbox/YYYY-MM-DD.md`.
3. Run `/process-inbox`: it routes each point to the right place (task,
   project, decision, memory or note), writes or revalidates the `Recall/`
   cards of the notes it touched (if `recall_cards` is on), and archives the
   original in `Processed/`.

## Skills

- `/setup`: first-run interview; also re-run it to change settings.
- `/process-inbox`: digests `Inbox/` into the right places.
- `/correct-vault`: when you correct something twice, it becomes an
  automatic check (see "Rules and enforcement").

## Sync between devices

When `vault.config.json > auto_sync` is on and the vault has a git remote,
hooks (`.claude/settings.json` + `.claude/hooks/sync.sh`) run `git pull`
(merge, never rebase) when a session starts, and commit + push when it ends
if something changed. Sync failures show up as a warning in the session and
are logged in `.git/sync.log`. With `auto_sync` off, you run git yourself.

## Memory: what lives where

- **Vault** (`memory/`, `Notes/`, `Projects/`, `Decisions/`): the knowledge
  itself. Source of truth.
- **Claude's auto-memory (`~/.claude`)**: only preferences about how to work
  with you (style, format). Don't duplicate vault facts there.

## Conventions

- Task: `- [ ] **Task** - context, for whom, due date`.
- Note: one file per distinct idea, title + date at the top.
- New project: create `Projects/<name>/` and list it under Projects below.
- Mark with `==text==` what you want to remember; with `recall_cards` on,
  it always becomes a card.
- With `recall_cards` on, every new or edited note in Notes/ or Study/ needs
  its recall revalidated (the linter checks it).
- Write notes and messages in the language set in
  `vault.config.json > language`.

## Rules and enforcement

Each rule is enforced by code, not only by this text. The linter
(`.claude/hooks/vault-lint.py`) runs after every Edit/Write and before every
sync; its error message says how to fix it. Old files are only checked when
someone touches them.

| Rule | Enforced by |
|---|---|
| Task format `- [ ] **Task** - context` | linter (TASKS.md) |
| TASKS.md has Active / Waiting On / Someday / Done | linter |
| Note in `Notes/` has title + date at the top | linter |
| Files only in the folders of Structure; new projects listed here | linter |
| `Processed/` is immutable (only new files come in) | hook blocks edits + linter at sync |
| Inbox empty after `/process-inbox` | `vault-lint.py --inbox` |
| Recall files have a valid schema (format, limits, note hash) | linter |
| Every note in Notes/ and Study/ has an up-to-date recall, if `recall_cards` is on | linter `--changed` / `--recall` |
| Cards are sanitized (no people, sanitized terms; ticket IDs and URLs if `rules.block_ticket_ids` / `block_urls` are on) | process-inbox + linter (`sanitize_terms`, People below) |
| No em dash, if `rules.no_em_dash` is on | linter |
| Destructive actions (`rm -rf`, `git push --force`, `reset --hard`) | permissions deny |

When a correction repeats, run `/correct-vault`.

## Me

(Filled in by /setup: what you do, what you are learning, what this vault is for.)

## People

<!-- One line each: - **Full Name**: role, how you know them. Names listed in bold here are never allowed on review cards. -->

## Terms

Full glossary in `memory/glossary.md`.

## Projects

<!-- One line each: - `folder-name`: what it is. The linter only accepts Projects/<folder-name>/ listed here. -->

## Preferences

<!-- How you want Claude to write and work with you. -->

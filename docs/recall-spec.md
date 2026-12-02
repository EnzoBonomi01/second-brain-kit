# Recall spec (schema v1)

[Português](recall-spec.pt-BR.md)

`Recall/` is the curated layer between your notes and StudyBuddy. One JSON
file per note, holding short review "cards" written by Claude during
`/process-inbox`. StudyBuddy never reads your notes: it only reads
`Recall/`. On a server it checks out only that folder.

All of this applies when `vault.config.json > recall_cards` is on. With it
off, no cards are written and the linter requires none.

If you change this contract, change it here first, then the linter
(`.claude/hooks/vault-lint.py`), the skill (`.claude/skills/process-inbox`)
and StudyBuddy (`studybuddy/studybuddy/recall.py`).

## What a card is

Each card becomes one block in the daily email:

```
Databases run many transactions at once, so the engine needs a way to stop
concurrent reads and writes from corrupting or blocking each other. That is
the job of the concurrency manager.

💡 MVCC (Multi-Version Concurrency Control) keeps several versions of each
   row, so readers see a consistent snapshot and never block writers.

   from note: MVCC and concurrency · 2026-08-19
```

- **`context`** comes first. It explains the domain: what field this belongs
  to, what problem the concept solves, why it matters. It must make sense to
  someone who hasn't read the note, and never talks about the note, the
  capture, the course or the date. Accurate general knowledge is fine here.
- **`fact`** is the one thing to remember: one atomic, self-contained claim
  that the note itself supports. No invented facts.
- The footer is built by StudyBuddy from the file's `title` and `date`.

## Card rules

1. 1 to 6 cards per note. Fewer, better cards. A short note gets 1 or 2.
2. `fact`: 30 to 240 characters. `context`: 80 to 400 characters, 1 to 3
   sentences.
3. One idea per card. If a fact has an "and", consider splitting it.
4. Text marked `==like this==` MUST become a card with `"highlight": true`.
   Bold text and "key point" sections are strong candidates.
5. Write in the note's language (`lang`).
6. A note with `status: unverified` in its first lines gets
   `"unverified": true` on every card. A doubtful claim gets no card.
7. **Sanitize.** Cards travel through an email provider, so they never
   contain people's names (anyone under `CLAUDE.md > People` or in
   `memory/people/`), terms in `vault.config.json > sanitize_terms`, internal
   table/field names, internal figures, or anything from `Private/`. With
   `rules.block_ticket_ids` on, no ticket or epic IDs either; with
   `rules.block_urls` on, no URLs. `/setup` turns both on for people who
   capture work notes. Teach the general concept, not a client's implementation.
   Employer or client documents (policies, codes of conduct, internal-only
   material) are skipped as `confidential`.
8. If `rules.no_em_dash` is on, no em dash in any string.

## Where it lives

`Recall/` mirrors the source path, with `.md` replaced by `.json`:

```
Notes/mvcc-and-concurrency.md      → Recall/Notes/mvcc-and-concurrency.json
Study/SQL/joins.md                 → Recall/Study/SQL/joins.json
Projects/garden/soil.md (opt-in)   → Recall/Projects/garden/soil.json
```

| Source | Rule |
|---|---|
| `Notes/**/*.md` | **Required.** Every note has a recall file, `active` (with cards) or `skip` (with a reason). |
| `Study/**/*.md` | **Required**, same as Notes. |
| `Projects/**/*.md` | **Opt-in.** Only when the note teaches a reusable concept. Sanitize hard. |
| Everything else | **Never.** |

Requiring a file for every note, even a `skip`, is deliberate: "every note
was looked at" becomes machine-checkable. Missing file = not reviewed yet =
lint error.

## Schema

UTF-8 JSON, 2-space indent, keys in this order, newline at the end
(`json.dumps(obj, indent=2, ensure_ascii=False) + "\n"`):

```json
{
  "schema": 1,
  "note_key": "7f3a9c1e",
  "source": "Notes/mvcc-and-concurrency.md",
  "title": "MVCC and concurrency",
  "date": "2026-08-19",
  "source_sha256": "3b1f...(64 hex chars)",
  "updated": "2026-11-24",
  "status": "active",
  "skip_reason": null,
  "lang": "en",
  "domain": "Databases",
  "cards": [
    {
      "id": "mvcc-keeps-row-versions",
      "context": "Databases run many transactions at once, so the engine needs a way to stop concurrent reads and writes from corrupting or blocking each other. That is the job of the concurrency manager.",
      "fact": "MVCC (Multi-Version Concurrency Control) keeps several versions of each row, so readers see a consistent snapshot and never block writers.",
      "highlight": false,
      "unverified": true
    }
  ]
}
```

| Field | Rule |
|---|---|
| `schema` | Always `1`. |
| `note_key` | 8 lowercase hex chars, random, **generated once and never changed**, even if the note moves. StudyBuddy keys its schedule on `note_key` + card `id`. Unique across `Recall/`. |
| `source` | Vault-relative path of the note. Must exist and match this file's mirrored location. |
| `title` | The note's `# Title`, without `# `. |
| `date` | `YYYY-MM-DD` when it was learned: frontmatter `date:`, else the captured date near the top. |
| `source_sha256` | sha256 hex of the note's exact bytes when the cards were last checked against it. |
| `updated` | `YYYY-MM-DD` of the last change to cards or hash. |
| `status` | `"active"` (1 to 6 cards) or `"skip"` (`cards: []`). |
| `skip_reason` | `null` when active. Otherwise: `reference` (tables, checklists, link lists), `confidential` (employer/client documents), `personal` (admin, life plans), `too-thin` (no real content yet), `duplicate` (covered elsewhere), `paused` (temporarily out of rotation, record why in `Decisions/`). |
| `lang` | Language code of the note: `en`, `pt`, `es`... |
| `domain` | Title Case, 1 to 3 words: "Databases", "Data Privacy". Reuse existing domains. StudyBuddy caps cards per domain per email. |
| `cards[].id` | kebab-case `^[a-z0-9]+(-[a-z0-9]+)*$`, at most 48 chars, unique in the file, never changed once created. |
| `cards[].highlight` | `true` only if it came from a `==highlight==`. |
| `cards[].unverified` | Mirrors the note's `status: unverified`. |

## Editing rules (they keep your review history)

When a note changes, revalidate its recall file:

- Meaning unchanged → keep the card `id`. Rewording is fine.
- Meaning changed substantially → **new** `id`; the old card is removed (its
  review history starts over, which is correct).
- New ideas → new cards. Ideas gone from the note → cards removed.
- Nothing to change → refresh `source_sha256` and `updated` only.
- Note renamed or moved → `git mv` the recall file to the new mirrored path,
  update `source`, **keep `note_key`**.
- Note deleted → delete its recall file.

## Enforcement

`vault-lint.py` checks every recall file after each write (schema, limits,
sanitizing, mirrored path, hash), checks coverage of changed notes before
each sync (`--changed`), and audits everything with `--recall`. StudyBuddy
validates each file again on its own and skips a bad file with an alert,
so one broken file never stops the email.

---
name: process-inbox
description: Digest raw capture files from Inbox/ into their proper home (TASKS.md, memory/, Notes/, Projects/, Decisions/), write the Recall/ cards of every note touched, and archive the source file to Processed/. Use when the user says to process/digest/run their inbox, or asks what's in it.
user-invocable: true
---

# Process Inbox

`Inbox/` holds raw, unsorted `.md` capture files: daily exports from the
capture project (see `docs/capture.md`), or anything else dropped in. This
skill is the "digest" step: it sorts each file's content into the right home
and archives the original.

Read `CLAUDE.md` and `vault.config.json` first. Write notes and the report in
`vault.config.json > language`.

## Step 1: Survey

List the `.md` files in `Inbox/` (ignore `.gitkeep`). If empty, say so and
stop. Otherwise read each file fully before triaging anything: content often
spans a whole file's worth of context, not just one line.

## Step 2: Classify each point

Go through each file's content (bullets, sections, paragraphs) and route
every distinct point to exactly one destination:

- **Actionable / a commitment** → append to `TASKS.md` in the format
  `- [ ] **Task** - context, for whom, due date`, under Active or Waiting
  On. If it clearly belongs to one of the projects listed in `CLAUDE.md`,
  say so in the context ("for <project>").
- **About an active project** (listed under `CLAUDE.md > Projects`) → a note
  in that project's folder, `Projects/<project>/<short-slug>.md`.
  Non-actionable project content (an idea, a decision, context) lives here
  even if a related task also went to `TASKS.md`. A project that is not
  listed yet: ask whether to create it, or file the point in `Notes/`.
- **A decision** (the user chose between options, with a reason) →
  `Decisions/YYYY-MM-DD-slug.md` with context, decision and why.
- **A fact worth remembering long-term** (a person, a recurring term or
  shorthand, not tied to one project) → `memory/glossary.md` for terms,
  `memory/people/<first-last>.md` for people. Also add the person to
  `CLAUDE.md > People` (`- **Full Name**: role`): names listed there are
  automatically banned from review cards.
- **Everything else** (a reflection, something learned, a reference, a loose
  idea worth keeping) → `Notes/`. Give each distinct idea its own file,
  `Notes/<short-slug>.md`, starting with `# Title` and a `Captured
  YYYY-MM-DD` line. Small fragments that don't deserve their own file can be
  grouped into `Notes/<date>-misc.md`. Study material that belongs to a
  course or certification goes to `Study/<topic>/` instead.

When routing content into a note, **keep the user's `==highlights==`
verbatim in the note body.** They are the required input for Recall cards
(Step 2.5): never drop, reword or unwrap them.

If something is genuinely ambiguous (could be a task or just a note), make
the call and flag it in the report rather than stopping to ask: this is a
daily habit and shouldn't have friction. The user can correct it after
reading the report.

Nothing from `Private/` is ever read, quoted or copied anywhere.

## Step 2.5: Recall

Skip this step entirely when `vault.config.json > recall_cards` is `false`.

`Recall/` is the curated layer that StudyBuddy reads to email
spaced-repetition cards. The full contract is `docs/recall-spec.md`; this is
the working summary. With `recall_cards` on, write recall files even when
StudyBuddy is off: the linter requires them, and they are ready the day it is
turned on.

For every `Notes/` or `Study/` note this run created or modified (and any
`Projects/` note that already has a recall file, or that teaches a reusable
concept worth opting in), create or revalidate `Recall/<same path>.json`
(`.md` replaced by `.json`). Read the note in full first.

When routing work-related learning, the general concept goes in `Notes/` and
gets cards; the employer- or client-specific mapping stays in `Projects/` and
usually gets no recall file.

**Card rules**
1. 1 to 6 cards per note, fewer and better. A short note gets 1 or 2.
2. `fact`: one atomic claim the note supports, 30 to 240 chars. `context`: 80
   to 400 chars, 1 to 3 sentences, explaining the domain (what field, what
   problem the concept solves, why it matters). It must stand alone and never
   mention the note, capture, course or date.
3. One idea per card. Every `==highlight==` MUST become a card with
   `"highlight": true`. Bold text and "key point" sections are strong
   candidates.
4. Write in the note's language (`lang`: `en`, `pt`, `es`...).
5. Note `status: unverified` → `"unverified": true` on every card. A claim
   that looks doubtful gets no card; mention it in the report.
6. Sanitize: cards travel by email, so they never contain people's names,
   any term in `vault.config.json > sanitize_terms` (employers, clients),
   internal table/field names, internal figures, or anything from
   `Private/`. With `rules.block_ticket_ids` on, no ticket or epic IDs; with
   `rules.block_urls` on, no URLs. Teach the general concept. Employer or
   client documents (policies, codes of conduct, internal-only material) are
   skipped as `confidential`.
7. If `rules.no_em_dash` is on, no em dash anywhere.

**Schema** (keys in this order, 2-space indent, UTF-8, newline at end):
`schema` (1), `note_key` (8 random hex chars, generated once with
`secrets.token_hex(4)`, never changed, unique across Recall/), `source`,
`title` (the note's `# Title`), `date` (when it was learned: frontmatter
`date:` or the capture date), `source_sha256` (sha256 of the note's exact
bytes), `updated` (today), `status` (`active` | `skip`), `skip_reason` (null,
or `reference` | `confidential` | `personal` | `too-thin` | `duplicate` |
`paused`), `lang`, `domain` (Title Case, 1 to 3 words, reuse existing ones),
`cards` (each: `id`, `context`, `fact`, `highlight`, `unverified`).

Write recall files with a short Python script (`json.dumps(obj, indent=2,
ensure_ascii=False) + "\n"`, `hashlib.sha256` over the note's bytes), not by
hand, so the format and hash are exact.

**Revalidating a changed note** (keeps StudyBuddy's review history):
- Same meaning → keep the card `id` (rewording is fine).
- Meaning changed substantially → new `id`, old card removed.
- New ideas → new cards; ideas gone from the note → cards removed.
- Nothing to change → just refresh `source_sha256` and `updated`.
- Note renamed/moved → `git mv` the recall file to the new mirrored path,
  update `source`, **keep `note_key`**. Note deleted → delete its recall.

## Step 3: Archive

Once a file's content has been fully routed, move it from `Inbox/` to
`Processed/`. Keep the original filename; if a file with that name already
exists there, append `-2`, `-3`, etc. Don't edit the archived file's content:
it's the raw record of what was captured.

## Step 3.5: Verify

Run the three checks and fix anything they report before writing the report:

```
python3 -I .claude/hooks/vault-lint.py --inbox
python3 -I .claude/hooks/vault-lint.py --changed
python3 -I .claude/hooks/vault-lint.py --recall
```

The first proves nothing was left in `Inbox/`; the second proves every file
you wrote follows the vault rules and, with `recall_cards` on, that every
touched note has a current recall file; the third audits all of `Recall/` and
prints the summary line (skip it when `recall_cards` is off). Say "verified:
lint clean" in the report only when every check you ran exits 0.

## Step 4: Report

A short summary grouped by destination, e.g.:

```
Processed 2026-09-14.md:
- Tasks (2): ...
- Memory: added person "X", term "Y"
- Notes (1): Notes/some-idea.md
- Recall: +<a> new cards, ~<b> revalidated, <c> skipped (<reasons>)   (only with recall_cards on)
- Judgment calls: ...
Archived to Processed/2026-09-14.md
verified: lint clean
```

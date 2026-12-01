---
name: correct-vault
description: Turn a repeated correction into a check the agent can't skip. Use for /correct-vault, or whenever the user corrects how something was filed, formatted or written in this vault ("that doesn't go there", "again?", "I told you not to...").
user-invocable: true
---

# Correct the vault

Each correction becomes structure or a check, so the next agent can't repeat
the mistake. Adapted from the `/correct` pattern in pstack by Lauren Tan.

## 1. Name the mistake class

State what went wrong in one line, and find whether it happened before:
`git log -p`, the "Rules and enforcement" table in `CLAUDE.md`, and the
memory files. A class counts once it has happened twice; a first-time
correction still gets fixed, but only gets a rule if it's cheap to enforce.

## 2. Fix it at the highest level that works

1. **Structure:** remove the wrong option. A folder that shouldn't exist gets
   merged away; a duplicated list gets one source of truth; a template
   replaces free-form notes.
2. **Config:** if the rule is a list of words (terms to keep off cards),
   add it to `vault.config.json`; the linter
   already reads it.
3. **Check:** add a rule to `.claude/hooks/vault-lint.py` whose error message
   names the fix ("Use X instead", "Move it to Y"), plus a case in its
   `--selftest`. It runs after every Edit/Write and before every sync. If old
   files already break it, the check only fires when those files are touched.
4. **Hook block:** for "never do X" actions, block it in
   `.claude/hooks/guard.py` (like edits to `Processed/`).
5. **Prose last:** only for judgment calls nothing can check. Put it in
   `CLAUDE.md` or the relevant skill, with an example of the wrong output.

## 3. Prove it

Show the new check failing on the real past mistake (recreate it in a temp
copy or point at the commit), then passing on the fix, and run
`python3 -I .claude/hooks/vault-lint.py --selftest`. A check that never failed
is unproven.

## 4. Update the table

Add or update the row in `CLAUDE.md` > "Rules and enforcement". If a row was
already there and only enforced by prose, that's a repeat: move it up a level
now. Delete prose rules once a check covers them.

**Reply:** the mistake class, the level picked, why a higher level didn't
work, and the proof.

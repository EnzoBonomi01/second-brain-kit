# Daily routine (optional)

[Português](daily-routine.pt-BR.md)

You can run `/process-inbox` by hand whenever you drop a capture in `Inbox/`.
If you'd rather have it happen on its own, schedule it.

## Claude desktop app: scheduled task

In the Claude desktop app (Code tab), create a scheduled task that runs once
a day in your vault folder, with this prompt:

```
Work in my vault at <path to your vault>. Read its CLAUDE.md first and follow
its conventions.

1. List the .md files in Inbox/ (ignore .gitkeep). If there are none, note
   "Inbox empty" and skip to step 3.
2. Otherwise follow the /process-inbox skill (.claude/skills/process-inbox/SKILL.md)
   completely: route every point, write or revalidate Recall/, archive the
   original in Processed/.
3. Run python3 -I .claude/hooks/vault-lint.py --changed and --inbox, plus
   --recall if vault.config.json has recall_cards on, and fix what they report.
4. If recall_cards is on and --recall reports notes without recall or with a
   stale one (even with an empty Inbox), write or revalidate up to 15 of
   them, following the Recall step of /process-inbox. Run --recall again at
   the end.

Never read Private/. Report what you did in a few lines.
```

Step 4 makes the routine self-healing: a note you edit by hand gets its
cards fixed within a day.

## Claude Code in a terminal

The same prompt works with `claude -p "<prompt>"` from cron or launchd,
started in the vault folder. Use a permission mode that allows file edits
in the vault, and nothing more.

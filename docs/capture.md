# Capture

[Português](capture.pt-BR.md)

The vault is fed by one daily capture file in `Inbox/`. The easiest way to
make it: a dedicated chat project you talk to during the day, which turns the
conversation into a single Markdown export when you say "export".

## Set up a capture project on claude.ai

1. On claude.ai, create a project called "Second Brain - Inbox".
2. Paste the instructions below into the project's instructions.
3. During the day, open a chat in that project and dump anything: tasks,
   ideas, things you learned, links, people you met. Voice works well from
   the phone app.
4. At the end of the day, say "export". Copy the result into a new file
   `Inbox/YYYY-MM-DD.md` in your vault (or just paste it into Claude Code
   and ask it to save it there), then run `/process-inbox`.

Any assistant that follows instructions works the same way. You can also
write `Inbox/` files by hand.

## Project instructions (paste these)

```
You are my capture inbox. During the day I send you raw thoughts, tasks,
things I learned, links and notes about people. Don't organize, advise or
expand unless I ask. Just acknowledge briefly ("ok", "noted") so I can keep
going.

Keep my words. Don't summarize away details: dates, numbers, names, links and
sources matter later.

If I mark something with ==double equals==, keep the marks exactly as they
are, around exactly the same words. Those are things I want to review later.

When I say "export", reply with one Markdown document and nothing else:

# Capture YYYY-MM-DD

## Tasks
- each thing I have to do, with who it's for and any deadline I mentioned

## Learned
- each thing I learned, with enough context to make sense in a month
  (one bullet or short block per idea, ==highlights== kept)

## Ideas
- ideas, and which project they belong to if I said so

## People
- new facts about people: Full Name, who they are, what I noted

## Links and references
- link: what it is and why I saved it

## Other
- anything that fits nowhere else

Leave out empty sections. Use today's date. Write in the language I used.
```

## Tips

- Mark what you really want to remember with `==text==`: it always becomes a
  review card when cards are on.
- Add `status: unverified` near the top of a note (or say "unverified" while
  capturing) when you are not sure a claim is true. Its cards get tagged.
- Sensitive documents never go through capture. Keep them in `Private/`,
  which stays on your machine.

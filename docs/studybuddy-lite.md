# StudyBuddy lite (GitHub Actions, no server)

[Português](studybuddy-lite.pt-BR.md)

Every day, a GitHub Actions run in your own private vault repo reads
`Recall/`, picks the cards due by spaced repetition and emails them to you.
No server, no domain, nothing to keep running.

What you give up compared with the server mode: there are no buttons in the
email. A card you don't rate simply comes back at a growing interval (1 day,
then 1.5× longer each time, up to 180 days). It still works well as a daily
nudge; for per-card control, use [server mode](studybuddy-server.md).

## What you need

- The vault pushed to a **private** GitHub repo (`/setup` does this).
- An email account that can send over SMTP. With Gmail: turn on 2-step
  verification, then create an app password at
  myaccount.google.com > Security > App passwords. Sending from your Gmail to
  the same Gmail is the simplest setup.

## Turn it on

1. Make sure `.github/workflows/studybuddy-lite.yml` and the `studybuddy/`
   folder are in your vault, and push.
2. In your repo on GitHub: Settings > Secrets and variables > Actions.
   - **Secrets** (you type them; Claude never should):
     - `SMTP_USER`: the sending address, e.g. you@gmail.com
     - `SMTP_PASSWORD`: the app password
     - `MAIL_TO`: where the email goes (can be the same address)
   - **Variables**:
     - `STUDYBUDDY_MODE` = `lite` (the switch; without it the workflow does nothing)
     - `TZ_NAME` = your time zone, e.g. `America/Sao_Paulo`
     - `STUDYBUDDY_LANG` = `en` or `pt` (email interface; cards keep their own language)

   With the GitHub CLI, from the vault folder, the same thing is
   `gh secret set SMTP_PASSWORD` (it prompts for the value) and
   `gh variable set STUDYBUDDY_MODE --body lite`.
3. Set the send time. `/setup` does it for you; to change it by hand, edit
   the `cron` line in the workflow (`minute hour * * *`, always in UTC). For
   example, 07:30 in UTC-3 is 10:30 UTC, so `30 10 * * *`. Time zones with
   daylight saving shift by an hour when the clocks change.
4. Test it: Actions tab > "StudyBuddy (lite)" > Run workflow. You should get
   the email within a minute. Running it again the same day sends nothing:
   one email per day at most.

## Optional variables

| Variable | Default | What it does |
|---|---|---|
| `CARDS_PER_EMAIL` | 5 | Cards per email |
| `MAX_NEW_PER_EMAIL` | 2 | New cards per email (raise it to get through a backlog faster) |
| `MAX_PER_DOMAIN` | 2 | Cards from the same domain per email |
| `CONTENT_DENYLIST` | none | Regex; matching cards are never sent (safety net for `sanitize_terms`) |
| `VAULT_WEB_BASE` | none | e.g. `https://github.com/you/vault/blob/main/`, links each card to its note |
| `SMTP_HOST` / `SMTP_PORT` | smtp.gmail.com / 587 | For other providers |

## How it keeps state

The schedule (which card is due when) is a small SQLite file on a branch
called `studybuddy-state`. Each run replaces that branch with one commit, so
the repo doesn't grow. Card text is never stored there: it is re-read from
`Recall/` on every run. Deleting the branch resets the schedule.

## Costs and limits

A run takes well under a minute. A private repo on GitHub's free plan
includes 2,000 Actions minutes a month, so a daily run uses a few percent of
it. GitHub may start scheduled runs some minutes late, and pauses scheduled
workflows in repos with no activity for 60 days (your daily vault syncs count
as activity).

## Troubleshooting

- No email and the run is green: check that `STUDYBUDDY_MODE` is exactly
  `lite`, and look at the run log for "nothing to send".
- Red run: the log says why. Problems with single recall files are skipped
  and reported in an alert email instead of stopping the send.

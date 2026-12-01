"""Command line: python -m studybuddy <command>

  daily [--local DIR]   sync cards, send today's email (once per day), alert on errors.
                        --local reads a Recall/ folder on disk instead of pulling the vault
                        (GitHub Actions / lite mode).
  sync [--local DIR]    sync cards from the vault (or from a local Recall/ folder)
  preview [--out F]     render the next email to an HTML file without sending or saving anything
  send-test             send a preview to the inbox (buttons don't work; nothing is saved)
  status                print card counts and the last sync
  scheduler [--at HH:MM] run `daily` every day at that time (the server container's main process)
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from . import config, db, mailer, recall, render, service, vault


def log(msg: str) -> None:
    print(f"{datetime.now().isoformat(timespec='seconds')} {msg}", flush=True)


def _sync(conn, s, local: Path | None) -> list[str]:
    """Returns warnings/errors; never raises for vault or parse problems."""
    errors: list[str] = []
    if local:
        recall_dir = local
    else:
        try:
            recall_dir = vault.update(s)
        except Exception as e:  # keep going with the cards we already have
            errors.append(f"vault git pull failed, using the cards from the last sync: {e}")
            recall_dir = s.vault_dir / "Recall"
    result = recall.load(recall_dir, s.content_denylist)
    errors += result.warnings
    for d in result.details:
        log(f"detail: {d}")
    if result.cards:
        st = recall.sync(conn, result.cards)
        db.set_meta(conn, "last_sync_ok", datetime.now(s.tz).strftime("%Y-%m-%d %H:%M"))
        log(f"sync: {len(result.cards)} cards from {result.files} files "
            f"(+{st.added} new, {st.removed} gone from the vault, {result.skipped_notes} skipped notes)")
    elif not errors:
        errors.append("Recall/ has no active cards")
    return errors


def _alert(conn, s, today: date, errors: list[str]) -> None:
    if not errors or db.get_meta(conn, "last_alert_on") == today.isoformat():
        return
    subject, body = render.alert_text(today, errors, s.lang)
    try:
        mailer.send(s, subject, None, body)
        db.set_meta(conn, "last_alert_on", today.isoformat())
        log("alert sent")
    except Exception as e:
        log(f"alert could not be sent: {e}")


def cmd_daily(s, conn, args) -> int:
    """Any failure ends up in `errors` and therefore in an alert email."""
    config.require_strong_secret(s)
    today = datetime.now(s.tz).date()
    errors: list[str] = []
    local = Path(args.local) if getattr(args, "local", None) else None
    try:
        errors += _sync(conn, s, local)
    except Exception as e:
        errors.append(f"sync failed ({type(e).__name__}); sending with the cards from the last sync")
        log(f"error: sync failed: {e!r}")
    for e in errors:
        log(f"warning: {e}")
    try:
        if service.already_sent(conn, today):
            log("today's email was already sent")
        else:
            out = service.run_daily_send(conn, s, today, lambda subj, html, text: mailer.send(s, subj, html, text))
            log(f"sent: {out.count} cards" if out else "nothing to send (no cards)")
    except Exception as e:
        errors.append(f"sending the email failed ({type(e).__name__})")
        log(f"error: send failed: {e!r}")
    _alert(conn, s, today, errors)
    return 1 if errors else 0


def cmd_sync(s, conn, args) -> int:
    errors = _sync(conn, s, Path(args.local) if args.local else None)
    for e in errors:
        log(f"warning: {e}")
    return 1 if errors else 0


def _preview_day(s, conn) -> date:
    today = datetime.now(s.tz).date()
    return today + timedelta(days=1) if service.already_sent(conn, today) else today


def cmd_preview(s, conn, args) -> int:
    day = date.fromisoformat(args.date) if args.date else _preview_day(s, conn)
    out = service.run_daily_send(conn, s, day, None)
    if not out:
        log("nothing to show (no cards)")
        return 0
    Path(args.out).write_text(out.html, encoding="utf-8")
    log(f"preview for {day.isoformat()} with {out.count} cards: {args.out}")
    return 0


def cmd_send_test(s, conn, args) -> int:
    config.require_strong_secret(s)
    day = _preview_day(s, conn)
    out = service.run_daily_send(conn, s, day, None)
    if not out:
        log("nothing to send (no cards)")
        return 0
    mailer.send(s, "[test] " + out.subject, out.html, out.text)
    log(f"test email sent with {out.count} cards (nothing was saved)")
    return 0


def cmd_scheduler(s, conn, args) -> int:
    """Long-running loop: run `daily` at the given local time. On start, if today's
    send time already passed and nothing was sent (container was down), catch up
    once. Never sends more than one email per day."""
    import time
    config.require_strong_secret(s)
    hh, mm = (int(x) for x in args.at.split(":"))
    log(f"scheduler: daily send at {args.at} ({s.tz.key})")
    while True:
        now = datetime.now(s.tz)
        if (now.hour, now.minute) >= (hh, mm) and not service.already_sent(conn, now.date()) \
                and db.get_meta(conn, "last_daily_run") != now.date().isoformat():
            db.set_meta(conn, "last_daily_run", now.date().isoformat())
            try:
                cmd_daily(s, conn, args)
            except Exception as e:  # never let the loop die
                log(f"unexpected error in daily: {e}")
        time.sleep(30)


def cmd_status(s, conn, args) -> int:
    print(service.status_line(conn, s.lang))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="studybuddy")
    sub = p.add_subparsers(dest="cmd", required=True)
    dp = sub.add_parser("daily")
    dp.add_argument("--local", help="read a local Recall/ folder instead of pulling the vault")
    sp = sub.add_parser("sync")
    sp.add_argument("--local", help="read a local Recall/ folder instead of pulling the vault")
    pp = sub.add_parser("preview")
    pp.add_argument("--out", default="preview.html")
    pp.add_argument("--date", help="YYYY-MM-DD (default: the next email)")
    sub.add_parser("send-test")
    sub.add_parser("status")
    sc = sub.add_parser("scheduler")
    sc.add_argument("--at", default="07:30", help="HH:MM in the TZ_NAME time zone")
    args = p.parse_args(argv)
    s = config.load()
    conn = db.connect(s.db_path)
    handler = {"daily": cmd_daily, "sync": cmd_sync, "preview": cmd_preview,
               "send-test": cmd_send_test, "status": cmd_status, "scheduler": cmd_scheduler}[args.cmd]
    try:
        return handler(s, conn, args)
    finally:
        conn.close()  # checkpoints the WAL into the .db file (lite mode commits that file)


if __name__ == "__main__":
    sys.exit(main())

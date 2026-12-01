"""Compose and record the daily email; apply button clicks."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime
from typing import Callable

from . import db, render, scheduler, tokens
from .config import Settings

PREVIEW_SUFFIX = ":preview"  # preview tokens are signed with another key so they never verify


@dataclass
class Composed:
    subject: str
    html: str
    text: str
    count: int


def _candidates(conn: sqlite3.Connection) -> list[scheduler.Candidate]:
    rows = conn.execute("SELECT * FROM cards WHERE in_vault=1 AND status != 'retired'").fetchall()
    return [scheduler.Candidate(
        key=(r["note_key"], r["card_id"]), status=r["status"],
        due=date.fromisoformat(r["due"]) if r["due"] else None,
        domain=r["domain"], highlight=bool(r["highlight"]), note_date=r["note_date"]) for r in rows]


def status_line(conn: sqlite3.Connection, lang: str = "en") -> str:
    s = render.t(lang)
    counts = dict(conn.execute(
        "SELECT status, COUNT(*) FROM cards WHERE in_vault=1 GROUP BY status").fetchall())
    return s["status"].format(sync=db.get_meta(conn, "last_sync_ok") or s["never"],
                              active=counts.get("active", 0) + counts.get("stopping", 0),
                              new=counts.get("new", 0), retired=counts.get("retired", 0))


def _note_url(s: Settings, source: str) -> str:
    """Optional link to the note (VAULT_WEB_BASE), only for Notes/ and Study/.
    Project notes never get a link: their path can name a client."""
    if not s.vault_web_base or not source.startswith(("Notes/", "Study/")):
        return ""
    return s.vault_web_base + source


def run_daily_send(conn: sqlite3.Connection, s: Settings, today: date,
                   deliver: Callable[[str, str, str], None] | None) -> Composed | None:
    """Select today's cards, reschedule them as "no click", render, deliver,
    and commit only if delivery succeeds. `deliver=None` is a dry run (preview):
    everything is rolled back and the buttons carry non-working tokens.
    Returns None when there is nothing to send."""
    picked = scheduler.select(_candidates(conn), today, s.cards_per_email, s.max_new_per_email, s.max_per_domain)
    if not picked:
        return None
    secret = s.secret_key + (PREVIEW_SUFFIX if deliver is None else "")
    conn.execute("BEGIN IMMEDIATE")
    try:
        send_id = conn.execute("INSERT INTO sends(sent_on, sent_at) VALUES (?, ?)",
                               (today.isoformat(), datetime.now(s.tz).isoformat(timespec="seconds"))).lastrowid
        cards = []
        for pos, cand in enumerate(picked):
            r = conn.execute("SELECT * FROM cards WHERE note_key=? AND card_id=?", cand.key).fetchone()
            item_id = conn.execute(
                "INSERT INTO send_items(send_id, note_key, card_id, position, prev_status, prev_interval) "
                "VALUES (?,?,?,?,?,?)", (send_id, *cand.key, pos, r["status"], r["interval"])).lastrowid
            out = scheduler.reschedule(r["status"], r["interval"], None, today)
            conn.execute("UPDATE cards SET status=?, interval=?, due=?, shown_count=shown_count+1, last_item_id=? "
                         "WHERE note_key=? AND card_id=?",
                         (out.status, out.interval, out.due.isoformat() if out.due else None, item_id, *cand.key))
            links = {}
            if s.buttons:
                token = tokens.make(secret, item_id)
                links = {a: f"{s.public_base_url}/r/{token}?a={a}" for a in scheduler.ACTIONS}
            cards.append(render.EmailCard(
                context=r["context"], fact=r["fact"], title=r["title"], note_date=r["note_date"],
                note_url=_note_url(s, r["source"]), unverified=bool(r["unverified"]),
                is_new=r["status"] == "new", is_final=r["status"] == "stopping", links=links))
        line = status_line(conn, s.lang)
        composed = Composed(render.subject(today, len(cards), s.lang),
                            render.email_html(today, cards, line, s.lang),
                            render.email_text(today, cards, line, s.lang), len(cards))
        if deliver is None:
            conn.execute("ROLLBACK")
        else:
            deliver(composed.subject, composed.html, composed.text)
            conn.execute("COMMIT")
        return composed
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise


def already_sent(conn: sqlite3.Connection, today: date) -> bool:
    return conn.execute("SELECT 1 FROM sends WHERE sent_on=?", (today.isoformat(),)).fetchone() is not None


@dataclass
class ClickResult:
    kind: str  # applied | stale | invalid
    title: str
    message: str


def apply_click(conn: sqlite3.Connection, s: Settings, token: str, action: str) -> ClickResult:
    txt = render.t(s.lang)
    item_id = tokens.verify(s.secret_key, token)
    if item_id is None or action not in scheduler.ACTIONS:
        return ClickResult("invalid", txt["invalid_title"], txt["invalid_msg"])
    conn.execute("BEGIN IMMEDIATE")
    try:
        item = conn.execute("SELECT i.*, s.sent_on FROM send_items i JOIN sends s ON s.id=i.send_id "
                            "WHERE i.id=?", (item_id,)).fetchone()
        if item is None:
            conn.execute("ROLLBACK")
            return ClickResult("invalid", txt["invalid_title"], txt["missing_msg"])
        card = conn.execute("SELECT * FROM cards WHERE note_key=? AND card_id=?",
                            (item["note_key"], item["card_id"])).fetchone()
        if card is None or card["last_item_id"] != item_id:
            conn.execute("ROLLBACK")
            return ClickResult("stale", txt["stale_title"], txt["stale_msg"])
        shown_on = date.fromisoformat(item["sent_on"])
        out = scheduler.reschedule(item["prev_status"], item["prev_interval"], action, shown_on)
        conn.execute("UPDATE cards SET status=?, interval=?, due=? WHERE note_key=? AND card_id=?",
                     (out.status, out.interval, out.due.isoformat() if out.due else None,
                      item["note_key"], item["card_id"]))
        conn.execute("UPDATE send_items SET action=?, acted_at=? WHERE id=?",
                     (action, datetime.now(s.tz).isoformat(timespec="seconds"), item_id))
        conn.execute("COMMIT")
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    if out.status == "retired":
        msg = txt["retired_msg"]
    elif out.status == "stopping":
        msg = txt["stopping_msg"].format(due=render.fmt_date(out.due, s.lang))
    else:
        days = (out.due - shown_on).days
        msg = txt["back_msg"].format(days=days, unit=txt["day"] if days == 1 else txt["days"],
                                     due=render.fmt_date(out.due, s.lang))
    return ClickResult("applied", txt["applied_title"].format(label=txt["labels"][action]),
                       msg + " " + txt["change_msg"])

"""Read the vault's Recall/ layer (schema v1, see docs/recall-spec.md)
and sync it into the cards table without touching scheduling state."""
from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Card:
    note_key: str
    card_id: str
    source: str
    title: str
    note_date: str
    domain: str
    lang: str
    context: str
    fact: str
    highlight: bool
    unverified: bool


@dataclass
class LoadResult:
    cards: list[Card] = field(default_factory=list)
    files: int = 0
    skipped_notes: int = 0
    rejected_cards: int = 0
    # `warnings` may go out by email, so they never contain paths or card text
    # (paths can carry client names). `details` has the full story and only
    # goes to the log (container log or Actions run log).
    warnings: list[str] = field(default_factory=list)
    details: list[str] = field(default_factory=list)


MAX_FILE_BYTES = 256 * 1024
NOTE_KEY_RE = re.compile(r"^[0-9a-f]{8}$")
CARD_ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SOURCE_RE = re.compile(r"^(Notes|Study|Projects)/(?!.*\.\.)[^\x00-\x1f]+\.md$")
LIMITS = {"title": 200, "domain": 60, "context": 600, "fact": 400}


class Invalid(ValueError):
    pass


def _str(obj: dict, key: str, limit: int | None = None) -> str:
    v = obj.get(key)
    if not isinstance(v, str) or not v.strip():
        raise Invalid(f"field '{key}' missing or not text")
    if limit and len(v) > limit:
        raise Invalid(f"field '{key}' too long ({len(v)} > {limit})")
    return v


def _parse(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise Invalid("not a regular file (symlink or special)")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise Invalid(f"file larger than {MAX_FILE_BYTES // 1024} KB")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise Invalid("the JSON is not an object")
    if data.get("schema") != 1:
        raise Invalid(f"schema {data.get('schema')!r} not supported")
    return data


def _cards(data: dict, denylist: re.Pattern | None) -> tuple[list[Card], int, list[str]]:
    note_key = _str(data, "note_key")
    if not NOTE_KEY_RE.match(note_key):
        raise Invalid("note_key out of format")
    source = _str(data, "source")
    if not SOURCE_RE.match(source):
        raise Invalid("source out of format")
    title = _str(data, "title", LIMITS["title"])
    note_date = _str(data, "date")
    date.fromisoformat(note_date)
    domain = _str(data, "domain", LIMITS["domain"])
    lang = data.get("lang") if isinstance(data.get("lang"), str) else "en"
    cards = data.get("cards")
    if not isinstance(cards, list):
        raise Invalid("'cards' is not a list")
    out, rejected, notes = [], 0, []
    for c in cards:
        if not isinstance(c, dict):
            raise Invalid("card is not an object")
        card_id = _str(c, "id")
        if not CARD_ID_RE.match(card_id) or len(card_id) > 48:
            raise Invalid("card id out of format")
        card = Card(note_key=note_key, card_id=card_id, source=source, title=title, note_date=note_date,
                    domain=domain, lang=lang, context=_str(c, "context", LIMITS["context"]),
                    fact=_str(c, "fact", LIMITS["fact"]), highlight=c.get("highlight") is True,
                    unverified=c.get("unverified") is True)
        if denylist:
            hit = next((f for f in ("title", "source", "domain", "context", "fact")
                        if denylist.search(getattr(card, f))), None)
            if hit:
                rejected += 1
                notes.append(f"card {note_key}/{card_id} blocked by the denylist (field {hit})")
                continue
        out.append(card)
    return out, rejected, notes


def load(recall_dir: Path, denylist: re.Pattern | None = None) -> LoadResult:
    """Never raises for bad files: each problem becomes a warning and the file is skipped."""
    result = LoadResult()
    if not recall_dir.is_dir() or recall_dir.is_symlink():
        result.warnings.append("Recall/ folder not found in the vault")
        return result
    root = recall_dir.resolve()
    for i, path in enumerate(sorted(recall_dir.rglob("*.json")), 1):
        result.files += 1
        data = None
        try:
            if not path.resolve().is_relative_to(root):
                raise Invalid("path outside Recall/")
            data = _parse(path)
            if data.get("status") == "skip":
                result.skipped_notes += 1
                continue
            if data.get("status") != "active":
                raise Invalid("invalid status")
            cards, rejected, notes = _cards(data, denylist)
            result.cards += cards
            result.rejected_cards += rejected
            if rejected:
                result.warnings.append(f"{rejected} card(s) of note {data['note_key']} blocked by the denylist")
            result.details += notes
        except Exception as e:  # one bad file must never stop the daily email
            key = data.get("note_key") if isinstance(data, dict) else None
            ref = f"note {key}" if isinstance(key, str) and NOTE_KEY_RE.match(key) else f"file #{i}"
            result.warnings.append(f"{ref} ignored: {type(e).__name__}")
            result.details.append(f"{path.relative_to(recall_dir.parent)}: ignored ({type(e).__name__}: {e})")
    return result


@dataclass
class SyncStats:
    added: int = 0
    updated: int = 0
    removed: int = 0
    total_in_vault: int = 0


def sync(conn: sqlite3.Connection, cards: list[Card]) -> SyncStats:
    """Upsert card text by (note_key, card_id). Schedules are kept; cards that
    left the vault are flagged in_vault=0 (never selected) and come back with
    their schedule if they reappear."""
    stats = SyncStats(total_in_vault=len(cards))
    seen = set()
    conn.execute("BEGIN")
    try:
        for c in cards:
            key = (c.note_key, c.card_id)
            if key in seen:
                continue
            seen.add(key)
            row = conn.execute("SELECT 1 FROM cards WHERE note_key=? AND card_id=?", key).fetchone()
            values = (c.source, c.title, c.note_date, c.domain, c.lang, c.context, c.fact,
                      int(c.highlight), int(c.unverified))
            if row:
                conn.execute(
                    "UPDATE cards SET source=?, title=?, note_date=?, domain=?, lang=?, context=?, fact=?, "
                    "highlight=?, unverified=?, in_vault=1 WHERE note_key=? AND card_id=?", values + key)
                stats.updated += 1
            else:
                conn.execute(
                    "INSERT INTO cards(source, title, note_date, domain, lang, context, fact, highlight, "
                    "unverified, note_key, card_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)", values + key)
                stats.added += 1
        existing = conn.execute("SELECT note_key, card_id FROM cards WHERE in_vault=1").fetchall()
        for r in existing:
            if (r["note_key"], r["card_id"]) not in seen:
                conn.execute("UPDATE cards SET in_vault=0 WHERE note_key=? AND card_id=?",
                             (r["note_key"], r["card_id"]))
                stats.removed += 1
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return stats

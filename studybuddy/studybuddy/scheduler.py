"""Spaced-repetition rules and daily card selection. Pure functions, no I/O.

Card states:
  new       never shown
  active    in rotation
  stopping  user clicked Stop: one final showing, then retired
  retired   never shown again

When a card is shown, it is rescheduled right away as if the user clicked
nothing. A click later recomputes from the state saved at show time, so the
last click wins and the "no click" default needs no follow-up job.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta

KNEW_FACTOR = 2.5
NO_CLICK_FACTOR = 1.5
MAX_INTERVAL = 180.0
STOP_FINAL_DAYS = 30

ACTIONS = ("knew", "forgot", "stop")


@dataclass(frozen=True)
class Outcome:
    status: str
    interval: float
    due: date | None  # None when retired


def _due(today: date, interval: float) -> date:
    return today + timedelta(days=max(1, math.ceil(interval - 1e-9)))


def reschedule(prev_status: str, prev_interval: float, action: str | None, shown_on: date) -> Outcome:
    """Next state for a card shown on `shown_on`, given the state it had before
    that showing and the user's action (None = no click)."""
    if action is not None and action not in ACTIONS:
        raise ValueError(f"unknown action: {action}")

    if prev_status == "stopping":
        if action == "forgot":
            return Outcome("active", 1.0, _due(shown_on, 1.0))
        return Outcome("retired", prev_interval, None)

    if action == "stop":
        return Outcome("stopping", prev_interval, shown_on + timedelta(days=STOP_FINAL_DAYS))
    if action == "forgot":
        return Outcome("active", 1.0, _due(shown_on, 1.0))

    if prev_status == "new":
        interval = KNEW_FACTOR if action == "knew" else 1.0
    else:
        factor = KNEW_FACTOR if action == "knew" else NO_CLICK_FACTOR
        interval = min(MAX_INTERVAL, max(1.0, prev_interval) * factor)
    return Outcome("active", interval, _due(shown_on, interval))


@dataclass(frozen=True)
class Candidate:
    key: tuple[str, str]  # (note_key, card_id)
    status: str
    due: date | None
    domain: str
    highlight: bool
    note_date: str


def select(cards: list[Candidate], today: date, total: int = 5, max_new: int = 2,
           max_per_domain: int = 2) -> list[Candidate]:
    """Due reviews first (most overdue first), then up to `max_new` new cards
    (highlights first). Max `max_per_domain` per domain and one card per note.
    When the caps would leave slots empty, they are relaxed: for due cards both,
    for new cards only the domain cap (one new card per note always holds)."""
    due = sorted((c for c in cards if c.status in ("active", "stopping") and c.due and c.due <= today),
                 key=lambda c: (c.due, c.key))
    new = sorted((c for c in cards if c.status == "new"),
                 key=lambda c: (not c.highlight, c.note_date, c.key))

    picked: list[Candidate] = []
    per_domain: dict[str, int] = {}
    notes: set[str] = set()

    def take(pool, limit, domain_cap, note_cap):
        n = 0
        for c in pool:
            if len(picked) >= total or n >= limit:
                break
            if c in picked or (domain_cap and per_domain.get(c.domain, 0) >= max_per_domain) \
                    or (note_cap and c.key[0] in notes):
                continue
            picked.append(c)
            per_domain[c.domain] = per_domain.get(c.domain, 0) + 1
            notes.add(c.key[0])
            n += 1
        return n

    take(due, total, domain_cap=True, note_cap=True)
    new_taken = take(new, max_new, domain_cap=True, note_cap=True)
    take(due, total, domain_cap=False, note_cap=False)
    take(new, max_new - new_taken, domain_cap=False, note_cap=True)
    return picked

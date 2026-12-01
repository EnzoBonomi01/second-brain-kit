from datetime import date, timedelta

import pytest

from studybuddy.scheduler import Candidate, reschedule, select

D = date(2026, 12, 1)


def days(out):
    return (out.due - D).days


def test_new_card_no_click_comes_back_next_day():
    out = reschedule("new", 0, None, D)
    assert (out.status, out.interval, days(out)) == ("active", 1.0, 1)


def test_knew_grows_2_5x_and_caps_at_180():
    interval, seen = 0.0, []
    status = "new"
    for _ in range(9):
        out = reschedule(status, interval, "knew", D)
        status, interval = out.status, out.interval
        seen.append(days(out))
    assert seen[:5] == [3, 7, 16, 40, 98]
    assert seen[-1] == 180 and interval == 180.0
    assert status == "active"  # Knew it never retires


def test_no_click_grows_1_5x():
    out = reschedule("active", 10, None, D)
    assert (out.interval, days(out)) == (15.0, 15)


def test_forgot_resets_to_one_day():
    out = reschedule("active", 45, "forgot", D)
    assert (out.status, out.interval, days(out)) == ("active", 1.0, 1)


def test_stop_gives_one_final_showing_in_30_days():
    out = reschedule("active", 45, "stop", D)
    assert (out.status, days(out)) == ("stopping", 30)


@pytest.mark.parametrize("action", [None, "knew", "stop"])
def test_final_showing_retires(action):
    out = reschedule("stopping", 45, action, D)
    assert out.status == "retired" and out.due is None


def test_forgot_on_final_showing_brings_it_back():
    out = reschedule("stopping", 45, "forgot", D)
    assert (out.status, out.interval, days(out)) == ("active", 1.0, 1)


def test_unknown_action_rejected():
    with pytest.raises(ValueError):
        reschedule("active", 1, "maybe", D)


def cand(i, status="active", due_offset=0, domain="A", highlight=False, note=None):
    return Candidate(key=(note or f"n{i}", f"c{i}"), status=status,
                     due=D + timedelta(days=due_offset) if status != "new" else None,
                     domain=domain, highlight=highlight, note_date="2026-01-01")


def test_due_first_most_overdue_first_then_max_two_new():
    cards = [cand(1, due_offset=-1, domain="A"), cand(2, due_offset=-5, domain="B"),
             cand(3, due_offset=1, domain="C"),  # not due yet
             cand(4, "new", domain="D"), cand(5, "new", domain="E"), cand(6, "new", domain="F")]
    keys = [c.key[1] for c in select(cards, D)]
    assert keys == ["c2", "c1", "c4", "c5"]


def test_highlights_first_among_new():
    cards = [cand(1, "new", domain="A"), cand(2, "new", domain="B", highlight=True)]
    assert [c.key[1] for c in select(cards, D)][0] == "c2"


def test_domain_cap_relaxed_due_first_then_new():
    cards = [cand(i, due_offset=-i, domain="A") for i in range(1, 5)] + [cand(9, "new", domain="A")]
    picked = select(cards, D)
    # 2 due from A under the cap; the new A card waits; due cards fill next; the new one takes the last slot
    assert [c.key[1] for c in picked] == ["c4", "c3", "c2", "c1", "c9"]


def test_single_domain_vault_still_fills_the_email():
    # 2026-12-01: every card was "Claude Developer", so the domain cap left only 2 cards
    cards = [cand(i, "new", domain="Claude Developer") for i in range(1, 30)]
    picked = select(cards, D, max_new=4)
    assert len(picked) == 4 and len({c.key[0] for c in picked}) == 4


def test_relaxed_new_still_one_per_note():
    cards = [cand(i, "new", domain="A", note="same") for i in range(1, 6)]
    assert len(select(cards, D, max_new=4)) == 1


def test_one_card_per_note_for_new_cards():
    cards = [cand(1, "new", domain="A", note="same"), cand(2, "new", domain="B", note="same"),
             cand(3, "new", domain="C", note="other")]
    picked = [c.key[1] for c in select(cards, D)]
    assert sorted(picked) == ["c1", "c3"]


def test_retired_and_not_due_never_selected():
    cards = [cand(1, "retired"), cand(2, due_offset=3)]
    assert select(cards, D) == []

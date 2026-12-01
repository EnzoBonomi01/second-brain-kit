"""End to end on a temp database: sync → send → click → next day."""
import json
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

import pytest

from studybuddy import config, db, recall, service, tokens

D = date(2026, 12, 1)


def write_note(root: Path, note_key: str, cards: list[dict], status="active", domain="Databases", unverified=False):
    path = root / "Recall" / "Notes" / f"{note_key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema": 1, "note_key": note_key, "source": f"Notes/{note_key}.md", "title": f"Note {note_key}",
        "date": "2026-08-19", "source_sha256": "0" * 64, "updated": "2026-11-24", "status": status,
        "skip_reason": None if status == "active" else "reference", "lang": "en", "domain": domain,
        "cards": [{"id": c["id"], "context": c.get("context", "Some domain context here."),
                   "fact": c.get("fact", "A fact."), "highlight": c.get("highlight", False),
                   "unverified": unverified} for c in cards] if status == "active" else [],
    }))


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "db.sqlite"))
    monkeypatch.setenv("SECRET_KEY", "t3st-s3cret-0123456789-abcdefghijkl")
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://study.example")
    monkeypatch.setenv("STUDYBUDDY_LANG", "pt")
    monkeypatch.setenv("VAULT_WEB_BASE", "https://git.example/vault/blob/main/")
    s = config.load()
    return s, db.connect(s.db_path), tmp_path


def sync(conn, root):
    res = recall.load(root / "Recall")
    return res, recall.sync(conn, res.cards)


def send(conn, s, day, sent):
    return service.run_daily_send(conn, s, day, lambda subj, html, text: sent.append((subj, html, text)))


def item_tokens(conn, s, day):
    rows = conn.execute("SELECT i.id, i.card_id FROM send_items i JOIN sends x ON x.id=i.send_id "
                        "WHERE x.sent_on=? ORDER BY position", (day.isoformat(),)).fetchall()
    return {r["card_id"]: tokens.make(s.secret_key, r["id"]) for r in rows}


def card(conn, cid):
    return conn.execute("SELECT * FROM cards WHERE card_id=?", (cid,)).fetchone()


def test_load_skips_skip_notes_and_reports_bad_files(env):
    s, conn, root = env
    write_note(root, "aaaaaaa1", [{"id": "x"}, {"id": "y"}])
    write_note(root, "bbbbbbb2", [], status="skip")
    (root / "Recall" / "Notes" / "bad.json").write_text("{not json")
    res, st = sync(conn, root)
    assert len(res.cards) == 2 and res.skipped_notes == 1
    assert len(res.warnings) == 1 and "ignored" in res.warnings[0]
    assert not any("bad.json" in w for w in res.warnings)  # paths only in details (log), never in alerts
    assert any("bad.json" in d for d in res.details)
    assert st.added == 2


def test_full_cycle(env):
    s, conn, root = env
    write_note(root, "aaaaaaa1", [{"id": "x", "fact": "MVCC keeps row versions."}, {"id": "y"}], domain="Databases")
    write_note(root, "bbbbbbb2", [{"id": "z", "highlight": True}], domain="Privacy", unverified=True)
    sync(conn, root)

    sent = []
    out = send(conn, s, D, sent)
    assert out.count == 2  # max 2 new on day one
    subj, html, text = sent[0]
    assert "Revisão do dia" in subj and "2 cards" in subj
    assert "não verificado" in html and "https://study.example/r/" in html
    assert "https://git.example/vault/blob/main/Notes/bbbbbbb2.md" in html
    assert card(conn, "z")["status"] == "active"  # highlight picked first
    assert card(conn, "z")["due"] == (D + timedelta(days=1)).isoformat()

    toks = item_tokens(conn, s, D)
    r = service.apply_click(conn, s, toks["z"], "knew")
    assert r.kind == "applied" and "3 dias" in r.message
    assert card(conn, "z")["due"] == (D + timedelta(days=3)).isoformat()

    # last click wins: change mind to Stop
    r = service.apply_click(conn, s, toks["z"], "stop")
    assert r.kind == "applied" and card(conn, "z")["status"] == "stopping"
    assert card(conn, "z")["due"] == (D + timedelta(days=30)).isoformat()

    # next day: x (unclicked) is due; new card y is held back because it's from the same note
    sent2 = []
    out2 = send(conn, s, D + timedelta(days=1), sent2)
    assert set(toks) == {"z", "x"}
    assert out2.count == 1
    assert set(item_tokens(conn, s, D + timedelta(days=1))) == {"x"}

    # day one's link for x is stale now that x appeared in a newer email
    assert service.apply_click(conn, s, toks["x"], "forgot").kind == "stale"

    # final showing of the stopped card is tagged and retires it
    final = []
    send(conn, s, D + timedelta(days=30), final)
    _, html_final, text_final = final[0]
    assert "última vez" in html_final and "[última vez" in text_final
    assert card(conn, "z")["status"] == "retired"
    assert "última vez" not in sent2[0][1]  # ordinary reviews carry no such tag


def test_invalid_and_preview_tokens_rejected(env):
    s, conn, root = env
    write_note(root, "aaaaaaa1", [{"id": "x"}])
    sync(conn, root)
    out = service.run_daily_send(conn, s, D, None)  # preview: nothing saved
    assert out.count == 1
    assert conn.execute("SELECT COUNT(*) FROM sends").fetchone()[0] == 0
    assert card(conn, "x")["status"] == "new"
    preview_token = tokens.make(s.secret_key + service.PREVIEW_SUFFIX, 1)
    assert service.apply_click(conn, s, preview_token, "knew").kind == "invalid"
    assert service.apply_click(conn, s, "1.forged", "knew").kind == "invalid"


def test_failed_delivery_saves_nothing(env):
    s, conn, root = env
    write_note(root, "aaaaaaa1", [{"id": "x"}])
    sync(conn, root)

    def boom(*a):
        raise OSError("smtp down")

    with pytest.raises(OSError):
        service.run_daily_send(conn, s, D, boom)
    assert conn.execute("SELECT COUNT(*) FROM sends").fetchone()[0] == 0
    assert card(conn, "x")["status"] == "new"


def test_resync_keeps_schedule_updates_text_and_flags_removed(env):
    s, conn, root = env
    write_note(root, "aaaaaaa1", [{"id": "x", "fact": "old"}, {"id": "y"}])
    sync(conn, root)
    send(conn, s, D, [])
    due_before = card(conn, "x")["due"]
    write_note(root, "aaaaaaa1", [{"id": "x", "fact": "new wording"}])  # y removed, x reworded
    _, st = sync(conn, root)
    assert st.removed == 1
    assert card(conn, "x")["fact"] == "new wording" and card(conn, "x")["due"] == due_before
    assert card(conn, "y")["in_vault"] == 0
    assert all(c.key[1] != "y" for c in service._candidates(conn))


def test_nothing_to_send_returns_none(env):
    s, conn, root = env
    assert service.run_daily_send(conn, s, D, lambda *a: None) is None


def test_lite_mode_has_no_buttons_and_needs_no_secret(tmp_path, monkeypatch):
    """GitHub Actions mode: no PUBLIC_BASE_URL, no SECRET_KEY, English UI by default."""
    for var in ("PUBLIC_BASE_URL", "SECRET_KEY", "STUDYBUDDY_LANG", "VAULT_WEB_BASE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "db.sqlite"))
    s = config.load()
    assert not s.buttons
    config.require_strong_secret(s)  # no links to sign, so no key needed
    conn = db.connect(s.db_path)
    write_note(tmp_path, "aaaaaaa1", [{"id": "x"}], unverified=True)
    sync(conn, tmp_path)
    sent = []
    out = send(conn, s, D, sent)
    subj, html, text = sent[0]
    assert out.count == 1 and subj.startswith("Daily review")
    assert "/r/" not in html and "/r/" not in text and "<a " not in html
    assert "growing intervals" in html and "unverified" in html and "from note:" in text
    assert card(conn, "x")["due"] == (D + timedelta(days=1)).isoformat()  # no click = default schedule

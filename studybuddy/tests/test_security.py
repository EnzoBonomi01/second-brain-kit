"""Regression tests for the security review findings F1-F4."""
import importlib
import json
import os
import re
from datetime import date
from pathlib import Path

import pytest

from studybuddy import cli, config, db, recall, service

ROOT = Path(__file__).resolve().parent.parent
STRONG = "s3cur1ty-t3st-k3y-0123456789-abcdefghij"
GOOD = {"schema": 1, "note_key": "0000000a", "source": "Notes/good.md", "title": "Good", "date": "2026-01-01",
        "status": "active", "domain": "Databases", "cards": [{"id": "ok", "context": "Some context.", "fact": "A fact."}]}


def write(root: Path, name: str, payload) -> Path:
    p = root / "Recall" / "Notes" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(payload if isinstance(payload, str) else json.dumps(payload))
    return p


def variant(**changes):
    d = json.loads(json.dumps(GOOD))
    d["note_key"] = changes.pop("note_key", "0000000b")
    card = changes.pop("card", None)
    d.update(changes)
    if card is not None:
        d["cards"] = [card]
    return d


# ---------------- F2: one bad file must never stop the email ----------------

HOSTILE = {
    "top_level_list.json": "[]",
    "top_level_null.json": "null",
    "deep_nesting.json": "[" * 100_000 + "]" * 100_000,
    "not_json.json": "{nope",
    "null_context.json": variant(card={"id": "c", "context": None, "fact": "f"}),
    "int_id.json": variant(card={"id": 7, "context": "c", "fact": "f"}),
    "bad_date.json": variant(date="yesterday"),
    "cards_not_list.json": variant(cards="nope"),
    "card_not_object.json": variant(cards=["nope"]),
    "traversal_source.json": variant(source="../../../../attacker/phish.md"),
    "bad_note_key.json": variant(note_key="../../x"),
    "huge_fact.json": variant(card={"id": "c", "context": "c", "fact": "x" * 5000}),
    "bad_status.json": variant(status="weird"),
}


def test_hostile_files_are_skipped_and_good_cards_still_load(tmp_path):
    write(tmp_path, "good.json", GOOD)
    for name, payload in HOSTILE.items():
        write(tmp_path, name, payload)
    (tmp_path / "Recall" / "Notes" / "big.json").write_bytes(b" " * (recall.MAX_FILE_BYTES + 1))
    os.symlink("/etc/hosts", tmp_path / "Recall" / "Notes" / "link.json")
    os.mkfifo(tmp_path / "Recall" / "Notes" / "fifo.json")  # would hang if opened

    res = recall.load(tmp_path / "Recall")
    assert [c.card_id for c in res.cards] == ["ok"]
    assert len(res.warnings) == len(HOSTILE) + 3


@pytest.fixture
def daily_env(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "db.sqlite"))
    monkeypatch.setenv("SECRET_KEY", STRONG)
    monkeypatch.setenv("CONTENT_DENYLIST", r"acme|proj-")
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://study.example")
    monkeypatch.setenv("STUDYBUDDY_LANG", "pt")
    monkeypatch.setattr(cli.vault, "update", lambda s: tmp_path / "Recall")
    sent = []
    monkeypatch.setattr(cli.mailer, "send", lambda s, subj, html, text: sent.append((subj, html or "", text)))
    s = config.load()
    return s, db.connect(s.db_path), tmp_path, sent


def test_daily_still_sends_and_alerts_with_a_bad_file(daily_env):
    s, conn, root, sent = daily_env
    write(root, "good.json", GOOD)
    write(root, "zz-bad.json", "[]")
    assert cli.cmd_daily(s, conn, None) == 1
    subjects = [m[0] for m in sent]
    assert any(x.startswith("Revisão do dia") for x in subjects), subjects
    assert any("problema" in x for x in subjects), subjects


def test_daily_alerts_when_sync_itself_crashes(daily_env, monkeypatch):
    s, conn, root, sent = daily_env
    write(root, "good.json", GOOD)
    cli.cmd_sync(s, conn, type("A", (), {"local": str(root / "Recall")})())
    monkeypatch.setattr(cli.recall, "sync", lambda *a: (_ for _ in ()).throw(RuntimeError("boom")))
    assert cli.cmd_daily(s, conn, None) == 1
    assert len(sent) == 2  # the email (with last sync's cards) and the alert


# ---------------- F3: no client names through titles or paths ----------------

def test_denylist_blocks_cards_by_title_and_path(tmp_path):
    write(tmp_path, "good.json", GOOD)
    write(tmp_path, "t.json", variant(note_key="0000000c", title="Acme onboarding"))
    write(tmp_path, "p.json", variant(note_key="0000000d", source="Projects/acme/geneva.md"))
    write(tmp_path, "f.json", variant(note_key="0000000e", card={"id": "c", "context": "c", "fact": "see PROJ-12"}))
    res = recall.load(tmp_path / "Recall", re.compile(r"acme|proj-", re.I))
    assert [c.note_key for c in res.cards] == ["0000000a"]
    assert res.rejected_cards == 3
    assert not any(re.search("acme|proj|geneva", w, re.I) for w in res.warnings)


def test_alert_never_contains_paths(daily_env):
    s, conn, root, sent = daily_env
    write(root, "good.json", GOOD)
    p = root / "Recall" / "Projects" / "acme" / "broken.json"
    p.parent.mkdir(parents=True)
    p.write_text("[]")
    cli.cmd_daily(s, conn, None)
    alert = next(m for m in sent if "problema" in m[0])
    assert "acme" not in alert[2].lower() and "broken" not in alert[2]


def test_project_notes_get_no_link(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "db.sqlite"))
    monkeypatch.setenv("SECRET_KEY", STRONG)
    s = config.load()
    conn = db.connect(s.db_path)
    write(tmp_path, "p.json", variant(note_key="0000000f", source="Projects/acme/x.md"))
    recall.sync(conn, recall.load(tmp_path / "Recall").cards)
    out = service.run_daily_send(conn, s, date(2026, 12, 1), None)
    assert "Projects/" not in out.html and "Projects/" not in out.text


# ---------------- F4: weak SECRET_KEY refused ----------------

@pytest.mark.parametrize("key", ["", "change-me", "dev", "short", "REPLACE_ME_WITH_token_urlsafe_32_xxxxxxxx"])
def test_weak_secret_refused(key, monkeypatch, tmp_path):
    monkeypatch.setenv("SECRET_KEY", key)
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://study.example")
    monkeypatch.setenv("DB_PATH", str(tmp_path / "db.sqlite"))
    with pytest.raises(SystemExit):
        config.require_strong_secret(config.load())
    with pytest.raises(SystemExit):  # the web app refuses to even load
        import studybuddy.web as web
        importlib.reload(web)


def test_strong_secret_accepted(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", STRONG)
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://study.example")
    config.require_strong_secret(config.load())


def test_env_example_placeholder_is_rejected(monkeypatch):
    line = next(l for l in (ROOT / "deploy" / ".env.example").read_text().splitlines() if l.startswith("SECRET_KEY="))
    monkeypatch.setenv("SECRET_KEY", line.split("=", 1)[1])
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://study.example")
    with pytest.raises(SystemExit):
        config.require_strong_secret(config.load())


# ---------------- F1: least privilege in the deployment files ----------------

def _service_block(name: str) -> str:
    text = (ROOT / "deploy" / "compose.yaml").read_text()
    m = re.search(rf"^  {name}:\n(.*?)(?=^  \w+:\n|\Z)", text, re.M | re.S)
    return m.group(1)


def test_web_container_gets_no_secrets_beyond_signing_key():
    web = _service_block("web")
    assert "env_file: web.env" in web
    assert "keys" not in web and "./data:/data" not in web and "./data/db:/data/db" in web
    assert "ports:" not in web  # only caddy is published to the host


def test_both_containers_hardened():
    text = (ROOT / "deploy" / "compose.yaml").read_text()
    for needle in ('user: "10001:10001"', "read_only: true", "cap_drop: [ALL]", "no-new-privileges:true"):
        assert needle in text
    assert re.search(r"^USER 10001", (ROOT / "Dockerfile").read_text(), re.M)

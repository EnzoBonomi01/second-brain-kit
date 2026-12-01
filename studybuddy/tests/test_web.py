import importlib
import json
from datetime import date

from fastapi.testclient import TestClient

from studybuddy import config, db, recall, service, tokens

K = "w3b-t3st-k3y-0123456789-abcdefghijkl"


def test_click_endpoint(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "db.sqlite"))
    monkeypatch.setenv("SECRET_KEY", K)
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://study.example")
    monkeypatch.setenv("STUDYBUDDY_LANG", "pt")
    import studybuddy.web as web
    importlib.reload(web)
    s = config.load()
    conn = db.connect(s.db_path)
    p = tmp_path / "Recall" / "Notes" / "n.json"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"schema": 1, "note_key": "0000000a", "source": "Notes/n.md", "title": "N", "date": "2026-01-01",
                             "status": "active", "domain": "D", "cards": [{"id": "c", "context": "ctx", "fact": "f"}]}))
    recall.sync(conn, recall.load(tmp_path / "Recall").cards)
    service.run_daily_send(conn, s, date(2026, 12, 1), lambda *a: None)
    item = conn.execute("SELECT id FROM send_items").fetchone()["id"]

    client = TestClient(web.app)
    r = client.get(f"/r/{tokens.make(K, item)}?a=forgot")
    assert r.status_code == 200 and "Anotado: Esqueci" in r.text and r.headers["cache-control"] == "no-store"
    assert client.get(f"/r/{item}.bad?a=knew").status_code == 400
    assert client.get(f"/r/{tokens.make(K, item)}?a=nope").status_code == 400
    assert client.get("/healthz").text == "ok"

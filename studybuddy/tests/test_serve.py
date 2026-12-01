"""The web container: optional self-signed TLS, and the default compose file wiring."""
import re
import ssl
from pathlib import Path

import pytest

from studybuddy import serve

ROOT = Path(__file__).resolve().parent.parent


def test_self_signed_cert_is_usable(tmp_path, monkeypatch):
    monkeypatch.setattr(serve, "CERT_DIR", str(tmp_path / "tls"))
    key, cert = serve.self_signed()
    ssl.create_default_context(ssl.Purpose.CLIENT_AUTH).load_cert_chain(cert, key)


def test_unknown_tls_mode_refused(monkeypatch):
    monkeypatch.setenv("WEB_TLS", "yes")
    with pytest.raises(SystemExit):
        serve.main()


def test_compose_puts_caddy_in_front_of_web():
    text = (ROOT / "deploy" / "compose.yaml").read_text()
    web = re.search(r"^  web:\n(.*?)(?=^  \w+:\n|\Z)", text, re.M | re.S).group(1)
    caddy = re.search(r"^  caddy:\n(.*?)(?=^  \w+:\n|^\w|\Z)", text, re.M | re.S).group(1)
    assert "http://127.0.0.1:8081/healthz" in web
    assert '"443:443"' in caddy and "env_file" not in caddy  # caddy never sees the secrets
    assert "reverse_proxy web:8081" in (ROOT / "deploy" / "Caddyfile").read_text()
    assert "studybuddy.serve" in (ROOT / "Dockerfile").read_text()

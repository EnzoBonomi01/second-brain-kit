"""Settings from environment variables (see .env.example).

Two modes, picked by PUBLIC_BASE_URL:
  server  PUBLIC_BASE_URL set: the email has Knew it / Forgot / Stop buttons that
          hit this app's web endpoint. Needs SECRET_KEY to sign the links.
  lite    PUBLIC_BASE_URL empty: no buttons and no web endpoint. Cards come back
          at growing intervals on their own (GitHub Actions mode).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

LANGUAGES = ("en", "pt")


@dataclass(frozen=True)
class Settings:
    db_path: Path
    vault_dir: Path
    vault_repo: str
    vault_branch: str
    vault_web_base: str
    git_ssh_command: str
    public_base_url: str
    secret_key: str
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    mail_from: str
    mail_to: str
    tz: ZoneInfo
    lang: str
    cards_per_email: int
    max_new_per_email: int
    max_per_domain: int
    content_denylist: re.Pattern | None

    @property
    def buttons(self) -> bool:
        return bool(self.public_base_url)


PLACEHOLDER_SECRETS = {"change-me", "changeme", "secret", "dev", "test"}
MIN_SECRET_LEN = 32


def require_strong_secret(s: Settings) -> None:
    """Called by every entry point that signs or verifies button links. A weak
    key would let anyone forge links. Lite mode has no links, so no key."""
    if not s.buttons:
        return
    key = s.secret_key
    if len(key) < MIN_SECRET_LEN or key.lower() in PLACEHOLDER_SECRETS or "replace" in key.lower():
        raise SystemExit(
            f"SECRET_KEY is missing or weak (at least {MIN_SECRET_LEN} random characters). Generate one with: "
            "python3 -c \"import secrets; print(secrets.token_urlsafe(32))\"")


def load() -> Settings:
    env = os.environ.get
    deny = env("CONTENT_DENYLIST", "").strip()
    lang = env("STUDYBUDDY_LANG", "en").strip().lower()[:2]
    return Settings(
        db_path=Path(env("DB_PATH", "data/studybuddy.db")),
        vault_dir=Path(env("VAULT_DIR", "data/vault")),
        vault_repo=env("VAULT_REPO", ""),
        vault_branch=env("VAULT_BRANCH", "main"),
        vault_web_base=env("VAULT_WEB_BASE", ""),
        git_ssh_command=env("GIT_SSH_COMMAND", ""),
        public_base_url=env("PUBLIC_BASE_URL", "").strip().rstrip("/"),
        secret_key=env("SECRET_KEY", ""),
        smtp_host=env("SMTP_HOST", "smtp.gmail.com"),
        smtp_port=int(env("SMTP_PORT", "587")),
        smtp_user=env("SMTP_USER", ""),
        smtp_password=env("SMTP_PASSWORD", ""),
        mail_from=env("MAIL_FROM", "") or env("SMTP_USER", ""),
        mail_to=env("MAIL_TO", "") or env("SMTP_USER", ""),
        tz=ZoneInfo(env("TZ_NAME", "UTC")),
        lang=lang if lang in LANGUAGES else "en",
        cards_per_email=int(env("CARDS_PER_EMAIL", "5")),
        max_new_per_email=int(env("MAX_NEW_PER_EMAIL", "2")),
        max_per_domain=int(env("MAX_PER_DOMAIN", "2")),
        content_denylist=re.compile(deny, re.IGNORECASE) if deny else None,
    )

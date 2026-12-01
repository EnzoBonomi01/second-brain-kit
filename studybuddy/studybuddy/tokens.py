"""Signed tokens for the email buttons: one per shown card (send_items.id)."""
from __future__ import annotations

import base64
import hashlib
import hmac


def _sig(secret: str, item_id: int) -> str:
    mac = hmac.new(secret.encode(), f"item:{item_id}".encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(mac[:12]).decode().rstrip("=")


def make(secret: str, item_id: int) -> str:
    if not secret:
        raise RuntimeError("SECRET_KEY is not set")
    return f"{item_id}.{_sig(secret, item_id)}"


def verify(secret: str, token: str) -> int | None:
    try:
        raw_id, sig = token.split(".", 1)
        item_id = int(raw_id)
    except ValueError:
        return None
    if not secret or not hmac.compare_digest(sig, _sig(secret, item_id)):
        return None
    return item_id

"""SMTP delivery with STARTTLS (e.g. Gmail with an app password)."""
from __future__ import annotations

import smtplib
from email.message import EmailMessage
from email.utils import make_msgid

from .config import Settings


def send(s: Settings, subject: str, html: str | None, text: str) -> None:
    if not (s.smtp_user and s.smtp_password and s.mail_to):
        raise RuntimeError("SMTP_USER, SMTP_PASSWORD and MAIL_TO must be set")
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"StudyBuddy <{s.mail_from}>"
    msg["To"] = s.mail_to
    msg["Message-ID"] = make_msgid(domain="studybuddy.local")
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=30) as smtp:
        smtp.starttls()
        smtp.login(s.smtp_user, s.smtp_password)
        smtp.send_message(msg)

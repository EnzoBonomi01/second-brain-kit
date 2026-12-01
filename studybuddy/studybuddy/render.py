"""The daily email (HTML + plain text) and the button confirmation pages.
UI text follows STUDYBUDDY_LANG (en or pt); card text stays in the note's own language."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from html import escape

STRINGS = {
    "en": {
        "buttons": {"knew": "✅ Knew it", "forgot": "🔁 Forgot", "stop": "🚫 Stop"},
        "labels": {"knew": "Knew it", "forgot": "Forgot", "stop": "Stop"},
        "tag_final": "last time", "tag_new": "new", "tag_unverified": "unverified",
        "date": "%Y-%m-%d", "short_date": "%b %d",
        "title": "Daily review", "card": "card", "cards": "cards", "from_note": "from note:",
        "footer_buttons": "No click: the card comes back at 1.5× its interval.",
        "footer_lite": "Cards come back at growing intervals on their own.",
        "status": "All good · last sync {sync} · {active} in rotation, {new} new in the queue, {retired} retired.",
        "never": "never",
        "alert_subject": "⚠️ StudyBuddy: problem in the {day} run",
        "alert_intro": "The StudyBuddy daily run hit problems:",
        "alert_outro": "This alert is sent at most once a day.",
        "invalid_title": "Invalid link", "invalid_msg": "This link is not valid. Use the buttons in the latest email.",
        "missing_msg": "This card was not found.",
        "stale_title": "Already updated", "stale_msg": "This card showed up in a newer email. Use the buttons there.",
        "applied_title": "Noted: {label}",
        "retired_msg": "This card won't show up again.",
        "stopping_msg": "It shows up one last time on {due}, then leaves the rotation.",
        "back_msg": "It comes back in {days} {unit} ({due}).", "day": "day", "days": "days",
        "change_msg": "You can click another button to change it.",
        "root_msg": "Nothing to see here. The buttons are in the email.",
        "html_lang": "en",
    },
    "pt": {
        "buttons": {"knew": "✅ Sabia", "forgot": "🔁 Esqueci", "stop": "🚫 Parar"},
        "labels": {"knew": "Sabia", "forgot": "Esqueci", "stop": "Parar"},
        "tag_final": "última vez", "tag_new": "novo", "tag_unverified": "não verificado",
        "date": "%d/%m/%Y", "short_date": "%d/%m",
        "title": "Revisão do dia", "card": "card", "cards": "cards", "from_note": "da nota:",
        "footer_buttons": "Sem clique, o card volta com intervalo 1,5×.",
        "footer_lite": "Os cards voltam sozinhos, com intervalos cada vez maiores.",
        "status": "Tudo ok · última sync {sync} · {active} em rotação, {new} novos na fila, {retired} aposentados.",
        "never": "nunca",
        "alert_subject": "⚠️ StudyBuddy: problema no job de {day}",
        "alert_intro": "O job diário do StudyBuddy encontrou problemas:",
        "alert_outro": "Este alerta é enviado no máximo uma vez por dia.",
        "invalid_title": "Link inválido", "invalid_msg": "Esse link não é válido. Use os botões do email mais recente.",
        "missing_msg": "Esse card não foi encontrado.",
        "stale_title": "Já atualizado", "stale_msg": "Esse card já apareceu num email mais recente. Use os botões de lá.",
        "applied_title": "Anotado: {label}",
        "retired_msg": "Esse card não aparece mais.",
        "stopping_msg": "Ele aparece uma última vez em {due} e depois sai da rotação.",
        "back_msg": "Ele volta em {days} {unit} ({due}).", "day": "dia", "days": "dias",
        "change_msg": "Pode clicar em outro botão pra mudar.",
        "root_msg": "Nada pra ver aqui. Os botões ficam no email.",
        "html_lang": "pt-BR",
    },
}

ACTIONS = ("knew", "forgot", "stop")


def t(lang: str) -> dict:
    return STRINGS.get(lang, STRINGS["en"])


@dataclass(frozen=True)
class EmailCard:
    context: str
    fact: str
    title: str
    note_date: str
    note_url: str
    unverified: bool
    is_new: bool
    links: dict[str, str]  # action -> URL; empty in lite mode
    is_final: bool = False  # last showing after a Stop click


def tags(c: EmailCard, lang: str) -> list[str]:
    s = t(lang)
    return [tag for tag, on in ((s["tag_final"], c.is_final), (s["tag_new"], c.is_new),
                                (s["tag_unverified"], c.unverified)) if on]


def fmt_date(iso: str | date, lang: str) -> str:
    d = date.fromisoformat(iso) if isinstance(iso, str) else iso
    return d.strftime(t(lang)["date"])


def _plural(n: int, lang: str) -> str:
    s = t(lang)
    return s["card"] if n == 1 else s["cards"]


def subject(today: date, n: int, lang: str = "en") -> str:
    s = t(lang)
    return f"{s['title']} · {today.strftime(s['short_date'])} · {n} {_plural(n, lang)}"


def _footer(cards: list[EmailCard], lang: str) -> str:
    s = t(lang)
    return s["footer_buttons"] if any(c.links for c in cards) else s["footer_lite"]


def email_html(today: date, cards: list[EmailCard], status_line: str, lang: str = "en") -> str:
    s = t(lang)
    blocks = []
    for c in cards:
        card_tags = tags(c, lang)
        tag_html = "".join(
            f'<span style="display:inline-block;font-size:11px;color:#6b6358;border:1px solid #d9d2c5;'
            f'border-radius:10px;padding:1px 8px;margin-right:6px">{escape(tg)}</span>' for tg in card_tags)
        buttons = "".join(
            f'<a href="{escape(c.links[a])}" style="display:inline-block;margin:0 8px 8px 0;padding:9px 14px;'
            f'border:1px solid #d9d2c5;border-radius:8px;color:#2b2722;text-decoration:none;'
            f'font-size:14px;background:#fffdf9">{s["buttons"][a]}</a>' for a in ACTIONS if a in c.links)
        title = (f'<a href="{escape(c.note_url)}" style="color:#7a5c2e">{escape(c.title)}</a>'
                 if c.note_url else escape(c.title))
        blocks.append(f"""
<tr><td style="padding:22px 24px;border-top:1px solid #ece6db">
  {f'<div style="margin-bottom:10px">{tag_html}</div>' if card_tags else ''}
  <p style="margin:0 0 14px;color:#4a443c;font-size:15px;line-height:1.55">{escape(c.context)}</p>
  <p style="margin:0 0 14px;color:#1f1b16;font-size:17px;line-height:1.5;font-weight:600">💡 {escape(c.fact)}</p>
  <p style="margin:0 0 16px;font-size:13px;color:#7a7266">{s['from_note']} {title} · {fmt_date(c.note_date, lang)}</p>
  {f'<div>{buttons}</div>' if buttons else ''}
</td></tr>""")
    return f"""<!doctype html>
<html lang="{s['html_lang']}"><body style="margin:0;padding:24px 12px;background:#f4efe6;font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;margin:0 auto;background:#fffdf9;border-radius:14px;border:1px solid #e6dfd2">
<tr><td style="padding:22px 24px 14px">
  <div style="font-size:13px;color:#7a7266;letter-spacing:.04em;text-transform:uppercase">StudyBuddy</div>
  <div style="font-size:22px;color:#1f1b16;font-weight:700;margin-top:4px">{s['title']} · {today.strftime(s['short_date'])}</div>
</td></tr>
{''.join(blocks)}
<tr><td style="padding:16px 24px 20px;border-top:1px solid #ece6db;font-size:12px;color:#9a9286;line-height:1.5">
  {escape(_footer(cards, lang))} {escape(status_line)}
</td></tr>
</table></body></html>"""


def email_text(today: date, cards: list[EmailCard], status_line: str, lang: str = "en") -> str:
    s = t(lang)
    out = [f"{s['title']} · {today.strftime(s['short_date'])}", ""]
    for i, c in enumerate(cards, 1):
        card_tags = tags(c, lang)
        out.append(f"{i}. {'[' + ', '.join(card_tags) + '] ' if card_tags else ''}{c.context}")
        out.append(f"   💡 {c.fact}")
        out.append(f"   {s['from_note']} {c.title} · {fmt_date(c.note_date, lang)}"
                   + (f" ({c.note_url})" if c.note_url else ""))
        for a in ACTIONS:
            if a in c.links:
                out.append(f"   {s['buttons'][a]}: {c.links[a]}")
        out.append("")
    out.append(f"{_footer(cards, lang)} {status_line}")
    return "\n".join(out)


def alert_text(today: date, errors: list[str], lang: str = "en") -> tuple[str, str]:
    s = t(lang)
    body = "\n".join([s["alert_intro"], ""] + [f"- {e}" for e in errors] + ["", s["alert_outro"]])
    return s["alert_subject"].format(day=today.strftime(s["short_date"])), body


def page(title: str, message: str, lang: str = "en") -> str:
    return f"""<!doctype html><html lang="{t(lang)['html_lang']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title></head>
<body style="margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#f4efe6;
font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;padding:16px">
<div style="max-width:420px;background:#fffdf9;border:1px solid #e6dfd2;border-radius:14px;padding:28px 24px;text-align:center">
<div style="font-size:20px;font-weight:700;color:#1f1b16;margin-bottom:10px">{escape(title)}</div>
<div style="font-size:15px;color:#4a443c;line-height:1.5">{escape(message)}</div>
</div></body></html>"""

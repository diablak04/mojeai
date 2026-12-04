"""Powiadomienia mailowe - wysyła e-mail z pytaniem odwiedzającego i odpowiedzią bota.

Konfiguracja w local_settings.py (gitignored) ALBO w zmiennych środowiskowych:
    SMTP_HOST   (domyślnie smtp.gmail.com)
    SMTP_PORT   (domyślnie 465, SSL)
    SMTP_USER   Twój adres Gmail, z którego wysyłamy
    SMTP_PASS   Gmail App Password (16 znaków, NIE zwykłe hasło)
    NOTIFY_TO   dokąd wysyłać powiadomienia (domyślnie = SMTP_USER, czyli do siebie)

Jeśli brak konfiguracji -> funkcja po cichu nic nie robi (czat działa normalnie).
Używa tylko biblioteki standardowej (smtplib) - zero dodatkowych zależności.
"""

import os
import smtplib
import ssl
from email.message import EmailMessage


def _cfg(name, default=None):
    val = os.environ.get(name)
    if val is not None:
        return val
    try:
        import local_settings
        return getattr(local_settings, name, default)
    except ImportError:
        return default


SMTP_HOST = _cfg("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(_cfg("SMTP_PORT", 465))
SMTP_USER = _cfg("SMTP_USER")
SMTP_PASS = _cfg("SMTP_PASS")
NOTIFY_TO = _cfg("NOTIFY_TO") or SMTP_USER


def enabled() -> bool:
    return bool(SMTP_USER and SMTP_PASS and NOTIFY_TO)


def send(subject: str, body: str) -> None:
    """Wyślij maila. Rzuca wyjątkiem przy błędzie SMTP - wołaj w tle/try-except."""
    if not enabled():
        return
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = SMTP_USER
    msg["To"] = NOTIFY_TO
    msg.set_content(body)
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ctx, timeout=20) as s:
        s.login(SMTP_USER, SMTP_PASS)
        s.send_message(msg)

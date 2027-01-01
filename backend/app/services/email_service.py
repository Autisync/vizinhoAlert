"""Plain SMTP email: the backup when no push can be sent. Off until SMTP_HOST and SMTP_FROM are set."""
import asyncio
import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import settings

log = logging.getLogger("vizinhoalert.email")


def email_enabled() -> bool:
    return bool(settings.SMTP_HOST and settings.SMTP_FROM)


def _send(to: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = settings.SMTP_FROM, to, " ".join(subject.split())
    message.set_content(body)
    context = ssl.create_default_context()
    if settings.SMTP_PORT == 465:
        smtp = smtplib.SMTP_SSL(settings.SMTP_HOST, 465, timeout=10, context=context)
    else:
        smtp = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10)
    with smtp:
        if settings.SMTP_PORT != 465:
            smtp.starttls(context=context)  # never send a password or an address in clear text
        if settings.SMTP_USER:
            smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        smtp.send_message(message)


async def send_email(to: str, subject: str, body: str) -> bool:
    if not email_enabled():
        return False
    try:
        await asyncio.to_thread(_send, to, subject, body)
        return True
    except (OSError, smtplib.SMTPException, ValueError) as exc:
        log.warning("email send failed: %s", type(exc).__name__)  # the message may hold the address
        return False

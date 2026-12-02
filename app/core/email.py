import logging
from email.message import EmailMessage

import aiosmtplib

from app.core.config import get_settings


logger = logging.getLogger(__name__)


class EmailService:
    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: str | None = None,
    ) -> None:
        settings = get_settings()

        if not settings.SMTP_ENABLED:
            raise RuntimeError("SMTP email service is disabled")

        if not settings.SMTP_HOST or not settings.SMTP_FROM_EMAIL:
            raise RuntimeError("SMTP configuration is incomplete")

        message = EmailMessage()

        message["From"] = (
            f"{settings.SMTP_FROM_NAME} "
            f"<{settings.SMTP_FROM_EMAIL}>"
        )
        message["To"] = to_email
        message["Subject"] = subject

        message.set_content(body)

        if html_body:
            message.add_alternative(
                html_body,
                subtype="html",
            )

        try:
            await aiosmtplib.send(
                message,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USERNAME or None,
                password=(
                    settings.SMTP_PASSWORD.get_secret_value()
                    or None
                ),
                start_tls=settings.SMTP_USE_TLS,
                use_tls=settings.SMTP_USE_SSL,
            )

            logger.info("Email sent successfully to %s", to_email)

        except Exception:
            logger.exception("Failed to send email to %s", to_email)
            raise

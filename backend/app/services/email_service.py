
import html
import logging

import httpx

from app.core.config import settings


logger = logging.getLogger(__name__)


class EmailDeliveryError(Exception):
    """Raised when a verification email cannot be delivered."""


class EmailService:
    """Send transactional emails using the Resend API."""

    RESEND_API_URL = "https://api.resend.com/emails"

    @staticmethod
    async def send_verification_email(
        *,
        recipient_email: str,
        token: str,
    ) -> None:
        api_key = settings.resend_api_key

        if api_key is None or not api_key.get_secret_value():
            raise EmailDeliveryError(
                "Email service is not configured."
            )

        frontend_url = settings.frontend_url.rstrip("/")
        verification_url = (
            f"{frontend_url}/verify-email?token={token}"
        )

        safe_email = html.escape(recipient_email)

        payload = {
            "from": settings.email_from,
            "to": [recipient_email],
            "subject": "Verify your MindLift AI email address",
            "html": f"""
                <div style="font-family: Arial, sans-serif;
                            max-width: 600px; margin: auto;">
                    <h2>Welcome to MindLift AI!</h2>

                    <p>Hello {safe_email},</p>

                    <p>
                        Please verify your email address to activate
                        your MindLift AI account.
                    </p>

                    <p style="margin: 30px 0;">
                        <a href="{verification_url}"
                           style="background-color: #2563eb;
                                  color: white;
                                  padding: 12px 22px;
                                  text-decoration: none;
                                  border-radius: 6px;">
                            Verify Email Address
                        </a>
                    </p>

                    <p>
                        This verification link expires in
                        {settings.email_verification_expire_minutes}
                        minutes.
                    </p>

                    <p>
                        If you did not create this account,
                        you can ignore this email.
                    </p>

                    <p>MindLift AI Team</p>
                </div>
            """,
            "text": (
                "Welcome to MindLift AI!\n\n"
                "Verify your email address using this link:\n"
                f"{verification_url}\n\n"
                f"This link expires in "
                f"{settings.email_verification_expire_minutes} minutes."
            ),
        }

        headers = {
            "Authorization": f"Bearer {api_key.get_secret_value()}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(10.0)
            ) as client:
                response = await client.post(
                    EmailService.RESEND_API_URL,
                    json=payload,
                    headers=headers,
                )
                response.raise_for_status()

        except httpx.HTTPStatusError as exc:
            logger.error(
                "Resend rejected verification email. HTTP status: %s",
                exc.response.status_code,
            )
            raise EmailDeliveryError(
                "Verification email could not be sent."
            ) from None

        except httpx.RequestError:
            logger.exception(
                "Network error while sending verification email."
            )
            raise EmailDeliveryError(
                "Email service is temporarily unavailable."
            ) from None

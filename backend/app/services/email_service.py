"""
Email service — sends transactional emails via Flask-Mail.
All templates are plain-text to avoid HTML injection risks.
"""
import json
import logging
import threading
import urllib.error
import urllib.request
from flask import current_app
from flask_mail import Message

from app.extensions import mail

logger = logging.getLogger(__name__)


RESEND_URL = "https://api.resend.com/emails"


def _post_resend(api_key: str, sender: str, subject: str, recipient: str, body: str) -> None:
    """Send one email through Resend's HTTP API. Raises on any failure."""
    payload = json.dumps(
        {"from": sender, "to": [recipient], "subject": subject, "text": body}
    ).encode("utf-8")
    req = urllib.request.Request(
        RESEND_URL,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            # Resend's edge rejects requests that carry no User-Agent.
            "User-Agent": "orderoasis-api/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310 (fixed https URL)
            resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"Resend rejected the email (HTTP {exc.code}): {detail}") from None


def _deliver(app, subject: str, recipient: str, body: str) -> None:
    """Hand the message to the configured transport. Never raises."""
    api_key = app.config.get("RESEND_API_KEY", "")
    sender = app.config.get("MAIL_DEFAULT_SENDER", "noreply@orderoasis.com")
    if api_key:
        try:
            _post_resend(api_key, sender, subject, recipient, body)
            logger.info("Email sent", extra={"subject": subject, "to": recipient[:3] + "***", "via": "resend"})
        except Exception as exc:
            logger.error("Failed to send email", extra={"subject": subject, "error": str(exc)})
        return
    try:
        with app.app_context():
            msg = Message(
                subject=subject,
                recipients=[recipient],
                body=body,
                sender=app.config.get("MAIL_DEFAULT_SENDER", "noreply@orderoasis.com"),
            )
            mail.send(msg)
        logger.info("Email sent", extra={"subject": subject, "to": recipient[:3] + "***"})
    except Exception as exc:
        logger.error("Failed to send email", extra={"subject": subject, "error": str(exc)})


def _send(subject: str, recipient: str, body: str) -> None:
    """
    Fire-and-forget. Email must never slow down or break a request:
    - no mail credentials configured (Resend key or SMTP password) -> skip
    - otherwise send from a background thread, because an SMTP connection that
      hangs (blocked port, slow server) would otherwise stall the HTTP response.
    """
    app = current_app._get_current_object()
    if not (app.config.get("RESEND_API_KEY") or app.config.get("MAIL_PASSWORD")):
        logger.info("Email skipped: no mail credentials configured", extra={"subject": subject})
        return
    if app.config.get("TESTING"):
        _deliver(app, subject, recipient, body)
        return
    threading.Thread(
        target=_deliver, args=(app, subject, recipient, body), daemon=True
    ).start()


def send_verification_email(user_email: str, first_name: str, token: str) -> None:
    base_url = current_app.config["FRONTEND_URL"]
    link = f"{base_url}/verify-email?token={token}"
    body = (
        f"Hi {first_name},\n\n"
        f"Welcome to OrderOasis! Please verify your email address by clicking the link below:\n\n"
        f"{link}\n\n"
        f"This link expires in 24 hours.\n\n"
        f"If you did not create an account, please ignore this email.\n\n"
        f"— The OrderOasis Team"
    )
    _send("Verify your OrderOasis email", user_email, body)


def send_password_reset_email(user_email: str, first_name: str, token: str) -> None:
    base_url = current_app.config["FRONTEND_URL"]
    link = f"{base_url}/reset-password?token={token}"
    body = (
        f"Hi {first_name},\n\n"
        f"We received a request to reset your OrderOasis password.\n\n"
        f"Reset your password here:\n{link}\n\n"
        f"This link expires in 1 hour. If you did not request a reset, ignore this email.\n\n"
        f"— The OrderOasis Team"
    )
    _send("Reset your OrderOasis password", user_email, body)


def send_order_confirmation_email(user_email: str, first_name: str, order_id: str) -> None:
    body = (
        f"Hi {first_name},\n\n"
        f"Your order #{order_id[:8].upper()} has been received!\n\n"
        f"We'll notify you as the restaurant confirms and prepares your food.\n\n"
        f"— The OrderOasis Team"
    )
    _send(f"Order #{order_id[:8].upper()} confirmed", user_email, body)


def send_order_status_email(
    user_email: str, first_name: str, order_id: str, new_status: str
) -> None:
    status_messages = {
        "confirmed": "Your order has been confirmed by the restaurant.",
        "preparing": "The restaurant is now preparing your order.",
        "out_for_delivery": "Your order is on its way!",
        "delivered": "Your order has been delivered. Enjoy your meal!",
        "cancelled": "Your order has been cancelled.",
        "refunded": "Your refund has been processed.",
    }
    message = status_messages.get(new_status, f"Your order status is now: {new_status}.")
    body = (
        f"Hi {first_name},\n\n"
        f"Update for order #{order_id[:8].upper()}:\n\n"
        f"{message}\n\n"
        f"— The OrderOasis Team"
    )
    _send(f"Order #{order_id[:8].upper()} update", user_email, body)

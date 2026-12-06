import logging
import os
import smtplib
from email.message import EmailMessage

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.commercial import Notification

logger = logging.getLogger("marginly.notifications")


class EmailService:
    """
    Branded email & in-app notification dispatcher with idempotency controls.
    Uses SMTP when SMTP_HOST is configured; always persists in-app notifications when db+user_id are provided.
    Never logs manuscript contents or sensitive tokens.
    """

    def _render_html(self, title: str, body_text: str) -> str:
        paragraphs = "".join(f"<p style='margin:0 0 12px;color:#334155;font-size:14px;line-height:1.6'>{line}</p>" for line in body_text.split("\n\n") if line.strip())
        return (
            "<!doctype html><html><body style='font-family:Inter,Arial,sans-serif;background:#f8fafc;padding:24px'>"
            "<div style='max-width:560px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;padding:28px'>"
            "<div style='font-size:18px;font-weight:800;color:#0f172a;margin-bottom:16px'>Margin<span style='color:#2563eb'>ly</span></div>"
            f"<h2 style='font-size:16px;color:#0f172a;margin:0 0 14px'>{title}</h2>"
            f"{paragraphs}"
            "<hr style='border:none;border-top:1px solid #e2e8f0;margin:20px 0'/>"
            f"<p style='font-size:11px;color:#64748b;margin:0'>Marginly Academic Editorial Team • {settings.SUPPORT_EMAIL}</p>"
            "</div></body></html>"
        )

    def send_notification(
        self,
        recipient_email: str,
        subject: str,
        message_body: str,
        db: Session | None = None,
        user_id: int | None = None,
        kind: str = "info",
        idempotency_key: str | None = None,
    ) -> bool:
        if db is not None and user_id is not None:
            if idempotency_key:
                existing = db.query(Notification).filter(Notification.idempotency_key == idempotency_key).first()
                if existing:
                    return False
            db.add(
                Notification(
                    user_id=user_id,
                    title=subject[:200],
                    message=message_body,
                    kind=kind,
                    idempotency_key=idempotency_key,
                )
            )
            db.flush()

        smtp_host = os.getenv("SMTP_HOST", "")
        if smtp_host:
            try:
                smtp_port = int(os.getenv("SMTP_PORT", "587"))
                smtp_user = os.getenv("SMTP_USER", "")
                smtp_pass = os.getenv("SMTP_PASS", "")
                msg = EmailMessage()
                msg["Subject"] = subject
                msg["From"] = f"{settings.EMAILS_FROM_NAME} <{settings.EMAILS_FROM_EMAIL}>"
                msg["To"] = recipient_email
                msg.set_content(message_body)
                msg.add_alternative(self._render_html(subject, message_body), subtype="html")
                with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
                    server.starttls()
                    if smtp_user and smtp_pass:
                        server.login(smtp_user, smtp_pass)
                    server.send_message(msg)
            except Exception as exc:
                logger.warning("SMTP dispatch failed (notification saved in-app): %s", exc)
        else:
            logger.info("Marginly notification queued | to=%s | subject=%s", recipient_email, subject)
        return True

    def notify_request_received(self, email: str, request_title: str, request_id: int, db: Session | None = None, user_id: int | None = None):
        self.send_notification(
            email,
            f"[Marginly] Request #{request_id} Received - Under Academic Review",
            f"Dear Author,\n\nYour manuscript '{request_title}' (Request #{request_id}) has been received and is under preliminary assessment.",
            db=db,
            user_id=user_id,
            kind="order",
            idempotency_key=f"req_received_{request_id}",
        )

    def notify_payment_confirmed(self, email: str, request_title: str, request_id: int, amount: int, db: Session | None = None, user_id: int | None = None):
        self.send_notification(
            email,
            f"[Marginly] Payment Verified & Deliverables Unlocked - Request #{request_id}",
            f"Dear Author,\n\nWe have verified your payment of ₹{amount:,} INR for '{request_title}' (Request #{request_id}). Your final deliverables and receipt are now unlocked.",
            db=db,
            user_id=user_id,
            kind="payment",
            idempotency_key=f"pay_confirmed_{request_id}",
        )

    def notify_payment_rejected(self, email: str, request_title: str, request_id: int, reason: str, db: Session | None = None, user_id: int | None = None):
        self.send_notification(
            email,
            f"[Marginly] Payment Verification Update - Request #{request_id}",
            f"Dear Author,\n\nYour UTR submission for '{request_title}' (Request #{request_id}) could not be verified: {reason}. Please re-submit a valid 12-digit UTR in your dashboard.",
            db=db,
            user_id=user_id,
            kind="warning",
        )

    def notify_ready_for_preview(self, email: str, request_title: str, request_id: int, db: Session | None = None, user_id: int | None = None):
        self.send_notification(
            email,
            f"[Marginly] Watermarked Preview Ready - Request #{request_id}",
            f"Dear Author,\n\nYour edited manuscript '{request_title}' (Request #{request_id}) is ready for Page-1 preview and payment.",
            db=db,
            user_id=user_id,
            kind="order",
            idempotency_key=f"ready_preview_{request_id}",
        )


email_service = EmailService()

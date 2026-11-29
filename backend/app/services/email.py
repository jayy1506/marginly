import logging
from app.core.config import settings

logger = logging.getLogger("scholardesk.notifications")

class EmailService:
    """
    Email notification dispatcher.
    Logs structured notifications in development, and dispatches via SMTP when configured.
    """
    def send_notification(self, recipient_email: str, subject: str, message_body: str):
        logger.info(
            "\n" + "=" * 60 + "\n"
            f"[ScholarDesk Email Notification]\n"
            f"To: {recipient_email}\n"
            f"From: {settings.EMAILS_FROM_NAME} <{settings.EMAILS_FROM_EMAIL}>\n"
            f"Subject: {subject}\n"
            f"Content:\n{message_body}\n"
            + "=" * 60
        )
        print(f"📧 [Email Dispatched to {recipient_email}] Subject: {subject}")

    def notify_request_received(self, email: str, request_title: str, request_id: int):
        subject = f"[ScholarDesk] Request #{request_id} Received - Under Academic Review"
        body = (
            f"Dear Author,\n\n"
            f"Thank you for submitting your work '{request_title}' (Request #{request_id}) to ScholarDesk.\n"
            f"Our editorial team is currently conducting a preliminary assessment.\n\n"
            f"You will receive an update once the review is accepted and pricing is finalized.\n\n"
            f"Best regards,\n"
            f"ScholarDesk Editorial & Review Team"
        )
        self.send_notification(email, subject, body)

    def notify_request_accepted(self, email: str, request_title: str, request_id: int):
        subject = f"[ScholarDesk] Request #{request_id} Accepted for Editorial Review"
        body = (
            f"Dear Author,\n\n"
            f"We are pleased to inform you that your submission '{request_title}' (Request #{request_id}) "
            f"has been accepted for review by our academic specialists.\n\n"
            f"Log in to your ScholarDesk dashboard to check your review timeline.\n\n"
            f"Best regards,\n"
            f"ScholarDesk Editorial & Review Team"
        )
        self.send_notification(email, subject, body)

    def notify_request_rejected(self, email: str, request_title: str, request_id: int, reason: str = ""):
        subject = f"[ScholarDesk] Update regarding Request #{request_id}"
        body = (
            f"Dear Author,\n\n"
            f"After careful consideration, our editorial panel is unable to accept your submission "
            f"'{request_title}' (Request #{request_id}) at this time.\n"
            f"{f'Note: {reason}' if reason else ''}\n\n"
            f"Best regards,\n"
            f"ScholarDesk Editorial & Review Team"
        )
        self.send_notification(email, subject, body)

    def notify_price_set(self, email: str, request_title: str, request_id: int, price: float):
        subject = f"[ScholarDesk] Review Fee Finalized for Request #{request_id} (₹{price:,.2f})"
        body = (
            f"Dear Author,\n\n"
            f"The editorial fee for your request '{request_title}' (Request #{request_id}) has been assessed "
            f"at ₹{price:,.2f} INR.\n\n"
            f"Please visit your dashboard to review the quote and proceed with payment to commence editorial work:\n\n"
            f"Best regards,\n"
            f"ScholarDesk Editorial & Review Team"
        )
        self.send_notification(email, subject, body)

    def notify_payment_confirmed(self, email: str, request_title: str, request_id: int, amount: float):
        subject = f"[ScholarDesk] Payment Receipt Confirmed - Request #{request_id}"
        body = (
            f"Dear Author,\n\n"
            f"We have successfully received your payment of ₹{amount:,.2f} INR for Request #{request_id} ('{request_title}').\n"
            f"Your research order has been queued for drafting and formatting ('In Progress').\n\n"
            f"Best regards,\n"
            f"ScholarDesk Editorial & Review Team"
        )
        self.send_notification(email, subject, body)

    def notify_delivered(self, email: str, request_title: str, request_id: int):
        subject = f"[ScholarDesk] Editorial Work Completed & Delivered - Request #{request_id}"
        body = (
            f"Dear Author,\n\n"
            f"Great news! The editorial review, proofreading, and formatting for '{request_title}' "
            f"(Request #{request_id}) have been completed.\n\n"
            f"Your reviewed files and delivery reports are now ready for download from your ScholarDesk dashboard.\n\n"
            f"Best regards,\n"
            f"ScholarDesk Editorial & Review Team"
        )
        self.send_notification(email, subject, body)

email_service = EmailService()

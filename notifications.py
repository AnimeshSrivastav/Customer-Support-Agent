import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import threading
import logging

# Configure logger for this module
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def _send_email_task(to_email: str, subject: str, body: str):
    """
    Synchronous worker function that actually performs the SMTP communication.
    If no SMTP configuration is found, it will fallback to logging the email
    to stdout. This is crucial for local development without SMTP overhead.
    """
    smtp_host = os.environ.get("SMTP_HOST", "")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_password = os.environ.get("SMTP_PASSWORD", "")
    
    if not smtp_host or not smtp_user or not smtp_password:
        logger.info("SMTP credentials not configured. Mocking email send.")
        logger.info("\n" + "="*40 + " MOCK EMAIL " + "="*40)
        logger.info(f"To: {to_email}")
        logger.info(f"Subject: {subject}")
        logger.info(f"Body:\n{body}")
        logger.info("="*92 + "\n")
        return

    try:
        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        # Secure connection using STARTTLS
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
            
        logger.info(f"Email successfully sent to {to_email}")
        
    except Exception as e:
        # We catch all exceptions so that the thread doesn't crash silently,
        # but also doesn't bubble up and break the main event loop
        logger.error(f"Failed to send email to {to_email}. Reason: {e}")

def send_escalation_email_async(to_email: str, ticket_id: str, history: str, sentiment: float):
    """
    Fire-and-forget wrapper for sending emails. 
    Using threading prevents the network call from blocking the main LangGraph execution.
    For a massive scale production system, this would be replaced with a proper message
    queue like Celery, SQS, or RabbitMQ.
    """
    subject = f"URGENT: Escalation Alert for Ticket {ticket_id}"
    
    body = f"""An issue has been escalated by the SupportAI agent.

Ticket ID: {ticket_id}
Sentiment Score: {sentiment:.2f}
Priority: HIGH

Recent Conversation History:
{history}

Please attend to this customer within the 2-hour SLA.
"""
    
    thread = threading.Thread(target=_send_email_task, args=(to_email, subject, body))
    thread.daemon = True
    thread.start()

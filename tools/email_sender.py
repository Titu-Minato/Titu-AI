"""
Email automation tool for Titu AI.
Sends emails using Gmail SMTP with App Password.
"""
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


def send_email(to_email: str, subject: str, body: str) -> str:
    """Send an email using the configured SMTP credentials.

    Returns a status message string.
    """
    sender_email = os.getenv("EMAIL_ADDRESS", "")
    sender_password = os.getenv("EMAIL_PASSWORD", "")

    if not sender_email or not sender_password:
        return (
            "Email isn't set up yet bro! Add your EMAIL_ADDRESS and "
            "EMAIL_PASSWORD (Gmail App Password) to the .env file."
        )

    if not to_email or "@" not in to_email:
        return "That doesn't look like a valid email address, buddy!"

    try:
        msg = MIMEMultipart()
        msg["From"] = sender_email
        msg["To"] = to_email
        msg["Subject"] = subject or "(No Subject)"

        msg.attach(MIMEText(body or "", "plain"))

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)

        return f"Email sent to {to_email} successfully! ✉️"

    except smtplib.SMTPAuthenticationError:
        return (
            "Authentication failed! Make sure you're using a Gmail App Password, "
            "not your regular password. Go to myaccount.google.com → Security → App Passwords."
        )
    except Exception as e:
        return f"Couldn't send the email yaar 😕 Error: {e}"


def parse_email_command(text: str) -> dict | None:
    """Try to extract email details from natural language.

    Supported formats:
        'send email to user@gmail.com subject Hello body Hey there'
        'email user@gmail.com subject Meeting body Let's meet at 5'
    """
    import re
    t = text.strip()

    # Pattern: send email to <addr> subject <subj> body <body>
    pattern = re.compile(
        r"(?:send\s+)?email\s+(?:to\s+)?(\S+@\S+)"
        r"(?:\s+subject\s+(.+?))??"
        r"(?:\s+body\s+(.+))?$",
        re.IGNORECASE | re.DOTALL,
    )

    m = pattern.match(t)
    if m:
        return {
            "to": m.group(1).strip(),
            "subject": (m.group(2) or "").strip() or "Message from Titu AI",
            "body": (m.group(3) or "").strip() or "Sent via Titu AI Assistant",
        }
    return None

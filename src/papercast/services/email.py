import smtplib
from email.message import EmailMessage

from papercast.config import Settings


def send_login_link(settings: Settings, recipient: str, link: str) -> None:
    if settings.email_provider == "console":
        print("Development mail delivery: login link generated for an invited user.")
        print(link)
        return
    message = EmailMessage()
    message["Subject"] = "Your Papercast sign-in link"
    message["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
    message["To"] = recipient
    message.set_content(f"Sign in to Papercast. This link expires in 15 minutes:\n\n{link}")
    with smtplib.SMTP(settings.smtp_host or "localhost", settings.smtp_port, timeout=10) as client:
        if settings.smtp_use_tls:
            client.starttls()
        if settings.smtp_username and settings.smtp_password:
            client.login(settings.smtp_username, settings.smtp_password)
        client.send_message(message)

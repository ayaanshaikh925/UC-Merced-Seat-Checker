#Send one email over SMTP
import smtplib
from email.message import EmailMessage


def send_email(smtp, to_address, subject, body):
    #smtp is an SmtpSettings object from config.py.
    message = EmailMessage()
    message["From"] = smtp.sender
    message["To"] = to_address
    message["Subject"] = subject
    message.set_content(body)

    # Port 465 is encrypted from the start; other ports upgrade with starttls().
    connect = smtplib.SMTP_SSL if smtp.port == 465 else smtplib.SMTP
    with connect(smtp.host, smtp.port, timeout=30) as server:
        if smtp.port != 465:
            server.starttls()
        server.login(smtp.user, smtp.password)
        server.send_message(message)

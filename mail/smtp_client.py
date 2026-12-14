import mimetypes
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path


def send_email(
    config: dict,
    recipients: list[str],
    subject: str,
    body: str,
    attachment_paths: list[str] | None = None,
) -> None:
    if not recipients:
        raise ValueError("En az bir alici adresi belirtilmelidir.")

    msg = EmailMessage()
    msg["From"] = config["email_address"]
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.set_content(body, charset="utf-8")

    for raw_path in attachment_paths or []:
        file_path = Path(raw_path.strip())
        if not file_path.is_file():
            raise FileNotFoundError(f"Ek dosya bulunamadi: {file_path}")

        mime_type, _ = mimetypes.guess_type(file_path)
        if mime_type:
            maintype, subtype = mime_type.split("/", 1)
        else:
            maintype, subtype = "application", "octet-stream"

        msg.add_attachment(
            file_path.read_bytes(),
            maintype=maintype,
            subtype=subtype,
            filename=file_path.name,
        )

    context = ssl.create_default_context()
    host = config["smtp_host"]
    port = config["smtp_port"]

    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=context, timeout=30) as server:
            server.login(config["email_address"], config["app_password"])
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=30) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(config["email_address"], config["app_password"])
            server.send_message(msg)
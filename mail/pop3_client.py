import hashlib
import os
import poplib
from email import policy
from email.parser import BytesParser
from pathlib import Path

from database import email_exists, save_email


def extract_body(msg) -> str:
    body_part = msg.get_body(preferencelist=("plain", "html"))
    if body_part is not None:
        try:
            return body_part.get_content()
        except Exception:
            payload = body_part.get_payload(decode=True)
            if payload:
                return payload.decode("utf-8", errors="replace")
    return ""


def extract_attachments(msg, uidl: str, attachments_dir: str) -> list[dict]:
    saved = []
    base_dir = Path(attachments_dir)
    base_dir.mkdir(parents=True, exist_ok=True)
    uidl_prefix = hashlib.sha1(uidl.encode("utf-8")).hexdigest()[:8]

    for index, part in enumerate(msg.iter_attachments(), start=1):
        raw_name = part.get_filename() or f"ek_{index}.bin"
        safe_name = os.path.basename(raw_name).replace(" ", "_")
        payload = part.get_payload(decode=True)
        if payload is None:
            continue

        target_path = base_dir / f"{uidl_prefix}_{safe_name}"
        target_path.write_bytes(payload)

        saved.append(
            {
                "filename": safe_name,
                "content_type": part.get_content_type(),
                "file_path": str(target_path),
                "size_bytes": len(payload),
            }
        )
    return saved


def fetch_pop3_emails(config: dict, limit: int = 10) -> dict:
    stats = {"total_on_server": 0, "downloaded": 0, "skipped": 0}
    server = poplib.POP3_SSL(config["pop3_host"], config["pop3_port"], timeout=30)

    try:
        server.user(config["email_address"])
        server.pass_(config["app_password"])

        _, uidl_lines, _ = server.uidl()
        stats["total_on_server"] = len(uidl_lines)

        # Son 'limit' e-postayi al (demo sirasinda yuzlerce mail beklememek icin)
        target_lines = uidl_lines[-limit:] if limit > 0 else uidl_lines
        parser = BytesParser(policy=policy.default)

        for raw_line in target_lines:
            decoded = raw_line.decode("utf-8", errors="replace").split()
            if len(decoded) < 2:
                continue
            msg_num = int(decoded[0])
            uidl = decoded[1]

            if email_exists(config["db_path"], uidl):
                stats["skipped"] += 1
                continue

            _, lines, _ = server.retr(msg_num)
            raw_email = b"\r\n".join(lines)
            msg = parser.parsebytes(raw_email)

            sender = str(msg.get("From", ""))
            recipient = str(msg.get("To", ""))
            subject = str(msg.get("Subject", "(Konu Yok)"))
            date = str(msg.get("Date", ""))
            body = extract_body(msg)
            attachments = extract_attachments(msg, uidl, config["attachments_dir"])

            inserted_id = save_email(
                db_path=config["db_path"],
                uidl=uidl,
                sender=sender,
                recipient=recipient,
                subject=subject,
                date=date,
                body=body,
                attachments=attachments,
            )
            if inserted_id is not None:
                stats["downloaded"] += 1
            else:
                stats["skipped"] += 1
    finally:
        try:
            server.quit()
        except Exception:
            pass

    return stats
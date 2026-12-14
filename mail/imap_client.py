import imaplib
from email import policy
from email.parser import BytesParser


def fetch_imap_metadata(config: dict, limit: int = 10) -> dict:
    result = {"total_count": 0, "messages": []}

    with imaplib.IMAP4_SSL(config["imap_host"], config["imap_port"]) as mail:
        mail.login(config["email_address"], config["app_password"])
        status, data = mail.select("INBOX", readonly=True)
        if status != "OK":
            raise RuntimeError("INBOX secilemedi.")

        total = int(data[0].decode("utf-8"))
        result["total_count"] = total
        if total == 0:
            return result

        start = max(1, total - limit + 1)
        seq_range = f"{start}:{total}"

        status, fetch_data = mail.fetch(
            seq_range, "(BODY.PEEK[HEADER.FIELDS (SUBJECT FROM DATE)])"
        )
        if status != "OK":
            raise RuntimeError("IMAP metadata sorgusu basarisiz.")

        parser = BytesParser(policy=policy.default)
        messages = []
        for item in fetch_data:
            if not isinstance(item, tuple):
                continue
            header_bytes = item[1]
            msg = parser.parsebytes(header_bytes)
            messages.append(
                {
                    "from": str(msg.get("From", "(Bilinmiyor)")),
                    "subject": str(msg.get("Subject", "(Konu Yok)")),
                    "date": str(msg.get("Date", "")),
                }
            )

        messages.reverse()
        result["messages"] = messages

    return result
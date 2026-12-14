import os
from pathlib import Path


def load_env(env_path: str = ".env") -> dict:
    config = {}
    path = Path(env_path)
    if not path.exists():
        raise FileNotFoundError(
            f"'{env_path}' dosyasi bulunamadi. '.env.example' dosyasini kopyalayip duzenleyin."
        )

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        config[key] = value
        os.environ.setdefault(key, value)

    required_keys = [
        "email_address", "app_password",
        "smtp_host", "smtp_port",
        "pop3_host", "pop3_port",
        "imap_host", "imap_port",
    ]
    missing = [k for k in required_keys if not config.get(k)]
    if missing:
        raise ValueError(f"Eksik .env degiskenleri: {', '.join(missing)}")

    config["smtp_port"] = int(config["smtp_port"])
    config["pop3_port"] = int(config["pop3_port"])
    config["imap_port"] = int(config["imap_port"])
    config.setdefault("db_path", "inbox.db")
    config.setdefault("attachments_dir", "attachments")
    return config
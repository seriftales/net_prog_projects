import sqlite3
from typing import Optional


def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS emails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uidl TEXT UNIQUE NOT NULL,
                sender TEXT,
                recipient TEXT,
                subject TEXT,
                date TEXT,
                body TEXT,
                fetched_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                content_type TEXT,
                file_path TEXT NOT NULL,
                size_bytes INTEGER,
                FOREIGN KEY (email_id) REFERENCES emails(id) ON DELETE CASCADE
            );
            """
        )


def email_exists(db_path: str, uidl: str) -> bool:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT 1 FROM emails WHERE uidl = ?", (uidl,)
        ).fetchone()
        return row is not None


def save_email(
    db_path: str,
    uidl: str,
    sender: str,
    recipient: str,
    subject: str,
    date: str,
    body: str,
    attachments: list[dict],
) -> Optional[int]:
    with get_connection(db_path) as conn:
        try:
            cursor = conn.execute(
                """
                INSERT INTO emails (uidl, sender, recipient, subject, date, body)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (uidl, sender, recipient, subject, date, body),
            )
            email_id = cursor.lastrowid

            for att in attachments:
                conn.execute(
                    """
                    INSERT INTO attachments (email_id, filename, content_type, file_path, size_bytes)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        email_id,
                        att["filename"],
                        att["content_type"],
                        att["file_path"],
                        att["size_bytes"],
                    ),
                )
            return email_id
        except sqlite3.IntegrityError:
            return None


def list_local_emails(db_path: str, limit: int = 20) -> list[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT e.id, e.sender, e.subject, e.date,
                   COUNT(a.id) AS attachment_count
            FROM emails e
            LEFT JOIN attachments a ON a.email_id = e.id
            GROUP BY e.id
            ORDER BY e.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_email_detail(db_path: str, email_id: int) -> Optional[dict]:
    with get_connection(db_path) as conn:
        email_row = conn.execute(
            "SELECT * FROM emails WHERE id = ?", (email_id,)
        ).fetchone()
        if not email_row:
            return None

        att_rows = conn.execute(
            "SELECT filename, content_type, file_path, size_bytes FROM attachments WHERE email_id = ?",
            (email_id,),
        ).fetchall()

        result = dict(email_row)
        result["attachments"] = [dict(a) for a in att_rows]
        return result
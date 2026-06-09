from __future__ import annotations
import json
import imaplib
import email as stdlib_email
from pathlib import Path
from typing import List
from email_processor.models import Email
from email_processor.parser import EmailParser
from config.settings import settings


SAMPLE_PATH = Path(__file__).parent.parent / "data" / "sample_emails.json"


class MockEmailFetcher:
    """Loads emails from the local sample JSON file."""

    def fetch(self) -> List[Email]:
        if not SAMPLE_PATH.exists():
            return []
        with open(SAMPLE_PATH, "r") as f:
            raw_list = json.load(f)
        return [EmailParser.from_dict(r) for r in raw_list]


class IMAPEmailFetcher:
    """Connects to an IMAP server and fetches unread emails."""

    def __init__(self):
        self.host = settings.imap_host
        self.port = settings.imap_port
        self.user = settings.imap_user
        self.password = settings.imap_password

    def fetch(self, max_count: int = 20) -> List[Email]:
        emails: List[Email] = []
        try:
            mail = imaplib.IMAP4_SSL(self.host, self.port)
            mail.login(self.user, self.password)
            mail.select("inbox")
            _, data = mail.search(None, "UNSEEN")
            ids = data[0].split()[-max_count:]
            for eid in ids:
                _, msg_data = mail.fetch(eid, "(RFC822)")
                raw = msg_data[0][1]
                msg = stdlib_email.message_from_bytes(raw)
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            body = part.get_payload(decode=True).decode(errors="replace")
                            break
                else:
                    body = msg.get_payload(decode=True).decode(errors="replace")
                emails.append(EmailParser.from_dict({
                    "subject": msg.get("Subject", ""),
                    "sender": msg.get("From", ""),
                    "body": body,
                    "received_at": msg.get("Date", ""),
                }))
            mail.logout()
        except Exception as e:
            print(f"[IMAP Error] {e}")
        return emails


def get_fetcher():
    if settings.use_mock_emails:
        return MockEmailFetcher()
    return IMAPEmailFetcher()

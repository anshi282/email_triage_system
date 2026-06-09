from __future__ import annotations
from datetime import datetime
from typing import Optional
from email_processor.models import Email


class EmailParser:
    """Converts raw email dicts or MIME objects into typed Email models."""

    @staticmethod
    def from_dict(raw: dict) -> Email:
        received_raw = raw.get("received_at")
        if isinstance(received_raw, str):
            received_at = datetime.fromisoformat(received_raw)
        elif isinstance(received_raw, datetime):
            received_at = received_raw
        else:
            received_at = datetime.utcnow()

        return Email(
            id=str(raw.get("id", "")),
            subject=raw.get("subject", "(no subject)"),
            sender=raw.get("sender", "unknown@unknown.com"),
            body=raw.get("body", ""),
            thread_id=raw.get("thread_id"),
            received_at=received_at,
            attachments=raw.get("attachments", []),
            cc=raw.get("cc", []),
            reply_to=raw.get("reply_to"),
        )

    @staticmethod
    def truncate_body(email: Email, max_chars: int = 1500) -> str:
        """Returns a truncated body for LLM context windows."""
        body = email.body
        if len(body) > max_chars:
            return body[:max_chars] + "\n...[truncated]"
        return body

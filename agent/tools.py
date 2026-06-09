from __future__ import annotations
from typing import Any
from email_processor.models import Email, TriageResult


class AgentTools:
    """
    Callable tools exposed to the triage agent.
    In LLM-agent mode these would be registered as LangChain tools.
    In mock mode they are called directly by the orchestrator.
    """

    @staticmethod
    def label_email(email: Email, label: str) -> dict[str, Any]:
        """Apply a label to an email (simulated)."""
        return {"action": "label", "email_id": email.id, "label": label}

    @staticmethod
    def escalate(email: Email, assignee: str) -> dict[str, Any]:
        """Escalate an email to a specific person/team."""
        return {"action": "escalate", "email_id": email.id, "assignee": assignee}

    @staticmethod
    def archive(email: Email) -> dict[str, Any]:
        """Archive an email."""
        return {"action": "archive", "email_id": email.id}

    @staticmethod
    def mark_spam(email: Email) -> dict[str, Any]:
        """Mark email as spam."""
        return {"action": "mark_spam", "email_id": email.id}

    @staticmethod
    def draft_reply(email: Email, hint: str) -> dict[str, Any]:
        """Create a reply draft with a guidance hint."""
        return {
            "action": "draft_reply",
            "email_id": email.id,
            "draft": f"[DRAFT] Re: {email.subject}\n\nHint: {hint}",
        }

    @staticmethod
    def flag_for_review(email: Email, reason: str = "") -> dict[str, Any]:
        """Flag an email for human review."""
        return {
            "action": "flag_review",
            "email_id": email.id,
            "reason": reason or "Needs human review",
        }

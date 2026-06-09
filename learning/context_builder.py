from __future__ import annotations
from typing import List
from email_processor.models import TriageResult, FeedbackRecord
from learning.feedback_store import FeedbackStore


class ContextBuilder:
    """
    Converts feedback records into LLM-friendly few-shot examples.
    Used to improve classifier prompts with user-corrected data.
    """

    def __init__(self):
        self.store = FeedbackStore()

    def get_corrections_context(self, limit: int = 5) -> str:
        """Returns the most recent corrections as a formatted string."""
        records = self.store.get_all()[-limit:]
        if not records:
            return ""
        lines = ["Recent user corrections (higher-priority than model defaults):"]
        for r in records:
            orig = r.get("original_result", {})
            orig_cls = orig.get("classification", {})
            lines.append(
                f"- Email '{orig.get('email', {}).get('subject', '?')}': "
                f"priority {orig_cls.get('priority','?')} → {r.get('corrected_priority') or orig_cls.get('priority','?')}, "
                f"category {orig_cls.get('category','?')} → {r.get('corrected_category') or orig_cls.get('category','?')}"
            )
        return "\n".join(lines)

    def summary_stats(self) -> dict:
        return self.store.stats()

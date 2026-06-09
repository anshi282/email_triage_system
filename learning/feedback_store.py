from __future__ import annotations
import json
from pathlib import Path
from typing import List, Optional
from datetime import datetime
from email_processor.models import FeedbackRecord, Priority, Category, RoutingAction


FEEDBACK_PATH = Path("./data/feedback_store.json")


class FeedbackStore:
    """Persists user corrections and returns aggregated stats."""

    def __init__(self, path: Path = FEEDBACK_PATH):
        self.path = path
        self._records: List[dict] = self._load()

    def _load(self) -> List[dict]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            try:
                return json.loads(self.path.read_text())
            except Exception:
                return []
        return []

    def _save(self) -> None:
        self.path.write_text(json.dumps(self._records, indent=2, default=str))

    def save_feedback(self, feedback: FeedbackRecord) -> None:
        self._records.append(feedback.model_dump())
        self._save()

    def get_all(self) -> List[dict]:
        return list(self._records)

    def count(self) -> int:
        return len(self._records)

    def stats(self) -> dict:
        total = len(self._records)
        priority_corrections: dict[str, int] = {}
        category_corrections: dict[str, int] = {}
        for r in self._records:
            if r.get("corrected_priority"):
                p = r["corrected_priority"]
                priority_corrections[p] = priority_corrections.get(p, 0) + 1
            if r.get("corrected_category"):
                c = r["corrected_category"]
                category_corrections[c] = category_corrections.get(c, 0) + 1
        return {
            "total_feedback": total,
            "priority_corrections": priority_corrections,
            "category_corrections": category_corrections,
        }

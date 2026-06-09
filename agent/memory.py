from __future__ import annotations
import json
import hashlib
from pathlib import Path
from typing import List, Optional, Tuple
from email_processor.models import Email, TriageResult


MEMORY_PATH = Path("./data/memory_store.json")


class ContextualMemory:
    """
    JSON-backed contextual memory store.

    Stores past triage decisions and user feedback so the agent can
    retrieve similar cases and use them as few-shot examples.
    """

    def __init__(self, path: Path = MEMORY_PATH):
        self.path = path
        self._store: List[dict] = self._load()

    # ── Persistence ────────────────────────────────────────────────────────

    def _load(self) -> List[dict]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            try:
                return json.loads(self.path.read_text())
            except Exception:
                return []
        return []

    def _save(self) -> None:
        self.path.write_text(json.dumps(self._store, indent=2, default=str))

    # ── Fingerprinting ─────────────────────────────────────────────────────

    @staticmethod
    def _fingerprint(email: Email) -> str:
        text = f"{email.sender}|{email.subject}|{email.body[:200]}"
        return hashlib.md5(text.encode()).hexdigest()

    # ── Public API ─────────────────────────────────────────────────────────

    def store_result(self, result: TriageResult) -> None:
        """Persist a triage result to memory."""
        record = {
            "email_id": result.email_id,
            "fingerprint": self._fingerprint(result.email),
            "subject": result.email.subject,
            "sender": result.email.sender,
            "body_snippet": result.email.body[:300],
            "priority": result.classification.priority.value,
            "category": result.classification.category.value,
            "intent": result.classification.intent.value,
            "routing_action": result.routing_action.value,
            "keywords": result.classification.keywords,
            "from_feedback": result.from_feedback,
        }
        # deduplicate by email_id
        existing_ids = {r["email_id"] for r in self._store}
        if result.email_id not in existing_ids:
            self._store.append(record)
            self._save()

    def retrieve_similar(self, email: Email, top_k: int = 3) -> List[dict]:
        """
        Simple keyword-overlap similarity retrieval.
        Returns top_k most similar past decisions for few-shot context.
        """
        query_tokens = set(
            f"{email.subject} {email.body[:300]}".lower().split()
        )

        scored: List[Tuple[float, dict]] = []
        for record in self._store:
            record_tokens = set(
                f"{record['subject']} {record['body_snippet']}".lower().split()
            )
            overlap = len(query_tokens & record_tokens)
            if overlap > 0:
                scored.append((overlap, record))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [r for _, r in scored[:top_k]]

    def get_few_shot_prompt(self, email: Email) -> str:
        """Builds a few-shot context string from similar past cases."""
        similar = self.retrieve_similar(email)
        if not similar:
            return ""
        lines = ["Similar past cases (use as reference):"]
        for i, r in enumerate(similar, 1):
            lines.append(
                f"{i}. Subject: \"{r['subject']}\" → "
                f"priority={r['priority']}, category={r['category']}, "
                f"intent={r['intent']}, action={r['routing_action']}"
            )
        return "\n".join(lines)

    def total_records(self) -> int:
        return len(self._store)

    def all_records(self) -> List[dict]:
        return list(self._store)

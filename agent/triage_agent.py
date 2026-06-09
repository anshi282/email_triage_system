from __future__ import annotations
from typing import Optional
from email_processor.models import (
    Email, TriageResult, RoutingAction
)
from agent.classifier import get_classifier
from agent.router import EmailRouter
from agent.memory import ContextualMemory
from agent.tools import AgentTools


class TriageAgent:
    """
    Central orchestrator for the email triage pipeline.

    Flow:
        Email → Classifier → Router → Tools → TriageResult
                       ↕
                 ContextualMemory (reads similar past cases, writes new result)
    """

    def __init__(self):
        self.classifier = get_classifier()
        self.router = EmailRouter()
        self.memory = ContextualMemory()
        self.tools = AgentTools()

    def triage(self, email: Email, from_feedback: bool = False) -> TriageResult:
        """Run the full triage pipeline for a single email."""

        # 1. Classify
        classification = self.classifier.classify(email)

        # 2. Route
        routing_action, assignee = self.router.route(classification)

        # 3. Choose tool action + build notes
        notes = self._execute_tool(email, routing_action, classification)

        # 4. Draft reply hint if needed
        draft_reply: Optional[str] = None
        if routing_action == RoutingAction.DRAFT_REPLY:
            hint = self.router.generate_reply_hint(classification)
            tool_result = self.tools.draft_reply(email, hint)
            draft_reply = tool_result["draft"]

        # 5. Build result
        result = TriageResult(
            email_id=email.id,
            email=email,
            classification=classification,
            routing_action=routing_action,
            assigned_to=assignee,
            draft_reply=draft_reply,
            notes=notes,
            from_feedback=from_feedback,
        )

        # 6. Store in memory for future few-shot retrieval
        self.memory.store_result(result)

        return result

    def _execute_tool(
        self,
        email: Email,
        action: RoutingAction,
        classification,
    ) -> str:
        if action == RoutingAction.ESCALATE:
            return f"Escalated to on-call team due to {classification.priority.value} priority."
        elif action in (
            RoutingAction.ASSIGN_SUPPORT,
            RoutingAction.ASSIGN_SALES,
            RoutingAction.ASSIGN_FINANCE,
            RoutingAction.ASSIGN_HR,
        ):
            return f"Assigned to {action.value.replace('assign_', '')} queue."
        elif action == RoutingAction.ARCHIVE:
            self.tools.archive(email)
            return "Automatically archived."
        elif action == RoutingAction.MARK_SPAM:
            self.tools.mark_spam(email)
            return "Marked as spam and moved to junk folder."
        elif action == RoutingAction.FLAG_REVIEW:
            self.tools.flag_for_review(email)
            return "Flagged for human review."
        elif action == RoutingAction.DRAFT_REPLY:
            return "Reply draft prepared for review."
        return ""

    def get_memory_stats(self) -> dict:
        return {
            "total_processed": self.memory.total_records(),
        }

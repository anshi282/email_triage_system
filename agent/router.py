from __future__ import annotations
from email_processor.models import (
    ClassificationResult, RoutingAction, Category, Priority, Intent
)


# ── Routing table ─────────────────────────────────────────────────────────────
# Maps (category, priority) → (action, assignee)

ROUTING_TABLE: dict[tuple, tuple[RoutingAction, str | None]] = {
    # Support
    (Category.SUPPORT, Priority.URGENT): (RoutingAction.ESCALATE, "support-lead"),
    (Category.SUPPORT, Priority.HIGH):   (RoutingAction.ASSIGN_SUPPORT, "support-tier2"),
    (Category.SUPPORT, Priority.NORMAL): (RoutingAction.ASSIGN_SUPPORT, "support-tier1"),
    (Category.SUPPORT, Priority.LOW):    (RoutingAction.DRAFT_REPLY, "support-tier1"),

    # Sales
    (Category.SALES, Priority.URGENT): (RoutingAction.ESCALATE, "sales-lead"),
    (Category.SALES, Priority.HIGH):   (RoutingAction.ASSIGN_SALES, "sales-senior"),
    (Category.SALES, Priority.NORMAL): (RoutingAction.ASSIGN_SALES, "sales-team"),
    (Category.SALES, Priority.LOW):    (RoutingAction.DRAFT_REPLY, "sales-team"),

    # Finance
    (Category.FINANCE, Priority.URGENT): (RoutingAction.ESCALATE, "cfo"),
    (Category.FINANCE, Priority.HIGH):   (RoutingAction.ASSIGN_FINANCE, "finance-manager"),
    (Category.FINANCE, Priority.NORMAL): (RoutingAction.ASSIGN_FINANCE, "finance-team"),
    (Category.FINANCE, Priority.LOW):    (RoutingAction.ASSIGN_FINANCE, "finance-team"),

    # HR
    (Category.HR, Priority.URGENT): (RoutingAction.ESCALATE, "hr-lead"),
    (Category.HR, Priority.HIGH):   (RoutingAction.ASSIGN_HR, "hr-manager"),
    (Category.HR, Priority.NORMAL): (RoutingAction.ASSIGN_HR, "hr-team"),
    (Category.HR, Priority.LOW):    (RoutingAction.ASSIGN_HR, "hr-team"),

    # Spam
    (Category.SPAM, Priority.URGENT): (RoutingAction.MARK_SPAM, None),
    (Category.SPAM, Priority.HIGH):   (RoutingAction.MARK_SPAM, None),
    (Category.SPAM, Priority.NORMAL): (RoutingAction.MARK_SPAM, None),
    (Category.SPAM, Priority.LOW):    (RoutingAction.MARK_SPAM, None),

    # Newsletter
    (Category.NEWSLETTER, Priority.URGENT): (RoutingAction.ARCHIVE, None),
    (Category.NEWSLETTER, Priority.HIGH):   (RoutingAction.ARCHIVE, None),
    (Category.NEWSLETTER, Priority.NORMAL): (RoutingAction.ARCHIVE, None),
    (Category.NEWSLETTER, Priority.LOW):    (RoutingAction.ARCHIVE, None),

    # Personal
    (Category.PERSONAL, Priority.URGENT): (RoutingAction.FLAG_REVIEW, None),
    (Category.PERSONAL, Priority.HIGH):   (RoutingAction.FLAG_REVIEW, None),
    (Category.PERSONAL, Priority.NORMAL): (RoutingAction.ARCHIVE, None),
    (Category.PERSONAL, Priority.LOW):    (RoutingAction.ARCHIVE, None),

    # Other
    (Category.OTHER, Priority.URGENT): (RoutingAction.ESCALATE, "ops-team"),
    (Category.OTHER, Priority.HIGH):   (RoutingAction.FLAG_REVIEW, None),
    (Category.OTHER, Priority.NORMAL): (RoutingAction.FLAG_REVIEW, None),
    (Category.OTHER, Priority.LOW):    (RoutingAction.ARCHIVE, None),
}


class EmailRouter:
    """Maps classification results to routing actions and assignees."""

    def route(self, classification: ClassificationResult) -> tuple[RoutingAction, str | None]:
        # Complaint override — always escalate regardless of priority/category
        if classification.intent == Intent.COMPLAINT:
            return RoutingAction.ESCALATE, "customer-success"

        key = (classification.category, classification.priority)
        if key in ROUTING_TABLE:
            return ROUTING_TABLE[key]

        # Default fallback
        return RoutingAction.FLAG_REVIEW, None

    def generate_reply_hint(self, classification: ClassificationResult) -> str:
        """Returns a brief reply hint for DRAFT_REPLY actions."""
        hints = {
            Intent.QUESTION: "Thank the sender and provide a direct answer or escalate to the right expert.",
            Intent.COMPLAINT: "Acknowledge the issue, apologise sincerely, and outline concrete next steps.",
            Intent.REQUEST: "Confirm receipt of the request and provide an estimated timeline.",
            Intent.FOLLOW_UP: "Apologise for the delay, provide an update, and set a firm next-contact date.",
            Intent.INFO: "Acknowledge receipt and file for reference.",
        }
        return hints.get(classification.intent, "Review and respond appropriately.")

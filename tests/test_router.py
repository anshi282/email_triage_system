import pytest
from email_processor.models import (
    Email, ClassificationResult,
    Priority, Category, Intent, RoutingAction
)
from agent.router import EmailRouter


@pytest.fixture
def router():
    return EmailRouter()


def make_classification(
    priority=Priority.NORMAL,
    category=Category.SUPPORT,
    intent=Intent.REQUEST
) -> ClassificationResult:
    return ClassificationResult(
        priority=priority,
        category=category,
        intent=intent,
        confidence=0.9,
        reasoning="test",
        keywords=[],
    )


class TestEmailRouter:

    def test_urgent_support_escalates(self, router):
        cls = make_classification(priority=Priority.URGENT, category=Category.SUPPORT)
        action, assignee = router.route(cls)
        assert action == RoutingAction.ESCALATE
        assert assignee == "support-lead"

    def test_spam_marks_spam(self, router):
        cls = make_classification(priority=Priority.LOW, category=Category.SPAM)
        action, _ = router.route(cls)
        assert action == RoutingAction.MARK_SPAM

    def test_newsletter_archives(self, router):
        cls = make_classification(priority=Priority.NORMAL, category=Category.NEWSLETTER)
        action, _ = router.route(cls)
        assert action == RoutingAction.ARCHIVE

    def test_complaint_intent_override(self, router):
        cls = make_classification(
            priority=Priority.LOW,
            category=Category.OTHER,
            intent=Intent.COMPLAINT
        )
        action, assignee = router.route(cls)
        assert action == RoutingAction.ESCALATE
        assert assignee == "customer-success"

    def test_sales_high_assigns_sales(self, router):
        cls = make_classification(priority=Priority.HIGH, category=Category.SALES)
        action, assignee = router.route(cls)
        assert action == RoutingAction.ASSIGN_SALES

    def test_reply_hint_not_empty(self, router):
        cls = make_classification(intent=Intent.QUESTION)
        hint = router.generate_reply_hint(cls)
        assert len(hint) > 0

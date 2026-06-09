import pytest
from email_processor.models import Email, Priority, Category, Intent
from agent.classifier import MockClassifier


@pytest.fixture
def classifier():
    return MockClassifier()


def make_email(subject: str, body: str, sender: str = "test@example.com") -> Email:
    return Email(subject=subject, sender=sender, body=body)


class TestMockClassifier:

    def test_urgent_priority(self, classifier):
        email = make_email(
            "URGENT: Production server is down!",
            "Production is completely down. All endpoints returning 503. Customers affected."
        )
        result = classifier.classify(email)
        assert result.priority == Priority.URGENT

    def test_spam_category(self, classifier):
        email = make_email(
            "You won a prize! Click here",
            "Congratulations you won a $500 gift card. Click here to claim now."
        )
        result = classifier.classify(email)
        assert result.category == Category.SPAM

    def test_finance_category(self, classifier):
        email = make_email(
            "Invoice #441 overdue",
            "Your invoice for $4,850 is now 30 days overdue. Please process payment."
        )
        result = classifier.classify(email)
        assert result.category == Category.FINANCE

    def test_complaint_intent(self, classifier):
        email = make_email(
            "Terrible service",
            "I am extremely disappointed and angry. I am going to cancel my subscription."
        )
        result = classifier.classify(email)
        assert result.intent == Intent.COMPLAINT

    def test_classification_result_fields(self, classifier):
        email = make_email("General inquiry", "Can you help me understand your pricing?")
        result = classifier.classify(email)
        assert result.priority is not None
        assert result.category is not None
        assert result.intent is not None
        assert 0.0 <= result.confidence <= 1.0
        assert isinstance(result.reasoning, str)
        assert isinstance(result.keywords, list)

    def test_newsletter_category(self, classifier):
        email = make_email(
            "Weekly Newsletter",
            "Top 10 tips this week. Unsubscribe | View in browser."
        )
        result = classifier.classify(email)
        assert result.category == Category.NEWSLETTER

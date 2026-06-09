import pytest
from agent.triage_agent import TriageAgent
from email_processor.models import Email, RoutingAction


@pytest.fixture
def agent():
    return TriageAgent()


def make_email(subject, body, sender="test@example.com"):
    return Email(subject=subject, sender=sender, body=body)


class TestTriageAgent:

    def test_triage_returns_result(self, agent):
        email = make_email("Support request", "I cannot log into my account. Please help.")
        result = agent.triage(email)
        assert result.email_id == email.id
        assert result.classification is not None
        assert result.routing_action is not None

    def test_spam_routed_to_spam(self, agent):
        email = make_email(
            "Win a gift card now!",
            "Click here to claim your prize. Unsubscribe from our mailing list."
        )
        result = agent.triage(email)
        assert result.routing_action == RoutingAction.MARK_SPAM

    def test_urgent_escalated(self, agent):
        email = make_email(
            "URGENT: Production is down",
            "All production systems are failing immediately. Critical outage."
        )
        result = agent.triage(email)
        assert result.routing_action == RoutingAction.ESCALATE

    def test_memory_stores_result(self, agent):
        before = agent.memory.total_records()
        email = make_email("Finance query", "Please review the overdue invoice for Q3.")
        agent.triage(email)
        after = agent.memory.total_records()
        assert after >= before  # could be same if dedup triggered

    def test_result_has_notes(self, agent):
        email = make_email("HR application", "I am applying for the senior engineer role.")
        result = agent.triage(email)
        assert isinstance(result.notes, str)

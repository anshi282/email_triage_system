from __future__ import annotations
import json
import re
from typing import List
from email_processor.models import (
    Email, ClassificationResult, Priority, Category, Intent
)
from config.settings import settings


# ── Mock LLM responses for demo mode ─────────────────────────────────────────

PRIORITY_KEYWORDS = {
    Priority.URGENT: [
        "urgent", "down", "breach", "critical", "immediately", "asap",
        "outage", "failure", "emergency", "data breach", "production"
    ],
    Priority.HIGH: [
        "overdue", "deadline", "required", "invoice", "complaint",
        "cancel", "angry", "locked", "security", "alert"
    ],
    Priority.LOW: [
        "newsletter", "unsubscribe", "fyi", "lunch", "prize",
        "congratulations", "click here", "gift card", "won"
    ],
}

CATEGORY_KEYWORDS = {
    Category.SUPPORT: ["locked", "login", "can't access", "not working", "broken", "help", "feature request"],
    Category.SALES: ["pricing", "demo", "enterprise", "purchase", "adoption", "partnership"],
    Category.FINANCE: ["invoice", "payment", "overdue", "budget", "billing", "q3"],
    Category.HR: ["application", "resume", "interview", "hiring", "survey", "employee"],
    Category.SPAM: ["prize", "winner", "gift card", "click here", "claim now", "xyz"],
    Category.PERSONAL: ["lunch", "dinner", "meet", "hey", "hi there"],
    Category.NEWSLETTER: ["unsubscribe", "newsletter", "view in browser", "tips", "weekly"],
}

INTENT_KEYWORDS = {
    Intent.COMPLAINT: ["complaint", "terrible", "disappointed", "angry", "horrible", "unacceptable", "cancel"],
    Intent.QUESTION: ["question", "how", "what", "can you", "could you", "?", "pricing", "schedule"],
    Intent.REQUEST: ["please", "request", "need", "required", "action required", "submit", "apply"],
    Intent.FOLLOW_UP: ["follow up", "re:", "following up", "haven't heard", "reminder"],
    Intent.INFO: ["fyi", "results", "notification", "newsletter", "alert", "detected"],
}


def _score_text(text: str, keyword_map: dict) -> tuple:
    text_lower = text.lower()
    scores = {}
    matches = {}
    for label, keywords in keyword_map.items():
        found = [kw for kw in keywords if kw in text_lower]
        scores[label] = len(found)
        matches[label] = found
    best = max(scores, key=scores.get)
    return best, scores[best], matches.get(best, [])


class MockClassifier:
    """Rule-based classifier used when LLM_PROVIDER=mock."""

    def classify(self, email: Email) -> ClassificationResult:
        combined = f"{email.subject} {email.body}"

        priority_label, p_score, p_kw = _score_text(combined, PRIORITY_KEYWORDS)
        category_label, c_score, c_kw = _score_text(combined, CATEGORY_KEYWORDS)
        intent_label, i_score, i_kw = _score_text(combined, INTENT_KEYWORDS)

        # Default fallbacks
        if p_score == 0:
            priority_label = Priority.NORMAL
        if c_score == 0:
            category_label = Category.OTHER
        if i_score == 0:
            intent_label = Intent.INFO

        confidence = min(0.95, 0.5 + (p_score + c_score + i_score) * 0.05)
        all_kw = list(set(p_kw + c_kw + i_kw))[:6]

        reasoning = (
            f"Priority '{priority_label.value}' detected from keywords: {p_kw or ['none']}. "
            f"Category '{category_label.value}' based on: {c_kw or ['none']}. "
            f"Intent '{intent_label.value}' from: {i_kw or ['none']}."
        )

        return ClassificationResult(
            priority=priority_label,
            category=category_label,
            intent=intent_label,
            confidence=round(confidence, 2),
            reasoning=reasoning,
            keywords=all_kw,
        )


class LLMClassifier:
    """Uses OpenAI/Gemini to classify emails with structured output."""

    def __init__(self):
        self._llm = self._build_llm()

    def _build_llm(self):
        provider = settings.llm_provider.lower()
        if provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model="gpt-4o-mini",
                api_key=settings.openai_api_key,
                temperature=0,
            )
        elif provider == "gemini":
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(
                model="gemini-1.5-flash",
                google_api_key=settings.gemini_api_key,
                temperature=0,
            )
        raise ValueError(f"Unsupported LLM provider: {provider}")

    def classify(self, email: Email) -> ClassificationResult:
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_core.output_parsers import JsonOutputParser

        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert email triage agent. Analyze the given email and return a JSON object with:
- priority: "urgent" | "high" | "normal" | "low"
- category: "support" | "sales" | "finance" | "hr" | "spam" | "personal" | "newsletter" | "other"
- intent: "question" | "complaint" | "request" | "info" | "follow_up"
- confidence: float 0.0-1.0
- reasoning: brief explanation (1-2 sentences)
- keywords: list of up to 5 key terms that influenced your decision

Return ONLY valid JSON."""),
            ("human", "Subject: {subject}\nFrom: {sender}\n\nBody:\n{body}"),
        ])

        chain = prompt | self._llm | JsonOutputParser()
        result = chain.invoke({
            "subject": email.subject,
            "sender": email.sender,
            "body": email.body[:1500],
        })

        return ClassificationResult(
            priority=Priority(result["priority"]),
            category=Category(result["category"]),
            intent=Intent(result["intent"]),
            confidence=float(result.get("confidence", 0.8)),
            reasoning=result.get("reasoning", ""),
            keywords=result.get("keywords", []),
        )


def get_classifier():
    if settings.llm_provider.lower() == "mock":
        return MockClassifier()
    return LLMClassifier()

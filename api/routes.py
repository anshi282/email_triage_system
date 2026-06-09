from __future__ import annotations
from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from email_processor.models import (
    Email, TriageResult, FeedbackRecord, Priority, Category, RoutingAction
)
from email_processor.fetcher import get_fetcher
from agent.triage_agent import TriageAgent
from learning.feedback_store import FeedbackStore
from learning.context_builder import ContextBuilder

router = APIRouter()

# Singleton instances
_agent = TriageAgent()
_feedback_store = FeedbackStore()
_context_builder = ContextBuilder()

# In-memory cache of processed results (session)
_results_cache: dict[str, TriageResult] = {}


# ── Request/Response schemas ───────────────────────────────────────────────────

class TriageRequest(BaseModel):
    subject: str
    sender: str
    body: str
    thread_id: Optional[str] = None
    cc: List[str] = []
    attachments: List[str] = []


class FeedbackRequest(BaseModel):
    email_id: str
    corrected_priority: Optional[str] = None
    corrected_category: Optional[str] = None
    corrected_action: Optional[str] = None
    feedback_text: Optional[str] = None


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/triage", response_model=dict)
async def triage_email(req: TriageRequest):
    """Triage a single email and return the structured result."""
    email = Email(
        subject=req.subject,
        sender=req.sender,
        body=req.body,
        thread_id=req.thread_id,
        cc=req.cc,
        attachments=req.attachments,
    )
    result = _agent.triage(email)
    _results_cache[result.email_id] = result
    return _serialize_result(result)


@router.get("/emails", response_model=List[dict])
async def list_emails():
    """Fetch all sample emails and triage them (batch mode)."""
    fetcher = get_fetcher()
    emails = fetcher.fetch()
    results = []
    for email in emails:
        if email.id in _results_cache:
            results.append(_serialize_result(_results_cache[email.id]))
        else:
            result = _agent.triage(email)
            _results_cache[result.email_id] = result
            results.append(_serialize_result(result))
    return results


@router.get("/emails/{email_id}", response_model=dict)
async def get_email(email_id: str):
    """Get a specific triaged email by ID."""
    if email_id not in _results_cache:
        raise HTTPException(status_code=404, detail="Email not found")
    return _serialize_result(_results_cache[email_id])


@router.post("/feedback", response_model=dict)
async def submit_feedback(req: FeedbackRequest):
    """Submit a correction/feedback for a triage result."""
    if req.email_id not in _results_cache:
        raise HTTPException(status_code=404, detail="Email result not found")

    original = _results_cache[req.email_id]
    feedback = FeedbackRecord(
        email_id=req.email_id,
        original_result=original,
        corrected_priority=Priority(req.corrected_priority) if req.corrected_priority else None,
        corrected_category=Category(req.corrected_category) if req.corrected_category else None,
        corrected_action=RoutingAction(req.corrected_action) if req.corrected_action else None,
        feedback_text=req.feedback_text,
    )
    _feedback_store.save_feedback(feedback)
    return {"status": "ok", "feedback_id": feedback.id}


@router.get("/stats", response_model=dict)
async def get_stats():
    """Return dashboard statistics."""
    results = list(_results_cache.values())
    priority_dist: dict[str, int] = {}
    category_dist: dict[str, int] = {}
    action_dist: dict[str, int] = {}

    for r in results:
        p = r.classification.priority.value
        c = r.classification.category.value
        a = r.routing_action.value
        priority_dist[p] = priority_dist.get(p, 0) + 1
        category_dist[c] = category_dist.get(c, 0) + 1
        action_dist[a] = action_dist.get(a, 0) + 1

    return {
        "total_processed": len(results),
        "priority_distribution": priority_dist,
        "category_distribution": category_dist,
        "action_distribution": action_dist,
        "feedback_stats": _feedback_store.stats(),
        "memory_stats": _agent.get_memory_stats(),
    }


@router.get("/health")
async def health():
    return {"status": "ok", "agent": "TriageAgent", "provider": "mock"}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _serialize_result(result: TriageResult) -> dict:
    return {
        "email_id": result.email_id,
        "subject": result.email.subject,
        "sender": result.email.sender,
        "received_at": result.email.received_at.isoformat(),
        "cc": result.email.cc,
        "attachments": result.email.attachments,
        "body_snippet": result.email.body[:200],
        "priority": result.classification.priority.value,
        "category": result.classification.category.value,
        "intent": result.classification.intent.value,
        "confidence": result.classification.confidence,
        "reasoning": result.classification.reasoning,
        "keywords": result.classification.keywords,
        "routing_action": result.routing_action.value,
        "assigned_to": result.assigned_to,
        "draft_reply": result.draft_reply,
        "notes": result.notes,
        "processed_at": result.processed_at.isoformat(),
    }

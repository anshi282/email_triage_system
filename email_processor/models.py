from __future__ import annotations
from datetime import datetime
from typing import Optional, List
from enum import Enum
from pydantic import BaseModel, Field
import uuid


class Priority(str, Enum):
    URGENT = "urgent"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class Category(str, Enum):
    SUPPORT = "support"
    SALES = "sales"
    FINANCE = "finance"
    HR = "hr"
    SPAM = "spam"
    PERSONAL = "personal"
    NEWSLETTER = "newsletter"
    OTHER = "other"


class Intent(str, Enum):
    QUESTION = "question"
    COMPLAINT = "complaint"
    REQUEST = "request"
    INFO = "info"
    FOLLOW_UP = "follow_up"


class RoutingAction(str, Enum):
    ESCALATE = "escalate"
    ASSIGN_SUPPORT = "assign_support"
    ASSIGN_SALES = "assign_sales"
    ASSIGN_FINANCE = "assign_finance"
    ASSIGN_HR = "assign_hr"
    ARCHIVE = "archive"
    DRAFT_REPLY = "draft_reply"
    MARK_SPAM = "mark_spam"
    FLAG_REVIEW = "flag_review"


class Email(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    subject: str
    sender: str
    body: str
    thread_id: Optional[str] = None
    received_at: datetime = Field(default_factory=datetime.utcnow)
    attachments: List[str] = Field(default_factory=list)
    cc: List[str] = Field(default_factory=list)
    reply_to: Optional[str] = None


class ClassificationResult(BaseModel):
    priority: Priority
    category: Category
    intent: Intent
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    keywords: List[str] = Field(default_factory=list)


class TriageResult(BaseModel):
    email_id: str
    email: Email
    classification: ClassificationResult
    routing_action: RoutingAction
    assigned_to: Optional[str] = None
    draft_reply: Optional[str] = None
    notes: str = ""
    processed_at: datetime = Field(default_factory=datetime.utcnow)
    from_feedback: bool = False


class FeedbackRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email_id: str
    original_result: TriageResult
    corrected_priority: Optional[Priority] = None
    corrected_category: Optional[Category] = None
    corrected_action: Optional[RoutingAction] = None
    feedback_text: Optional[str] = None
    submitted_at: datetime = Field(default_factory=datetime.utcnow)

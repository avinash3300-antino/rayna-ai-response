from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


# --- Enums ---


class EvaluationStatus(str, Enum):
    PASS = "pass"
    NEEDS_IMPROVEMENT = "needs_improvement"
    FAIL = "fail"


# --- Request Models ---


class EvaluateRequest(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid4()))
    message_id: str = Field(default_factory=lambda: str(uuid4()))
    user_question: str
    chatbot_answer: str
    context_used: list[str] = Field(default_factory=list)
    expected_domain: str = "travel"


class ChatProxyRequest(BaseModel):
    user_question: str
    session_id: str | None = None


# --- Dimension & Travel Check Models ---


class DimensionScore(BaseModel):
    name: str
    score: float = Field(ge=0, le=10)
    explanation: str


class TravelCheck(BaseModel):
    check_name: str
    passed: bool
    detail: str


# --- Evaluation Result ---


class EvaluationResult(BaseModel):
    # Identifiers
    message_id: str
    session_id: str

    # Original input
    user_question: str
    chatbot_answer: str
    context_used: list[str] = Field(default_factory=list)
    expected_domain: str = "travel"

    # Overall
    score: float = Field(ge=0, le=10)
    status: EvaluationStatus

    # Flat dimension scores (for easy access)
    relevance: float = Field(ge=0, le=10)
    correctness: float = Field(ge=0, le=10)
    completeness: float = Field(ge=0, le=10)
    clarity: float = Field(ge=0, le=10)
    helpfulness: float = Field(ge=0, le=10)
    actionability: float = Field(ge=0, le=10)
    groundedness: float = Field(ge=0, le=10)

    # Structured dimensions (for flexibility)
    dimensions: list[DimensionScore] = Field(default_factory=list)

    # Travel-specific checks
    travel_checks: list[TravelCheck] = Field(default_factory=list)

    # Feedback
    feedback: str
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    improved_answer: str

    # Metadata
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # User-editable annotations
    remark: str | None = None
    is_bookmarked: bool = False
    user_rating: str = "none"  # none, good, bad, needs_review
    tags: list[str] = Field(default_factory=list)
    updated_at: datetime | None = None


# --- Annotation Request ---


class AnnotationUpdate(BaseModel):
    remark: str | None = None
    is_bookmarked: bool | None = None
    user_rating: str | None = None
    tags: list[str] | None = None


# --- Response Wrappers ---


class EvaluateResponse(BaseModel):
    success: bool = True
    evaluation: EvaluationResult


class EvaluationListResponse(BaseModel):
    success: bool = True
    evaluations: list[EvaluationResult]
    total: int


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "rayna-evaluator"
    evaluator_mode: str


class DeleteResponse(BaseModel):
    success: bool = True
    message: str = "All evaluations cleared"

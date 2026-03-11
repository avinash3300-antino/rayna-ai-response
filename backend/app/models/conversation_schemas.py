from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.schemas import EvaluationResult


# --- Chatbot History Models ---


class ConversationSummary(BaseModel):
    session_id: str
    title: str = ""
    message_count: int = 0
    created_at: str = ""
    updated_at: str = ""


class ConversationMessage(BaseModel):
    role: str
    content: str
    tour_carousel: Any = Field(default=None, alias="tourCarousel")
    timestamp: str = ""

    model_config = {"populate_by_name": True}


class ConversationDetail(BaseModel):
    session_id: str
    title: str = ""
    messages: list[ConversationMessage] = Field(default_factory=list)


class Pagination(BaseModel):
    total: int = 0
    page: int = 1
    limit: int = 20
    pages: int = 1


# --- Response Models ---


class ConversationListResponse(BaseModel):
    success: bool = True
    conversations: list[ConversationSummary] = Field(default_factory=list)
    pagination: Pagination = Field(default_factory=Pagination)


class ConversationDetailResponse(BaseModel):
    success: bool = True
    conversation: ConversationDetail


class ConversationEvaluateResponse(BaseModel):
    success: bool = True
    session_id: str
    evaluations: list[EvaluationResult] = Field(default_factory=list)
    total_evaluated: int = 0

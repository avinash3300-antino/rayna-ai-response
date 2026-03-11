from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, String, Text
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EvaluationRow(Base):
    __tablename__ = "evaluations"

    # Primary key
    message_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)

    # Original input
    user_question: Mapped[str] = mapped_column(Text)
    chatbot_answer: Mapped[str] = mapped_column(Text)
    context_used: Mapped[list] = mapped_column(JSON, default=list)
    expected_domain: Mapped[str] = mapped_column(String(50), default="travel")

    # Overall scores
    score: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(30))

    # Flat dimension scores
    relevance: Mapped[float] = mapped_column(Float, default=0.0)
    correctness: Mapped[float] = mapped_column(Float, default=0.0)
    completeness: Mapped[float] = mapped_column(Float, default=0.0)
    clarity: Mapped[float] = mapped_column(Float, default=0.0)
    helpfulness: Mapped[float] = mapped_column(Float, default=0.0)
    actionability: Mapped[float] = mapped_column(Float, default=0.0)
    groundedness: Mapped[float] = mapped_column(Float, default=0.0)

    # Structured data (JSON columns)
    dimensions: Mapped[list] = mapped_column(JSON, default=list)
    travel_checks: Mapped[list] = mapped_column(JSON, default=list)

    # Feedback
    feedback: Mapped[str] = mapped_column(Text, default="")
    strengths: Mapped[list] = mapped_column(JSON, default=list)
    weaknesses: Mapped[list] = mapped_column(JSON, default=list)
    improved_answer: Mapped[str] = mapped_column(Text, default="")

    # Metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    # --- User-editable fields ---
    remark: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    is_bookmarked: Mapped[bool] = mapped_column(Boolean, default=False)
    user_rating: Mapped[str] = mapped_column(String(30), default="none")  # none, good, bad, needs_review
    tags: Mapped[list] = mapped_column(JSON, default=list)
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

from datetime import datetime, timezone

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession
from sqlalchemy.dialects.postgresql import insert

from app.models.db_models import EvaluationRow
from app.models.schemas import DimensionScore, EvaluationResult, EvaluationStatus, TravelCheck
from app.repositories.base import BaseEvaluationRepository


class PostgresEvaluationRepository(BaseEvaluationRepository):
    """PostgreSQL evaluation storage using SQLAlchemy async."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    def _result_to_row(self, evaluation: EvaluationResult) -> dict:
        """Convert Pydantic model to dict for DB insert."""
        return {
            "message_id": evaluation.message_id,
            "session_id": evaluation.session_id,
            "user_question": evaluation.user_question,
            "chatbot_answer": evaluation.chatbot_answer,
            "context_used": evaluation.context_used,
            "expected_domain": evaluation.expected_domain,
            "score": evaluation.score,
            "status": evaluation.status.value,
            "relevance": evaluation.relevance,
            "correctness": evaluation.correctness,
            "completeness": evaluation.completeness,
            "clarity": evaluation.clarity,
            "helpfulness": evaluation.helpfulness,
            "actionability": evaluation.actionability,
            "groundedness": evaluation.groundedness,
            "dimensions": [d.model_dump() for d in evaluation.dimensions],
            "travel_checks": [t.model_dump() for t in evaluation.travel_checks],
            "feedback": evaluation.feedback,
            "strengths": evaluation.strengths,
            "weaknesses": evaluation.weaknesses,
            "improved_answer": evaluation.improved_answer,
            "created_at": evaluation.created_at,
            "remark": getattr(evaluation, "remark", None),
            "is_bookmarked": getattr(evaluation, "is_bookmarked", False),
            "user_rating": getattr(evaluation, "user_rating", "none"),
            "tags": getattr(evaluation, "tags", []),
        }

    def _row_to_result(self, row: EvaluationRow) -> EvaluationResult:
        """Convert DB row to Pydantic model."""
        return EvaluationResult(
            message_id=row.message_id,
            session_id=row.session_id,
            user_question=row.user_question,
            chatbot_answer=row.chatbot_answer,
            context_used=row.context_used or [],
            expected_domain=row.expected_domain,
            score=row.score,
            status=EvaluationStatus(row.status),
            relevance=row.relevance,
            correctness=row.correctness,
            completeness=row.completeness,
            clarity=row.clarity,
            helpfulness=row.helpfulness,
            actionability=row.actionability,
            groundedness=row.groundedness,
            dimensions=[DimensionScore(**d) for d in (row.dimensions or [])],
            travel_checks=[TravelCheck(**t) for t in (row.travel_checks or [])],
            feedback=row.feedback,
            strengths=row.strengths or [],
            weaknesses=row.weaknesses or [],
            improved_answer=row.improved_answer,
            created_at=row.created_at,
            remark=row.remark,
            is_bookmarked=row.is_bookmarked,
            user_rating=row.user_rating,
            tags=row.tags or [],
            updated_at=row.updated_at,
        )

    async def save(self, evaluation: EvaluationResult) -> None:
        data = self._result_to_row(evaluation)
        async with self._session_factory() as session:
            stmt = insert(EvaluationRow).values(**data)
            stmt = stmt.on_conflict_do_update(
                index_elements=["message_id"],
                set_={k: v for k, v in data.items() if k != "message_id"},
            )
            await session.execute(stmt)
            await session.commit()

    async def get_by_message_id(self, message_id: str) -> EvaluationResult | None:
        async with self._session_factory() as session:
            stmt = select(EvaluationRow).where(EvaluationRow.message_id == message_id)
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            return self._row_to_result(row) if row else None

    async def list_all(self) -> list[EvaluationResult]:
        async with self._session_factory() as session:
            stmt = select(EvaluationRow).order_by(EvaluationRow.created_at.desc())
            result = await session.execute(stmt)
            rows = result.scalars().all()
            return [self._row_to_result(row) for row in rows]

    async def delete_all(self) -> int:
        async with self._session_factory() as session:
            result = await session.execute(delete(EvaluationRow))
            await session.commit()
            return result.rowcount or 0

    # --- User annotation methods ---

    async def update_remark(self, message_id: str, remark: str) -> EvaluationResult | None:
        async with self._session_factory() as session:
            stmt = (
                update(EvaluationRow)
                .where(EvaluationRow.message_id == message_id)
                .values(remark=remark, updated_at=datetime.now(timezone.utc))
                .returning(EvaluationRow)
            )
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            await session.commit()
            return self._row_to_result(row) if row else None

    async def update_bookmark(self, message_id: str, is_bookmarked: bool) -> EvaluationResult | None:
        async with self._session_factory() as session:
            stmt = (
                update(EvaluationRow)
                .where(EvaluationRow.message_id == message_id)
                .values(is_bookmarked=is_bookmarked, updated_at=datetime.now(timezone.utc))
                .returning(EvaluationRow)
            )
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            await session.commit()
            return self._row_to_result(row) if row else None

    async def update_user_rating(self, message_id: str, user_rating: str) -> EvaluationResult | None:
        async with self._session_factory() as session:
            stmt = (
                update(EvaluationRow)
                .where(EvaluationRow.message_id == message_id)
                .values(user_rating=user_rating, updated_at=datetime.now(timezone.utc))
                .returning(EvaluationRow)
            )
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            await session.commit()
            return self._row_to_result(row) if row else None

    async def update_tags(self, message_id: str, tags: list[str]) -> EvaluationResult | None:
        async with self._session_factory() as session:
            stmt = (
                update(EvaluationRow)
                .where(EvaluationRow.message_id == message_id)
                .values(tags=tags, updated_at=datetime.now(timezone.utc))
                .returning(EvaluationRow)
            )
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            await session.commit()
            return self._row_to_result(row) if row else None

from app.models.schemas import EvaluationResult
from app.repositories.base import BaseEvaluationRepository


class InMemoryEvaluationRepository(BaseEvaluationRepository):
    """In-memory evaluation storage using a Python dict. Replace with DB implementation later."""

    def __init__(self) -> None:
        self._store: dict[str, EvaluationResult] = {}

    async def save(self, evaluation: EvaluationResult) -> None:
        self._store[evaluation.message_id] = evaluation

    async def get_by_message_id(self, message_id: str) -> EvaluationResult | None:
        return self._store.get(message_id)

    async def list_all(self) -> list[EvaluationResult]:
        return sorted(
            self._store.values(),
            key=lambda e: e.created_at,
            reverse=True,
        )

    async def delete_all(self) -> int:
        count = len(self._store)
        self._store.clear()
        return count

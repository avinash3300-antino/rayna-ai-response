from abc import ABC, abstractmethod

from app.models.schemas import EvaluationResult


class BaseEvaluationRepository(ABC):
    """Abstract base for evaluation storage. Implement this to swap storage backends."""

    @abstractmethod
    async def save(self, evaluation: EvaluationResult) -> None:
        ...

    @abstractmethod
    async def get_by_message_id(self, message_id: str) -> EvaluationResult | None:
        ...

    @abstractmethod
    async def list_all(self) -> list[EvaluationResult]:
        ...

    @abstractmethod
    async def delete_all(self) -> int:
        """Delete all evaluations. Returns count of deleted items."""
        ...

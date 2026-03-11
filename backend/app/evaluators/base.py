from abc import ABC, abstractmethod

from app.models.schemas import EvaluateRequest, EvaluationResult


class BaseEvaluator(ABC):
    """Abstract base for evaluation logic. Implement for LLM or mock evaluation."""

    @abstractmethod
    async def evaluate(self, request: EvaluateRequest) -> EvaluationResult:
        ...

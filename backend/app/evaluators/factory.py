from app.config import EvaluatorMode, get_settings
from app.evaluators.base import BaseEvaluator
from app.evaluators.mock_evaluator import MockEvaluator


def create_evaluator() -> BaseEvaluator:
    """Factory to create the appropriate evaluator based on config."""
    settings = get_settings()

    if settings.EVALUATOR_MODE == EvaluatorMode.LLM:
        from app.evaluators.llm_evaluator import LLMEvaluator
        return LLMEvaluator()

    return MockEvaluator()

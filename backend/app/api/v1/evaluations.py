import structlog
from fastapi import APIRouter, HTTPException

from app.evaluators.base import BaseEvaluator
from app.models.schemas import (
    AnnotationUpdate,
    ChatProxyRequest,
    DeleteResponse,
    EvaluateRequest,
    EvaluateResponse,
    EvaluationListResponse,
)
from app.repositories.base import BaseEvaluationRepository
from app.repositories.postgres import PostgresEvaluationRepository
from app.services.chatbot_client import ChatbotClient

logger = structlog.get_logger()

router = APIRouter(prefix="/api/evaluations", tags=["evaluations"])

# These get set by main.py during startup
_evaluator: BaseEvaluator | None = None
_repository: BaseEvaluationRepository | None = None


def init_router(evaluator: BaseEvaluator, repository: BaseEvaluationRepository) -> None:
    """Wire dependencies into the router. Called during app startup."""
    global _evaluator, _repository
    _evaluator = evaluator
    _repository = repository


def _get_evaluator() -> BaseEvaluator:
    if _evaluator is None:
        raise RuntimeError("Evaluator not initialized")
    return _evaluator


def _get_repository() -> BaseEvaluationRepository:
    if _repository is None:
        raise RuntimeError("Repository not initialized")
    return _repository


@router.post("/", response_model=EvaluateResponse)
async def evaluate(request: EvaluateRequest) -> EvaluateResponse:
    """Evaluate a chatbot answer and store the result."""
    evaluator = _get_evaluator()
    repository = _get_repository()

    logger.info(
        "evaluation_requested",
        message_id=request.message_id,
        session_id=request.session_id,
        question_length=len(request.user_question),
        answer_length=len(request.chatbot_answer),
    )

    try:
        result = await evaluator.evaluate(request)
        await repository.save(result)

        logger.info(
            "evaluation_completed",
            message_id=result.message_id,
            score=result.score,
            status=result.status.value,
        )

        return EvaluateResponse(evaluation=result)

    except Exception as e:
        logger.error("evaluation_failed", error=str(e), message_id=request.message_id)
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {str(e)}")


@router.get("/", response_model=EvaluationListResponse)
async def list_evaluations() -> EvaluationListResponse:
    """Return all stored evaluations, sorted by newest first."""
    repository = _get_repository()
    evaluations = await repository.list_all()
    return EvaluationListResponse(evaluations=evaluations, total=len(evaluations))


@router.get("/{message_id}", response_model=EvaluateResponse)
async def get_evaluation(message_id: str) -> EvaluateResponse:
    """Return a single evaluation by message_id."""
    repository = _get_repository()
    result = await repository.get_by_message_id(message_id)

    if result is None:
        raise HTTPException(status_code=404, detail=f"Evaluation not found: {message_id}")

    return EvaluateResponse(evaluation=result)


@router.delete("/", response_model=DeleteResponse)
async def delete_evaluations() -> DeleteResponse:
    """Clear all stored evaluations."""
    repository = _get_repository()
    count = await repository.delete_all()
    logger.info("evaluations_cleared", count=count)
    return DeleteResponse(message=f"Cleared {count} evaluations")


@router.post("/evaluate-live", response_model=EvaluateResponse)
async def evaluate_live(request: ChatProxyRequest) -> EvaluateResponse:
    """Send question to chatbot, then evaluate the response."""
    evaluator = _get_evaluator()
    repository = _get_repository()

    try:
        # Call existing chatbot
        client = ChatbotClient()
        chatbot_response = await client.send_message(
            question=request.user_question,
            session_id=request.session_id,
        )

        # Build evaluation request
        eval_request = EvaluateRequest(
            session_id=chatbot_response.session_id or "live",
            user_question=request.user_question,
            chatbot_answer=chatbot_response.message,
        )

        # Evaluate
        result = await evaluator.evaluate(eval_request)
        await repository.save(result)

        logger.info(
            "live_evaluation_completed",
            message_id=result.message_id,
            score=result.score,
        )

        return EvaluateResponse(evaluation=result)

    except Exception as e:
        logger.error("live_evaluation_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Live evaluation failed: {str(e)}")


@router.patch("/{message_id}/annotate", response_model=EvaluateResponse)
async def annotate_evaluation(message_id: str, body: AnnotationUpdate) -> EvaluateResponse:
    """Update user annotations (remark, bookmark, rating, tags) on an evaluation."""
    repository = _get_repository()

    if not isinstance(repository, PostgresEvaluationRepository):
        raise HTTPException(status_code=501, detail="Annotations require PostgreSQL storage")

    existing = await repository.get_by_message_id(message_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Evaluation not found: {message_id}")

    result = existing

    if body.remark is not None:
        result = await repository.update_remark(message_id, body.remark) or result

    if body.is_bookmarked is not None:
        result = await repository.update_bookmark(message_id, body.is_bookmarked) or result

    if body.user_rating is not None:
        result = await repository.update_user_rating(message_id, body.user_rating) or result

    if body.tags is not None:
        result = await repository.update_tags(message_id, body.tags) or result

    logger.info("evaluation_annotated", message_id=message_id)
    return EvaluateResponse(evaluation=result)

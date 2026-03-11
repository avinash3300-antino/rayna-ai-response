import structlog
from fastapi import APIRouter, HTTPException

from app.evaluators.base import BaseEvaluator
from app.models.schemas import EvaluateRequest
from app.models.conversation_schemas import (
    ConversationDetail,
    ConversationDetailResponse,
    ConversationEvaluateResponse,
    ConversationListResponse,
    ConversationMessage,
    ConversationSummary,
    Pagination,
)
from app.repositories.base import BaseEvaluationRepository
from app.services.chatbot_client import ChatbotClient

logger = structlog.get_logger()

router = APIRouter(prefix="/api/conversations", tags=["conversations"])

_evaluator: BaseEvaluator | None = None
_repository: BaseEvaluationRepository | None = None


def init_router(evaluator: BaseEvaluator, repository: BaseEvaluationRepository) -> None:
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


@router.get("/", response_model=ConversationListResponse)
async def list_conversations(page: int = 1, limit: int = 20) -> ConversationListResponse:
    """Proxy chatbot conversation history list."""
    try:
        client = ChatbotClient()
        data = await client.get_conversations(page=page, limit=limit)

        conversations = []
        for c in data.get("conversations", []):
            conversations.append(
                ConversationSummary(
                    session_id=c.get("session_id", ""),
                    title=c.get("title", "Untitled"),
                    message_count=c.get("message_count", 0),
                    created_at=c.get("created_at", ""),
                    updated_at=c.get("updated_at", ""),
                )
            )

        pagination_data = data.get("pagination", {})
        pagination = Pagination(
            total=pagination_data.get("total", 0),
            page=pagination_data.get("page", page),
            limit=pagination_data.get("limit", limit),
            pages=pagination_data.get("pages", 1),
        )

        return ConversationListResponse(
            conversations=conversations, pagination=pagination
        )

    except Exception as e:
        logger.error("fetch_conversations_failed", error=str(e))
        raise HTTPException(status_code=502, detail=f"Failed to fetch conversations: {str(e)}")


@router.get("/{session_id}", response_model=ConversationDetailResponse)
async def get_conversation(session_id: str) -> ConversationDetailResponse:
    """Proxy a single conversation's messages."""
    try:
        client = ChatbotClient()
        data = await client.get_conversation_messages(session_id=session_id)

        messages = []
        for m in data.get("messages", []):
            messages.append(
                ConversationMessage(
                    role=m.get("role", ""),
                    content=m.get("content", ""),
                    tourCarousel=m.get("tourCarousel"),
                    timestamp=m.get("timestamp", ""),
                )
            )

        conversation = ConversationDetail(
            session_id=session_id,
            title=data.get("title", "Conversation"),
            messages=messages,
        )

        return ConversationDetailResponse(conversation=conversation)

    except Exception as e:
        logger.error("fetch_conversation_failed", error=str(e), session_id=session_id)
        raise HTTPException(status_code=502, detail=f"Failed to fetch conversation: {str(e)}")


@router.post("/{session_id}/evaluate", response_model=ConversationEvaluateResponse)
async def evaluate_conversation(session_id: str) -> ConversationEvaluateResponse:
    """Fetch conversation messages, then evaluate all assistant responses."""
    evaluator = _get_evaluator()
    repository = _get_repository()

    try:
        client = ChatbotClient()
        data = await client.get_conversation_messages(session_id=session_id)

        messages = data.get("messages", [])
        evaluations = []

        # Pair each assistant message with the preceding user message
        for i, msg in enumerate(messages):
            if msg.get("role") != "assistant":
                continue

            # Find the preceding user message
            user_question = ""
            for j in range(i - 1, -1, -1):
                if messages[j].get("role") == "user":
                    user_question = messages[j].get("content", "")
                    break

            if not user_question:
                continue

            assistant_answer = msg.get("content", "")
            if not assistant_answer:
                continue

            try:
                eval_request = EvaluateRequest(
                    session_id=session_id,
                    user_question=user_question,
                    chatbot_answer=assistant_answer,
                )
                result = await evaluator.evaluate(eval_request)
                await repository.save(result)
                evaluations.append(result)

                logger.info(
                    "conversation_message_evaluated",
                    session_id=session_id,
                    message_id=result.message_id,
                    score=result.score,
                )
            except Exception as eval_err:
                logger.error(
                    "conversation_message_eval_failed",
                    session_id=session_id,
                    error=str(eval_err),
                )

        return ConversationEvaluateResponse(
            session_id=session_id,
            evaluations=evaluations,
            total_evaluated=len(evaluations),
        )

    except Exception as e:
        logger.error("evaluate_conversation_failed", error=str(e), session_id=session_id)
        raise HTTPException(
            status_code=500, detail=f"Failed to evaluate conversation: {str(e)}"
        )

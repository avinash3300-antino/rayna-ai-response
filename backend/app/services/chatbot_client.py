import httpx
import structlog

from app.config import get_settings

logger = structlog.get_logger()


class ChatbotResponse:
    """Parsed response from the existing Rayna chatbot."""

    def __init__(self, message: str, session_id: str, raw: dict) -> None:
        self.message = message
        self.session_id = session_id
        self.raw = raw


class ChatbotClient:
    """HTTP client for the existing Rayna Tours chatbot backend."""

    def __init__(self) -> None:
        self.base_url = get_settings().CHATBOT_BASE_URL

    async def send_message(
        self, question: str, session_id: str | None = None
    ) -> ChatbotResponse:
        """Send a question to the chatbot and return its response."""
        payload: dict = {"message": question}
        if session_id:
            payload["sessionId"] = session_id

        logger.info(
            "chatbot_request",
            url=f"{self.base_url}/api/chat",
            question_length=len(question),
        )

        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        logger.info(
            "chatbot_response_received",
            session_id=data.get("session_id"),
            answer_length=len(data.get("message", "")),
        )

        return ChatbotResponse(
            message=data.get("message", ""),
            session_id=data.get("session_id", ""),
            raw=data,
        )

    async def get_conversations(
        self, page: int = 1, limit: int = 20
    ) -> dict:
        """Fetch conversation history list from the chatbot."""
        url = f"{self.base_url}/api/history/"
        params = {"page": page, "limit": limit}

        logger.info("fetching_conversations", url=url, page=page, limit=limit)

        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

        logger.info(
            "conversations_fetched",
            total=data.get("pagination", {}).get("total", 0),
        )
        return data

    async def get_conversation_messages(
        self, session_id: str, page: int = 1, limit: int = 50
    ) -> dict:
        """Fetch messages for a specific conversation from the chatbot."""
        url = f"{self.base_url}/api/history/{session_id}"
        params = {"page": page, "limit": limit}

        logger.info("fetching_conversation_messages", url=url, session_id=session_id)

        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

        logger.info(
            "conversation_messages_fetched",
            session_id=session_id,
            message_count=len(data.get("messages", [])),
        )
        return data

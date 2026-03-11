from enum import Enum
from functools import lru_cache

from pydantic_settings import BaseSettings


class EvaluatorMode(str, Enum):
    MOCK = "mock"
    LLM = "llm"


class LLMProvider(str, Enum):
    OPENAI = "openai"
    CLAUDE = "claude"


class Settings(BaseSettings):
    PORT: int = 3002
    CORS_ORIGIN: str = "http://localhost:3005"

    EVALUATOR_MODE: EvaluatorMode = EvaluatorMode.MOCK
    LLM_PROVIDER: LLMProvider = LLMProvider.OPENAI

    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    CHATBOT_BASE_URL: str = "http://localhost:3001"

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/rayna_evaluator"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.evaluations import init_router as init_evaluations_router, router as evaluations_router
from app.api.v1.conversations import init_router as init_conversations_router, router as conversations_router
from app.config import get_settings
from app.database import async_session, create_tables, dispose_engine
from app.evaluators.factory import create_evaluator
from app.models.schemas import HealthResponse
from app.repositories.postgres import PostgresEvaluationRepository

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Startup and shutdown lifecycle."""
    settings = get_settings()

    logger.info(
        "starting_evaluator",
        port=settings.PORT,
        evaluator_mode=settings.EVALUATOR_MODE.value,
        llm_provider=settings.LLM_PROVIDER.value,
    )

    # Create database tables
    logger.info("creating_database_tables", database_url=settings.DATABASE_URL.split("@")[-1])
    await create_tables()

    # Create dependencies
    evaluator = create_evaluator()
    repository = PostgresEvaluationRepository(async_session)

    # Wire into routers
    init_evaluations_router(evaluator, repository)
    init_conversations_router(evaluator, repository)

    logger.info("evaluator_ready", mode=settings.EVALUATOR_MODE.value, storage="postgresql")
    yield

    await dispose_engine()
    logger.info("evaluator_shutdown")


app = FastAPI(
    title="Rayna Evaluator",
    description="AI Response Evaluation System for Rayna Tours Chatbot",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.CORS_ORIGIN, "http://localhost:3000", "http://localhost:3005"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(evaluations_router)
app.include_router(conversations_router)


@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health() -> HealthResponse:
    return HealthResponse(evaluator_mode=get_settings().EVALUATOR_MODE.value)

import json
import structlog

from app.config import LLMProvider, get_settings
from app.evaluators.base import BaseEvaluator
from app.models.schemas import (
    DimensionScore,
    EvaluateRequest,
    EvaluationResult,
    EvaluationStatus,
    TravelCheck,
)
from app.prompts.evaluation import EVALUATION_SYSTEM_PROMPT, build_evaluation_prompt

logger = structlog.get_logger()


class LLMEvaluator(BaseEvaluator):
    """LLM-powered evaluator supporting OpenAI and Claude."""

    def __init__(self) -> None:
        self.settings = get_settings()

    async def evaluate(self, request: EvaluateRequest) -> EvaluationResult:
        prompt = build_evaluation_prompt(
            user_question=request.user_question,
            chatbot_answer=request.chatbot_answer,
            context_used=request.context_used if request.context_used else None,
            expected_domain=request.expected_domain,
        )

        logger.info(
            "llm_evaluation_started",
            provider=self.settings.LLM_PROVIDER.value,
            message_id=request.message_id,
        )

        raw_response = await self._call_llm(prompt)
        parsed = self._parse_response(raw_response)

        return self._build_result(request, parsed)

    async def _call_llm(self, prompt: str) -> str:
        if self.settings.LLM_PROVIDER == LLMProvider.OPENAI:
            return await self._call_openai(prompt)
        return await self._call_claude(prompt)

    async def _call_openai(self, prompt: str) -> str:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self.settings.OPENAI_API_KEY)

        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": EVALUATION_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content
        if not content:
            raise ValueError("Empty response from OpenAI")
        return content

    async def _call_claude(self, prompt: str) -> str:
        from anthropic import AsyncAnthropic

        client = AsyncAnthropic(api_key=self.settings.ANTHROPIC_API_KEY)

        response = await client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=EVALUATION_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
        )

        content = response.content[0]
        if content.type != "text":
            raise ValueError(f"Unexpected response type: {content.type}")
        return content.text

    def _parse_response(self, raw: str) -> dict:
        """Parse LLM JSON response, handling markdown code fences if present."""
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            # Remove first line (```json) and last line (```)
            lines = [l for l in lines if not l.strip().startswith("```")]
            cleaned = "\n".join(lines)

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error("json_parse_failed", raw=raw[:500], error=str(e))
            raise ValueError(f"Failed to parse LLM response as JSON: {e}")

    def _build_result(self, request: EvaluateRequest, parsed: dict) -> EvaluationResult:
        """Convert parsed JSON dict into EvaluationResult."""
        score = float(parsed.get("score", 0))
        status_str = parsed.get("status", "")

        if status_str in ("pass", "needs_improvement", "fail"):
            status = EvaluationStatus(status_str)
        else:
            status = (
                EvaluationStatus.PASS if score >= 7
                else EvaluationStatus.NEEDS_IMPROVEMENT if score >= 4
                else EvaluationStatus.FAIL
            )

        dimensions = [
            DimensionScore(
                name=d["name"],
                score=float(d["score"]),
                explanation=d.get("explanation", ""),
            )
            for d in parsed.get("dimensions", [])
        ]

        travel_checks = [
            TravelCheck(
                check_name=tc["check_name"],
                passed=bool(tc["passed"]),
                detail=tc.get("detail", ""),
            )
            for tc in parsed.get("travel_checks", [])
        ]

        return EvaluationResult(
            message_id=request.message_id,
            session_id=request.session_id,
            user_question=request.user_question,
            chatbot_answer=request.chatbot_answer,
            context_used=request.context_used,
            expected_domain=request.expected_domain,
            score=round(score, 1),
            status=status,
            relevance=float(parsed.get("relevance", 0)),
            correctness=float(parsed.get("correctness", 0)),
            completeness=float(parsed.get("completeness", 0)),
            clarity=float(parsed.get("clarity", 0)),
            helpfulness=float(parsed.get("helpfulness", 0)),
            actionability=float(parsed.get("actionability", 0)),
            groundedness=float(parsed.get("groundedness", 0)),
            dimensions=dimensions,
            travel_checks=travel_checks,
            feedback=parsed.get("feedback", ""),
            strengths=parsed.get("strengths", []),
            weaknesses=parsed.get("weaknesses", []),
            improved_answer=parsed.get("improved_answer", ""),
        )

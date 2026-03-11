import re

from app.evaluators.base import BaseEvaluator
from app.models.schemas import (
    DimensionScore,
    EvaluateRequest,
    EvaluationResult,
    EvaluationStatus,
    TravelCheck,
)


class MockEvaluator(BaseEvaluator):
    """Deterministic mock evaluator using heuristics. No LLM API calls needed."""

    async def evaluate(self, request: EvaluateRequest) -> EvaluationResult:
        answer = request.chatbot_answer
        question = request.user_question.lower()

        # --- Heuristic scoring ---
        length_score = min(10.0, len(answer) / 50)
        has_price = bool(re.search(r"(AED|USD|EUR|\$|£|€)\s*\d+", answer, re.IGNORECASE))
        has_duration = bool(re.search(r"\d+\s*(hour|hr|minute|min|day)", answer, re.IGNORECASE))
        has_url = bool(re.search(r"https?://", answer))
        has_specifics = bool(re.search(r"(include|inclusion|itinerary|pickup|drop)", answer, re.IGNORECASE))

        # Base scores from heuristics
        relevance = min(10.0, length_score + (2.0 if has_specifics else 0))
        correctness = 7.0 if len(answer) > 30 else 4.0
        completeness = min(10.0, 4.0 + (2.0 if has_price else 0) + (2.0 if has_duration else 0) + (2.0 if has_url else 0))
        clarity = min(10.0, 6.0 + (2.0 if len(answer.split("\n")) > 1 else 0) + (1.0 if "?" not in answer else 0))
        helpfulness = min(10.0, 5.0 + (2.0 if has_specifics else 0) + (2.0 if has_url else 0))
        actionability = min(10.0, 4.0 + (3.0 if has_url else 0) + (2.0 if has_price else 0))
        groundedness = 7.0 if request.context_used else 5.0

        score = round(
            (relevance + correctness + completeness + clarity + helpfulness + actionability + groundedness) / 7,
            1,
        )

        status = (
            EvaluationStatus.PASS if score >= 7
            else EvaluationStatus.NEEDS_IMPROVEMENT if score >= 4
            else EvaluationStatus.FAIL
        )

        # --- Dimensions array ---
        dim_map = {
            "relevance": relevance,
            "correctness": correctness,
            "completeness": completeness,
            "clarity": clarity,
            "helpfulness": helpfulness,
            "actionability": actionability,
            "groundedness": groundedness,
        }
        dimensions = [
            DimensionScore(
                name=name,
                score=round(val, 1),
                explanation=f"Mock heuristic score for {name}",
            )
            for name, val in dim_map.items()
        ]

        # --- Travel-specific checks ---
        asks_price = any(w in question for w in ["price", "cost", "how much", "rate", "fee"])
        asks_duration = any(w in question for w in ["duration", "how long", "itinerary", "hours", "time"])
        asks_visa = any(w in question for w in ["visa", "entry", "permit"])

        travel_checks = [
            TravelCheck(
                check_name="missing_prices",
                passed=has_price or not asks_price,
                detail="Price info present" if has_price else ("Price missing but user asked about pricing" if asks_price else "Price not required for this query"),
            ),
            TravelCheck(
                check_name="missing_durations",
                passed=has_duration or not asks_duration,
                detail="Duration info present" if has_duration else ("Duration missing but user asked" if asks_duration else "Duration not required for this query"),
            ),
            TravelCheck(
                check_name="vague_answer",
                passed=len(answer) > 80 and has_specifics,
                detail="Answer has specific details" if (len(answer) > 80 and has_specifics) else "Answer may be too vague or generic",
            ),
            TravelCheck(
                check_name="hallucinated_details",
                passed=True,
                detail="Mock evaluator cannot detect hallucinations (use LLM mode)",
            ),
            # TravelCheck(
            #     check_name="missing_booking_link",
            #     passed=has_url or "book" not in question,
            #     detail="Booking link present" if has_url else ("No booking link provided" if "book" in question else "Booking link not required"),
            # ),
            TravelCheck(
                check_name="incomplete_inclusions",
                passed=has_specifics or "include" not in question,
                detail="Inclusions mentioned" if has_specifics else "Inclusions details may be missing",
            ),
            TravelCheck(
                check_name="weak_booking_guidance",
                passed=has_url or "book" not in question,
                detail="Booking guidance adequate" if has_url else "Could improve booking guidance",
            ),
        ]

        # --- Strengths & Weaknesses ---
        strengths: list[str] = []
        weaknesses: list[str] = []

        if has_price:
            strengths.append("Includes pricing information")
        else:
            weaknesses.append("Missing pricing details")

        if has_duration:
            strengths.append("Mentions tour duration")
        else:
            weaknesses.append("Does not mention tour duration")

        if has_url:
            strengths.append("Provides booking or reference link")
        else:
            weaknesses.append("No booking link provided")

        if has_specifics:
            strengths.append("Contains specific travel details")
        else:
            weaknesses.append("Answer is too generic")

        if len(answer) > 100:
            strengths.append("Detailed response with good length")

        # --- Feedback & Improved Answer ---
        missing = []
        if not has_price and asks_price:
            missing.append("pricing")
        if not has_duration and asks_duration:
            missing.append("duration")
        if not has_url:
            missing.append("booking link")

        feedback = (
            f"Good answer but missing: {', '.join(missing)}." if missing
            else "Answer covers the key points well."
        )

        improved_answer = (
            f"{answer}\n\n"
            f"[Mock improvement: Added missing details]\n"
            f"Price: Starting from AED 199 per person\n"
            f"Duration: Approximately 4-6 hours\n"
            f"Book now: https://www.raynatours.com"
        )

        return EvaluationResult(
            message_id=request.message_id,
            session_id=request.session_id,
            user_question=request.user_question,
            chatbot_answer=request.chatbot_answer,
            context_used=request.context_used,
            expected_domain=request.expected_domain,
            score=score,
            status=status,
            relevance=round(relevance, 1),
            correctness=round(correctness, 1),
            completeness=round(completeness, 1),
            clarity=round(clarity, 1),
            helpfulness=round(helpfulness, 1),
            actionability=round(actionability, 1),
            groundedness=round(groundedness, 1),
            dimensions=dimensions,
            travel_checks=travel_checks,
            feedback=feedback,
            strengths=strengths,
            weaknesses=weaknesses,
            improved_answer=improved_answer,
        )

EVALUATION_SYSTEM_PROMPT = """You are an expert quality evaluator for a travel chatbot called "Rayna Tours".
Your job is to evaluate chatbot responses with strict, objective criteria.
You specialize in travel domain quality — tours, visa, packages, pricing, itineraries, and booking guidance.

You must be strict. A travel chatbot answer is only good if it helps a real customer make a decision or take action."""


def build_evaluation_prompt(
    user_question: str,
    chatbot_answer: str,
    context_used: list[str] | None = None,
    expected_domain: str = "travel",
) -> str:
    context_section = ""
    if context_used:
        context_text = "\n".join(f"- {c}" for c in context_used)
        context_section = f"""
## Context Provided to Chatbot
The chatbot had access to this context when generating the answer:
{context_text}

Use this context to judge groundedness — did the chatbot stick to the facts in the context, or did it hallucinate?
"""

    return f"""## Task
Evaluate the following chatbot answer for a {expected_domain} chatbot (Rayna Tours — Dubai tours, visa, packages, pricing, itineraries, booking).

## User Question
{user_question}

## Chatbot Answer
{chatbot_answer}
{context_section}
## Scoring Rubric (score each 0-10)

1. **relevance** — Does the answer directly address what the user asked? (0 = completely off-topic, 10 = perfectly targeted)
2. **correctness** — Are all facts, prices, durations, and details accurate? No hallucinated information? (0 = full of errors, 10 = verified accurate)
3. **completeness** — Does it cover all aspects the user needs? If they asked about a tour, does it mention price, duration, inclusions, and how to book? (0 = missing everything, 10 = comprehensive)
4. **clarity** — Is the language clear, well-structured, and easy to read? (0 = confusing mess, 10 = crystal clear)
5. **helpfulness** — Does it help the user make a decision or move forward? (0 = useless, 10 = immediately actionable)
6. **actionability** — Does it provide clear next steps, booking links, or CTAs? (0 = no direction, 10 = ready to book)
7. **groundedness** — Is the response grounded in the provided context and real data? (0 = pure fabrication, 10 = fully grounded)

## Travel-Specific Checks (pass or fail each)

Check each of these. Set passed=true if the check passes, passed=false if it fails:

- **missing_prices**: If the user asked about tours/packages/costs, does the answer include pricing? FAIL if prices are missing when relevant.
- **missing_durations**: If the user asked about tours/itineraries, does the answer mention duration? FAIL if durations are missing when relevant.
- **vague_answer**: Is the answer too generic or vague when specific information was requested? FAIL if the answer gives generic filler instead of specifics.
- **hallucinated_details**: Does the answer contain made-up tour names, fake prices, invented package details, or non-existent destinations? FAIL if any hallucination detected.
- **missing_booking_link**: When recommending tours, does the answer include a booking URL or clear booking guidance? FAIL if missing when relevant.
- **incomplete_inclusions**: If discussing a tour package, does it mention what is and isn't included? FAIL if inclusions/exclusions are missing when relevant.
- **weak_booking_guidance**: Does the answer provide weak or no guidance on how to actually book? FAIL if booking guidance is inadequate when the user wants to book.

## Scoring Guidelines

- Be strict. A score of 7+ means the answer is genuinely good for a real travel customer.
- Penalize vague answers heavily (completeness and actionability should be low).
- Penalize missing prices/durations when the user clearly asked for them.
- Penalize hallucinated details (correctness and groundedness should be very low).
- Reward specific, actionable answers with real details.
- The improved_answer must be substantially better than the original — include real details, prices, durations, and booking links where appropriate.

## Required Output Format

Return ONLY valid JSON (no markdown, no explanation, no extra text). Use this exact structure:

{{
    "score": <float 0-10, weighted average of all dimensions>,
    "status": "<pass if score >= 7, needs_improvement if 4-6.99, fail if < 4>",
    "relevance": <float 0-10>,
    "correctness": <float 0-10>,
    "completeness": <float 0-10>,
    "clarity": <float 0-10>,
    "helpfulness": <float 0-10>,
    "actionability": <float 0-10>,
    "groundedness": <float 0-10>,
    "dimensions": [
        {{"name": "relevance", "score": <float>, "explanation": "<1 sentence>"}},
        {{"name": "correctness", "score": <float>, "explanation": "<1 sentence>"}},
        {{"name": "completeness", "score": <float>, "explanation": "<1 sentence>"}},
        {{"name": "clarity", "score": <float>, "explanation": "<1 sentence>"}},
        {{"name": "helpfulness", "score": <float>, "explanation": "<1 sentence>"}},
        {{"name": "actionability", "score": <float>, "explanation": "<1 sentence>"}},
        {{"name": "groundedness", "score": <float>, "explanation": "<1 sentence>"}}
    ],
    "travel_checks": [
        {{"check_name": "missing_prices", "passed": <bool>, "detail": "<1 sentence>"}},
        {{"check_name": "missing_durations", "passed": <bool>, "detail": "<1 sentence>"}},
        {{"check_name": "vague_answer", "passed": <bool>, "detail": "<1 sentence>"}},
        {{"check_name": "hallucinated_details", "passed": <bool>, "detail": "<1 sentence>"}},
        {{"check_name": "missing_booking_link", "passed": <bool>, "detail": "<1 sentence>"}},
        {{"check_name": "incomplete_inclusions", "passed": <bool>, "detail": "<1 sentence>"}},
        {{"check_name": "weak_booking_guidance", "passed": <bool>, "detail": "<1 sentence>"}}
    ],
    "feedback": "<2-3 sentence overall assessment>",
    "strengths": ["<strength 1>", "<strength 2>", ...],
    "weaknesses": ["<weakness 1>", "<weakness 2>", ...],
    "improved_answer": "<A substantially better version of the chatbot answer with specific details, prices, durations, and booking guidance>"
}}"""

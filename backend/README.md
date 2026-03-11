# Rayna Evaluator — Backend

AI Response Evaluation System for the Rayna Tours Chatbot. FastAPI backend that evaluates chatbot answers using configurable scoring (mock heuristics or LLM-powered).

## Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -e .

# Copy env and configure
cp .env.example .env
```

## Configuration

Edit `.env`:

```env
PORT=3002
CORS_ORIGIN=http://localhost:3005
EVALUATOR_MODE=mock          # "mock" or "llm"
LLM_PROVIDER=openai          # "openai" or "claude"
OPENAI_API_KEY=sk-...        # Required if EVALUATOR_MODE=llm and LLM_PROVIDER=openai
ANTHROPIC_API_KEY=sk-ant-... # Required if EVALUATOR_MODE=llm and LLM_PROVIDER=claude
CHATBOT_BASE_URL=http://localhost:3001  # Your existing chatbot
```

## Run

```bash
uvicorn app.main:app --host 0.0.0.0 --port 3002 --reload
```

API docs: http://localhost:3002/docs

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/evaluations/` | Evaluate a chatbot answer |
| POST | `/api/evaluations/evaluate-live` | Ask chatbot + evaluate |
| GET | `/api/evaluations/` | List all evaluations |
| GET | `/api/evaluations/{message_id}` | Get one evaluation |
| DELETE | `/api/evaluations/` | Clear all evaluations |
| GET | `/health` | Health check |

## Example Request

```bash
curl -X POST http://localhost:3002/api/evaluations/ \
  -H "Content-Type: application/json" \
  -d '{
    "user_question": "What are the best Dubai desert safari packages?",
    "chatbot_answer": "We have amazing desert safari options! The Premium Desert Safari includes dune bashing, camel riding, and BBQ dinner. Price starts from AED 199 per person. Duration is approximately 6 hours with hotel pickup included. Book at https://www.raynatours.com/desert-safari",
    "context_used": ["Desert Safari packages available in Dubai"],
    "expected_domain": "travel"
  }'
```

## Example Response

```json
{
  "success": true,
  "evaluation": {
    "message_id": "auto-generated-uuid",
    "score": 8.4,
    "status": "pass",
    "relevance": 9,
    "correctness": 8,
    "completeness": 8,
    "clarity": 9,
    "helpfulness": 8,
    "actionability": 8,
    "groundedness": 7,
    "dimensions": [
      {"name": "relevance", "score": 9, "explanation": "Directly addresses desert safari query"}
    ],
    "travel_checks": [
      {"check_name": "missing_prices", "passed": true, "detail": "Price info present"},
      {"check_name": "missing_durations", "passed": true, "detail": "Duration info present"}
    ],
    "feedback": "Good answer with specific pricing and duration details.",
    "strengths": ["Includes pricing", "Mentions duration", "Has booking link"],
    "weaknesses": ["Could list more package options"],
    "improved_answer": "An improved version of the answer..."
  }
}
```

## Integration with Existing Chatbot

Add this to your existing Rayna chatbot backend to auto-evaluate responses:

```python
import httpx

async def evaluate_response(session_id, message_id, question, answer, context_used=None):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:3002/api/evaluations/",
            json={
                "session_id": session_id,
                "message_id": message_id,
                "user_question": question,
                "chatbot_answer": answer,
                "context_used": context_used or [],
                "expected_domain": "travel"
            }
        )
        return response.json()
```

# Rayna Evaluator

AI Response Evaluation System for the Rayna Tours Chatbot. Evaluates chatbot answers on travel-domain quality criteria and displays results in a dashboard.

## Architecture

```
┌──────────────┐     ┌──────────────────┐     ┌─────────────────┐
│ Rayna Tours  │────>│  Evaluator       │────>│  Evaluator      │
│ Chatbot      │     │  Backend (3002)  │     │  Frontend (3005)│
│ (port 3001)  │     │  FastAPI         │     │  Next.js        │
└──────────────┘     └──────────────────┘     └─────────────────┘
```

**Flow:** User Question -> Chatbot Answer -> Evaluator scores answer -> Dashboard shows results

## Quick Start

### 1. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux
pip install -e .
cp .env.example .env
uvicorn app.main:app --port 3002 --reload
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

- Backend API docs: http://localhost:3002/docs
- Frontend dashboard: http://localhost:3005

## Evaluator Modes

| Mode | Config | Description |
|------|--------|-------------|
| Mock | `EVALUATOR_MODE=mock` | Heuristic scoring, no API keys needed |
| LLM | `EVALUATOR_MODE=llm` | Real AI evaluation via OpenAI or Claude |

## Tech Stack

- **Backend**: FastAPI, Pydantic v2, httpx, structlog
- **Frontend**: Next.js 15, React 19, TypeScript, Tailwind CSS 4
- **Storage**: In-memory (designed for easy DB swap later)
- **LLM**: OpenAI GPT-4o or Claude (configurable)

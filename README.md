# ⚡ Email Triage Agent System

An AI-powered agent that intelligently **prioritizes**, **categorizes**, and **routes** incoming emails using contextual understanding. It learns from user feedback over time.

## Features

- 🤖 **AI Triage** — classifies every email by priority (urgent/high/normal/low), category (support/sales/finance/HR/spam…), and intent (question/complaint/request…)
- 🧭 **Auto-routing** — routes emails to the right team/action based on classification
- 🧠 **Contextual Memory** — stores past decisions; retrieves similar cases for few-shot learning
- ✏️ **Feedback Loop** — users can correct the agent; corrections are persisted and used to improve future decisions
- 📊 **Live Dashboard** — dark-mode web UI with inbox view, analytics, and memory panel
- 🔌 **LLM-agnostic** — works with mock (no API key needed), OpenAI GPT-4, or Google Gemini

## Project Structure

```
email_triage_system/
├── agent/
│   ├── classifier.py       # Email classification (mock & LLM)
│   ├── router.py           # Routing decision engine
│   ├── memory.py           # Contextual memory store
│   ├── tools.py            # Agent action tools
│   └── triage_agent.py     # Main orchestrator
├── api/
│   ├── main.py             # FastAPI app
│   └── routes.py           # REST endpoints
├── config/
│   └── settings.py         # Pydantic settings
├── dashboard/
│   ├── index.html          # Web dashboard
│   ├── style.css           # Dark-mode CSS
│   └── app.js              # Dashboard logic
├── data/
│   └── sample_emails.json  # 15 sample emails
├── email_processor/
│   ├── models.py           # Pydantic models
│   ├── parser.py           # Raw → Email
│   └── fetcher.py          # Mock / IMAP
├── learning/
│   ├── feedback_store.py   # Persist corrections
│   └── context_builder.py  # Few-shot prompt builder
├── tests/
│   ├── test_classifier.py
│   ├── test_router.py
│   └── test_agent.py
├── .env.example
├── requirements.txt
└── README.md
```

## Quick Start

### 1. Install dependencies

```bash
cd /home/dell/Documents/email_triage_system
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env — for demo mode, keep LLM_PROVIDER=mock
```

### 3. Start the API server

```bash
uvicorn api.main:app --reload --port 8000
```

### 4. Open the Dashboard

Open `dashboard/index.html` in your browser, or serve it:
```bash
cd dashboard && python -m http.server 3000
# → http://localhost:3000
```

Then click **Load Emails** in the sidebar.

### 5. Run Tests

```bash
python -m pytest tests/ -v
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/triage` | Triage a single email |
| `GET`  | `/api/v1/emails` | Fetch & triage all sample emails |
| `GET`  | `/api/v1/emails/{id}` | Get single result |
| `POST` | `/api/v1/feedback` | Submit user correction |
| `GET`  | `/api/v1/stats` | Dashboard statistics |
| `GET`  | `/api/v1/health` | Health check |

## Using a Real LLM

Set in `.env`:

```env
LLM_PROVIDER=openai          # or gemini
OPENAI_API_KEY=sk-...        # if using OpenAI
GEMINI_API_KEY=AIza...       # if using Gemini
```

## Triage Example

```bash
curl -X POST http://localhost:8000/api/v1/triage \
  -H "Content-Type: application/json" \
  -d '{
    "subject": "URGENT: Production server is down!",
    "sender": "ops@company.com",
    "body": "All endpoints are returning 503. Customers cannot access the platform."
  }'
```

Response:
```json
{
  "priority": "urgent",
  "category": "support",
  "intent": "info",
  "routing_action": "escalate",
  "assigned_to": "support-lead",
  "reasoning": "Priority 'urgent' detected from keywords: ['down', 'urgent']..."
}
```

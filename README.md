# Support Ticket Triage Agent

Small production-style AI “agent” that helps triage free-text support tickets.

Given a ticket description (e.g., _“Checkout keeps failing with error 500 on mobile”_), the service:

1. **Understands the ticket**
   - Uses an LLM (or rule-based mock) to extract:
     - `summary` (1–2 line summary)
     - `category` (Billing, Login, Performance, Bug, Question/How-To, Account)
     - `severity` (Low, Medium, High, Critical)

2. **Uses tools / knowledge base**
   - Searches a small JSON knowledge base (`kb/knowledge_base.json`) for related known issues.
   - Returns the top 1–3 related issues with a simple keyword-based scoring.

3. **Proposes a next action**
   - Classifies the ticket as `known_issue` vs `new_issue`.
   - Suggests a next step, e.g.:
     - “Attach this KB article and respond to the user”
     - “Escalate to backend team”
     - “Ask customer for more logs / screenshots”

4. **Exposes an HTTP service**
   - `POST /triage`
   - Body: `{ "description": "free text of the ticket" }`
   - Response: structured JSON with summary, category, severity, known_issue, related_issues, next_action.

---

## Tech Stack

- **Language:** Python 3.11
- **Framework:** Flask
- **LLM Client:** OpenAI (with a mock fallback)
- **Data:** JSON knowledge base
- **Containerization:** Docker
- **Testing:** pytest

---

## Project Structure

```text
Support-Ticket-Triage-Agent/
 ├── app/
 │    ├── __init__.py        # Flask app factory
 │    ├── main.py            # Entry point (python -m app.main)
 │    ├── routes.py          # HTTP routes (POST /triage)
 │    ├── agent.py           # Orchestration / decision logic
 │    ├── kb_search.py       # Knowledge base search tool
 │    └── llm_client.py      # LLM wrapper (OpenAI + mock fallback)
 ├── kb/
 │    └── knowledge_base.json  # 10+ mock KB entries
 ├── tests/
 │    ├── __init__.py
 │    └── test_basic.py      # Basic + edge-case tests
 ├── .env                    # Local env vars (not committed)
 ├── Dockerfile
 ├── requirements.txt
 └── README.md
```

Environment Variables

Loaded via python-dotenv from .env in the project root.

```
# .env (example)
USE_MOCK_LLM=true             # if true, use rule-based mock instead of OpenAI
OPENAI_API_KEY=               # your OpenAI key (if using real LLM)
OPENAI_MODEL=gpt-4o-mini      # optional, default: gpt-4o-mini
```

For the assignment and tests, USE_MOCK_LLM=true keeps everything self-contained.

To use a real LLM, set USE_MOCK_LLM=false and provide a valid OPENAI_API_KEY.

Running Locally (without Docker)
```
1. Create & activate a virtual environment
python -m venv .venv
# Windows
.\.venv\Scripts\Activate.ps1
# macOS/Linux
source .venv/bin/activate

2. Install dependencies
pip install -r requirements.txt

3. Set environment variables

Create a .env file:

USE_MOCK_LLM=true
OPENAI_MODEL=gpt-4o-mini
OPENAI_API_KEY=

4. Start the service
python -m app.main
```

Service will be available at: http://localhost:8000

```
Example Request
curl -X POST http://localhost:8000/triage \
  -H "Content-Type: application/json" \
  -d '{"description": "Checkout keeps failing with error 500 on mobile."}'
```


Example response (mocked):
```
{
  "summary": "Checkout keeps failing with error 500 on mobile.",
  "category": "Bug",
  "severity": "High",
  "known_issue": true,
  "related_issues": [
    {
      "id": "KB-001",
      "title": "Checkout error 500 on mobile",
      "category": "Bug",
      "recommended_action": "Escalate to payments/backend team and link to incident INC-2023-09-10.",
      "match_score": 7
    }
  ],
  "next_action": "Attach KB article KB-001 - 'Checkout error 500 on mobile' to the ticket and respond to the user with the recommended action."
}
```

Running Tests
```
pytest
# or explicitly:
python -m pytest
```

Tests cover:

Basic request/response shape for /triage.

Missing/empty description (400 error).

Very long description still producing a valid response.

Running with Docker
```
Build image
docker build -t support-triage-agent .
```

Run container
```
docker run -p 8000:8000 --env-file .env support-triage-agent
```

The API will be available at: http://localhost:8000/triage.

Agent Design

LLM / Classification (llm_client.py)
```
classify_ticket(description):

If USE_MOCK_LLM=true or no API key is set:

Uses a small rule-based classifier to infer category and severity from keywords.

If OpenAI is configured:

Calls chat.completions.create with a prompt asking for JSON:

summary (1–2 line summary)

category (Billing, Login, Performance, Bug, Question/How-To, Account)

severity (Low, Medium, High, Critical)

Falls back to mock classification if JSON parsing fails.
```
Knowledge Base Search (kb_search.py)
```
Loads kb/knowledge_base.json once and caches it.

search_kb(query):

Scores each entry based on symptom and title keyword overlap with the ticket description.

Returns the top 1–3 matches, each with match_score.
```
Orchestration (agent.py)
```
Calls classify_ticket(description) → summary, category, severity.

Calls search_kb(description) → related_issues with match_score.

Heuristic:

If top match_score >= 4 → known_issue = true

Otherwise → known_issue = false

_decide_next_action(...):

If known_issue == true → attach top KB article and use its recommended action.

Else:

Map category to owner team (billing, backend, infra, auth, support).

Use severity to decide between escalation / ask for more info / simple reply.
```
HTTP Layer (routes.py)
```
POST /triage:

Validates presence of "description" (400 if missing/empty).

Calls triage_ticket(description) and returns JSON.
```
Production Considerations

If this agent were to be deployed in a real system:

Deployment & Scaling
```
Containerized with Docker (this repo includes a Dockerfile).

Could be deployed on:

AWS ECS / Fargate, EKS, or Elastic Beanstalk.

GCP Cloud Run or Kubernetes.
```
Scaling model:
```
Horizontal scaling of containers behind a load balancer.

Auto-scaling based on CPU, memory, or request rate.

Web Server

For true production, run with Gunicorn + gevent/uvicorn instead of Flask dev server, e.g.:

gunicorn "app.main:app" --bind 0.0.0.0:8000 --workers 3
```
Logging & Monitoring
```
Structured JSON logs for each request/response (including latency, status, error messages).

Centralized logging (e.g., CloudWatch, ELK, Datadog).

Basic metrics:

Number of triage requests

LLM call count + latency

Known vs new issue ratios

Error rate from LLM provider
```
Configuration & Secrets
```
All sensitive values (API keys, DB URLs, etc.) must come from:

Environment variables, or

A secrets manager (AWS Secrets Manager, GCP Secret Manager, etc.).

.env is only for local development and should not be committed.

Latency, Cost, and Rate Limiting
```
Latency:
```
LLM calls are the largest contributor.

Strategies:

Use a smaller/faster model for classification.

Cache frequent ticket patterns and responses.

Cost:

Track token usage per request.

Consider:

Mock or lightweight classifier for low-severity or obvious tickets.

Only call the LLM when the rule-based classifier is uncertain.
```
Rate limiting:
```
This project includes a simple global rate limiter using Flask-Limiter to prevent abuse and protect upstream LLM calls.

Location: app/__init__.py
Configuration:

Limit: 60 requests per minute per client IP

Storage: In-memory (suitable for single-instance deployment)

Expands easily: Can be switched to Redis/memcached in production
```
```
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["60 per minute"],
    storage_uri="memory://",
)
limiter.init_app(app)
```
Reliability
```
Add retry with backoff around LLM calls (e.g., network timeouts, 5xx errors).

Define a clear fallback path:

If LLM fails, log the error and fall back to rule-based classification.

Always return a sensible triage result (never 500 for user-facing errors unless absolutely necessary).
```
Trade-offs / Time Constraints
```
LLM classification can be mocked for this assignment to keep the project runnable without credentials.

KB search uses simple keyword scoring instead of a full semantic vector search or embedding-based index.

No database is used; the KB is file-based JSON for simplicity.

Frontend is intentionally omitted (API-only), but a simple HTML form could easily be added later.
```
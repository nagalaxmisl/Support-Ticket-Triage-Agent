import json
import os
from typing import Dict

try:
    from openai import OpenAI  # type: ignore
except ImportError:  # openai might not be installed yet
    OpenAI = None  # type: ignore


OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
USE_MOCK_LLM = os.getenv("USE_MOCK_LLM", "false").lower() == "true"


def _mock_classification(description: str) -> Dict[str, str]:
    """
    Simple rule-based fallback when no LLM is configured.
    This keeps the app runnable without an API key.
    """
    text = description.lower()

    if "500" in text or "error" in text or "crash" in text:
        category = "Bug"
        severity = "High"
    elif "slow" in text or "timeout" in text:
        category = "Performance"
        severity = "Medium"
    elif "card" in text or "payment" in text or "billing" in text:
        category = "Billing"
        severity = "High"
    elif "login" in text or "password" in text or "2fa" in text or "otp" in text:
        category = "Login"
        severity = "Medium"
    elif "how do i" in text or "how to" in text or "help me" in text:
        category = "Question/How-To"
        severity = "Low"
    else:
        category = "Question/How-To"
        severity = "Low"

    summary = description[:120] + ("..." if len(description) > 120 else "")

    return {
        "summary": summary,
        "category": category,
        "severity": severity,
    }


def classify_ticket(description: str) -> Dict[str, str]:
    """
    Use an LLM (or mock) to classify the ticket:
    returns a dict with: summary, category, severity.
    """
    # If no API key or explicit mock, use rule-based classification
    if USE_MOCK_LLM or not OPENAI_API_KEY or OpenAI is None:
        return _mock_classification(description)

    client = OpenAI(api_key=OPENAI_API_KEY)

    prompt = f"""
You are a support ticket triage assistant.

Given the following ticket description, extract:
1. summary: 1–2 line concise summary
2. category: one of [Billing, Login, Performance, Bug, Question/How-To, Account]
3. severity: one of [Low, Medium, High, Critical]

Return ONLY valid JSON with keys: summary, category, severity.

Ticket description:
\"\"\"{description}\"\"\"
"""

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": "You strictly output JSON only."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )

    raw = response.choices[0].message.content or "{}"

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        # Fallback: still try to be useful
        data = _mock_classification(description)

    # Ensure keys exist
    return {
        "summary": data.get("summary") or _mock_classification(description)["summary"],
        "category": data.get("category") or "Question/How-To",
        "severity": data.get("severity") or "Low",
    }

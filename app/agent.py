# app/agent.py

from typing import Dict, List, Any

from .llm_client import classify_ticket
from .kb_search import search_kb


def _decide_next_action(
    category: str,
    severity: str,
    known_issue: bool,
    related_issues: List[Dict[str, Any]],
) -> str:
    """
    Decide the next action based on classification, KB hits, and severity.
    """
    if known_issue and related_issues:
        top = related_issues[0]
        return (
            f"Attach KB article {top['id']} - '{top['title']}' to the ticket and "
            f"respond to the user with the recommended action."
        )

    # Map category to owning team for escalation
    owner_map = {
        "Billing": "billing/payments team",
        "Bug": "backend engineering team",
        "Performance": "infrastructure/ops team",
        "Login": "authentication team",
        "Account": "account management team",
        "Question/How-To": "support team",
    }
    owner = owner_map.get(category, "support team")

    sev = severity.lower()

    if sev in ("critical", "high"):
        return (
            f"Escalate to the {owner} with full ticket context and any relevant logs or screenshots."
        )
    elif sev == "medium":
        return (
            "Ask the customer for more details (steps to reproduce, screenshots, timestamps) "
            f"and then route to the {owner} if the issue is reproducible."
        )
    else:  # low
        if category == "Question/How-To":
            return (
                "Reply to the user with a helpful explanation and, if available, link to the relevant documentation."
            )
        return (
            "Acknowledge the issue, gather more details if necessary, and monitor for similar tickets."
        )


def triage_ticket(description: str) -> Dict[str, Any]:
    """
    Orchestrate the ticket triage process.

    1. Use LLM (or rule-based mock) to classify the ticket.
    2. Search the knowledge base for related issues.
    3. Decide if this is likely a known or new issue.
    4. Propose a suggested next action.
    """
    # 1) Classification
    cls = classify_ticket(description)
    summary = cls["summary"]
    category = cls["category"]
    severity = cls["severity"]

    # 2) KB search
    kb_results = search_kb(description)

    # 3) Determine if it's a "known issue"
    # Simple heuristic: if top match has score >= 4, treat as known
    top_score = kb_results[0]["match_score"] if kb_results else 0
    known_issue = top_score >= 4

    # Keep only selected fields from KB results for the response
    related_issues = [
        {
            "id": issue["id"],
            "title": issue["title"],
            "category": issue["category"],
            "recommended_action": issue["recommended_action"],
            "match_score": issue["match_score"],
        }
        for issue in kb_results
    ]

    # 4) Decide next action
    next_action = _decide_next_action(category, severity, known_issue, related_issues)

    return {
        "summary": summary,
        "category": category,
        "severity": severity,
        "known_issue": known_issue,
        "related_issues": related_issues,
        "next_action": next_action,
    }

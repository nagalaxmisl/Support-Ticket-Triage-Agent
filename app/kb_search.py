import json
from pathlib import Path
from typing import Dict, List, Any

_KB_CACHE: List[Dict[str, Any]] | None = None


def _kb_path() -> Path:
    """Return the path to the knowledge base JSON file."""
    # .../support-ticket-triage-agent/app/kb_search.py
    # go up one level -> project root, then into kb/
    return Path(__file__).resolve().parents[1] / "kb" / "knowledge_base.json"


def load_kb() -> List[Dict[str, Any]]:
    """
    Load the knowledge base from disk (cached after first load).
    """
    global _KB_CACHE
    if _KB_CACHE is None:
        path = _kb_path()
        with path.open("r", encoding="utf-8") as f:
            _KB_CACHE = json.load(f)
    return _KB_CACHE


def _score_entry(entry: Dict[str, Any], query: str) -> int:
    """
    Very simple keyword-based scoring between the query and a KB entry.
    Higher score = better match.
    """
    q = query.lower()
    tokens = q.split()
    score = 0

    # Match against symptoms
    for symptom in entry.get("symptoms", []):
        s = symptom.lower()
        # direct containment
        if s in q or any(tok in s for tok in tokens):
            score += 2

    # Light bonus if any query token appears in the title
    title = entry.get("title", "").lower()
    if title and any(tok in title for tok in tokens):
        score += 1

    return score


def search_kb(query: str, limit: int = 3) -> List[Dict[str, Any]]:
    """
    Search the KB for entries related to the query.
    Returns up to `limit` entries, each with an added `match_score`.
    """
    kb = load_kb()
    scored: List[tuple[int, Dict[str, Any]]] = []

    for entry in kb:
        s = _score_entry(entry, query)
        if s > 0:
            scored.append((s, entry))

    scored.sort(key=lambda x: x[0], reverse=True)

    results: List[Dict[str, Any]] = []
    for score, entry in scored[:limit]:
        e = dict(entry)  # shallow copy
        e["match_score"] = score
        results.append(e)

    return results

"""Transparent heuristic response scoring. These scores are not factuality benchmarks."""

from __future__ import annotations

import re
from collections.abc import Mapping

DIMENSIONS = ("Clarity", "Relevance", "Structure", "Instruction adherence")


def _clamp(value: float) -> int:
    return max(0, min(100, round(value)))


def evaluate_response(question: str, prompt: str, response: str, technique: str) -> dict[str, int | float]:
    """Score observable response features with deterministic, inspectable rules."""
    if not all(isinstance(value, str) for value in (question, prompt, response, technique)):
        raise ValueError("Question, prompt, response, and technique must be strings.")
    text = response.strip()
    words = re.findall(r"\b\w+\b", text)
    lower = text.lower()
    clarity = _clamp(35 + min(len(words), 120) * 0.35 + (12 if len(words) >= 8 else 0)
                     - (12 if len(re.findall(r"[.!?]", text)) == 0 and words else 0))

    question_terms = {w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", question)}
    response_terms = set(w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", text))
    overlap = len(question_terms & response_terms) / max(1, len(question_terms))
    relevance = _clamp(45 + overlap * 55)

    markers = sum(bool(re.search(p, text, re.I | re.M)) for p in (
        r"^\s*#{1,6}\s", r"^\s*[-*•]\s", r"^\s*\d+[.)]\s", r"\n\s*\n", r"\{.*\}", r"\[[^\]]+\]"
    ))
    structure = _clamp(35 + markers * 13 + (8 if technique == "Structured output" and text.startswith("{") else 0))

    adherence = 40
    if text:
        adherence += 25
    if len(words) >= 8:
        adherence += 15
    if technique == "Structured output":
        import json
        try:
            parsed = json.loads(text)
            if isinstance(parsed, Mapping) and all(k in parsed for k in ("answer", "key_points", "caveats")):
                adherence += 20
            else:
                adherence += 5
        except (json.JSONDecodeError, TypeError):
            adherence -= 10
    elif technique == "Stepwise structured":
        if sum(label in lower for label in ("result", "approach", "check", "caveat")) >= 2:
            adherence += 20
    elif technique == "Role-based" and any(s in lower for s in ("student", "undergraduate", "in other words")):
        adherence += 10
    elif technique == "Few-shot" and len(words) >= 8:
        adherence += 10

    scores = {
        "Clarity": clarity,
        "Relevance": relevance,
        "Structure": structure,
        "Instruction adherence": _clamp(adherence),
    }
    scores["Overall"] = round(sum(scores.values()) / len(DIMENSIONS), 1)
    return scores


def compare_results(results: list[dict]) -> dict[str, str | float] | None:
    """Return the highest heuristic-scoring technique, if any scores are available."""
    scored = [r for r in results if isinstance(r.get("scores"), Mapping) and r["scores"].get("Overall") is not None]
    if not scored:
        return None
    winner = max(scored, key=lambda r: r["scores"]["Overall"])
    return {"technique": winner["technique"], "score": float(winner["scores"]["Overall"])}

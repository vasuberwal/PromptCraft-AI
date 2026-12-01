"""JSON-backed experiment history and CSV export helpers."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

DEFAULT_HISTORY_PATH = Path(__file__).resolve().parent.parent / "data" / "experiments.json"


def load_history(path: str | Path = DEFAULT_HISTORY_PATH) -> list[dict]:
    target = Path(path)
    if not target.exists():
        return []
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def save_experiment(question: str, results: list[dict], path: str | Path = DEFAULT_HISTORY_PATH) -> dict:
    """Append one completed run atomically enough for a single-user local demo."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    experiment = {
        "id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"),
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "question": question,
        "techniques": [r["technique"] for r in results],
        "results": results,
    }
    existing = load_history(target)
    existing.append(experiment)
    temp = target.with_suffix(target.suffix + ".tmp")
    temp.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(target)
    return experiment


def history_dataframe(experiments: list[dict]) -> pd.DataFrame:
    """Flatten experiment results into rows suitable for dashboard and CSV."""
    rows = []
    for experiment in experiments:
        for result in experiment.get("results", []):
            scores = result.get("scores") or {}
            rows.append({
                "timestamp": experiment.get("timestamp"),
                "question": experiment.get("question"),
                "technique": result.get("technique"),
                "response_time_seconds": result.get("elapsed_seconds"),
                "demo_mode": result.get("is_demo", False),
                **{dimension.lower().replace(" ", "_"): scores.get(dimension) for dimension in
                   ("Clarity", "Relevance", "Structure", "Instruction adherence", "Overall")},
                "response": result.get("response", ""),
                "prompt": result.get("prompt", ""),
            })
    return pd.DataFrame(rows)

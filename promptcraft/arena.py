"""PromptCraft Arena benchmark data, repeat runs, blind ratings, and summaries."""

from __future__ import annotations

import json
import secrets
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ARENA_DIR = Path(__file__).resolve().parent.parent / "data"
EXPERIMENTS_PATH = ARENA_DIR / "arena_experiments.json"
EVALUATIONS_PATH = ARENA_DIR / "arena_evaluations.json"
RATING_DIMENSIONS = ("Clarity", "Relevance", "Completeness", "Instruction adherence")
LABELS = ("A", "B", "C", "D", "E")

BENCHMARK_QUESTIONS: list[dict[str, str]] = [
    {"id": "academic_01", "category": "Academic", "question": "Explain how urban heat islands form and describe two effects on city residents."},
    {"id": "academic_02", "category": "Academic", "question": "Compare primary and secondary sources in historical research, with one example of each."},
    {"id": "academic_03", "category": "Academic", "question": "What is the role of peer review in academic publishing, and what are two of its limitations?"},
    {"id": "programming_01", "category": "Programming", "question": "Write a Python function that returns the first repeated character in a string, or None if there is none. Explain its time complexity."},
    {"id": "programming_02", "category": "Programming", "question": "Explain the difference between a Python list and tuple, and show a short example of when to use each."},
    {"id": "programming_03", "category": "Programming", "question": "Given a list of integers, describe an efficient way to find two values that add up to a target. Include Python code and complexity."},
    {"id": "reasoning_01", "category": "Reasoning", "question": "A library is open 6 days each week. It closes for 2 weeks each year. How many days is it open in a year? State any assumption you make."},
    {"id": "reasoning_02", "category": "Reasoning", "question": "A train leaves at 9:15 and travels for 2 hours 40 minutes. It stops for 15 minutes before continuing for 50 minutes. When does it arrive? Show a concise check."},
    {"id": "summary_01", "category": "Summarization", "question": "Summarize the following in three bullet points: Renewable energy comes from sources replenished naturally, such as sunlight, wind, and flowing water. These sources generally produce fewer greenhouse gas emissions during operation than fossil fuels. Their availability can vary by weather and location, so energy storage and transmission infrastructure can help balance supply and demand."},
    {"id": "summary_02", "category": "Summarization", "question": "Summarize this passage in one sentence, preserving the main claim and limitation: Online learning can increase access to education for students who live far from campuses or need flexible schedules. However, its effectiveness depends on reliable internet access, course design, and opportunities for interaction with instructors and peers."},
]


def _read_json(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def load_arena_experiments(path: Path = EXPERIMENTS_PATH) -> list[dict]:
    return _read_json(path)


def load_human_evaluations(path: Path = EVALUATIONS_PATH) -> list[dict]:
    return _read_json(path)


def save_arena_run(question: dict[str, str], results: list[dict], *, blind_groups: list[dict] | None = None,
                   path: Path = EXPERIMENTS_PATH) -> dict:
    """Persist the generated run records, including explicit demo/live provenance."""
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    run = {
        "run_id": uuid.uuid4().hex,
        "timestamp": timestamp,
        "question_id": question["id"],
        "category": question["category"],
        "question": question["question"],
        "is_demo": any(bool(item.get("is_demo")) for item in results),
        "results": results,
        "blind_groups": blind_groups or [],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    records = _read_json(path)
    records.append(run)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)
    return run


def create_blind_group(question_id: str, repetition: int, results: list[dict]) -> dict:
    """Create A–E aliases without showing technique names in the rating view."""
    if len(results) != len(LABELS):
        raise ValueError("Blind evaluation requires exactly five technique responses.")
    shuffled = list(LABELS)
    secrets.SystemRandom().shuffle(shuffled)
    mapping = {}
    for label, result in zip(shuffled, results):
        mapping[label] = result["result_id"]
    return {"question_id": question_id, "repetition": repetition, "mapping": mapping}


def save_human_evaluation(group: dict, ratings: dict[str, dict[str, int]], *, path: Path = EVALUATIONS_PATH) -> dict:
    """Save blinded labels and human ratings separately from generated experiments."""
    if set(ratings) != set(LABELS):
        raise ValueError("Rate all five anonymous responses before submitting.")
    normalized: dict[str, dict[str, int]] = {}
    for label in LABELS:
        if set(ratings[label]) != set(RATING_DIMENSIONS):
            raise ValueError(f"{label}: all rating dimensions are required.")
        values = {dimension: int(ratings[label][dimension]) for dimension in RATING_DIMENSIONS}
        if any(value < 1 or value > 5 for value in values.values()):
            raise ValueError("Human ratings must be between 1 and 5.")
        normalized[label] = values
    record = {
        "evaluation_id": uuid.uuid4().hex,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "run_id": group.get("run_id"),
        "question_id": group["question_id"],
        "repetition": group["repetition"],
        "mapping": group["mapping"],
        "ratings": normalized,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    records = _read_json(path)
    records.append(record)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)
    return record


def evaluated_rows(experiments: list[dict], evaluations: list[dict]) -> list[dict]:
    """Join only real generated responses to explicitly submitted human ratings."""
    results_by_id: dict[str, dict] = {}
    run_by_id: dict[str, dict] = {}
    for run in experiments:
        for result in run.get("results", []):
            result_id = result.get("result_id")
            if result_id:
                results_by_id[result_id] = result
                run_by_id[result_id] = run
    rows = []
    for evaluation in evaluations:
        for label, result_id in evaluation.get("mapping", {}).items():
            result = results_by_id.get(result_id)
            run = run_by_id.get(result_id)
            if not result or not run or run.get("is_demo") or result.get("is_demo"):
                continue
            rating = evaluation.get("ratings", {}).get(label, {})
            if not all(d in rating for d in RATING_DIMENSIONS):
                continue
            row = {
                "technique": result.get("technique"), "category": run.get("category"),
                "question_id": run.get("question_id"), "question": run.get("question"),
                "repetition": result.get("repetition"), "timestamp": run.get("timestamp"),
                "result_id": result_id, "run_id": run.get("run_id"),
            }
            row.update({d.lower().replace(" ", "_"): rating[d] for d in RATING_DIMENSIONS})
            row["human_overall"] = round(sum(rating[d] for d in RATING_DIMENSIONS) / len(RATING_DIMENSIONS), 2)
            rows.append(row)
    return rows


def research_summary(experiments: list[dict], evaluations: list[dict]) -> dict[str, Any]:
    """Build leaderboard and charts only from genuine runs with human evaluation."""
    rows = evaluated_rows(experiments, evaluations)
    if not rows:
        return {"rows": rows, "overall": [], "by_category": [], "variation": [], "best_by_task": [],
                "completed_experiments": 0, "evaluated_responses": 0}
    dimensions = [d.lower().replace(" ", "_") for d in RATING_DIMENSIONS]
    def average_rows(group_rows: list[dict], keys: tuple[str, ...]) -> list[dict]:
        groups: dict[tuple, list[dict]] = defaultdict(list)
        for row in group_rows:
            groups[tuple(row[key] for key in keys)].append(row)
        output = []
        for group_key, members in groups.items():
            record = dict(zip(keys, group_key))
            for dimension in [*dimensions, "human_overall"]:
                record[dimension] = sum(member[dimension] for member in members) / len(members)
            output.append(record)
        return output

    overall = sorted(average_rows(rows, ("technique",)), key=lambda r: r["human_overall"], reverse=True)
    by_category = sorted(average_rows(rows, ("category", "technique")),
                         key=lambda r: (r["category"], -r["human_overall"]))
    variation_groups: dict[tuple[str, str], list[float]] = defaultdict(list)
    for row in rows:
        variation_groups[(row["technique"], row["question_id"])].append(row["human_overall"])
    variation = []
    for (technique, question_id), values in variation_groups.items():
        mean = sum(values) / len(values)
        std = (sum((value - mean) ** 2 for value in values) / (len(values) - 1)) ** 0.5 if len(values) > 1 else 0.0
        variation.append({"technique": technique, "question_id": question_id, "mean": mean, "std": std, "count": len(values)})
    task_means = average_rows(rows, ("question_id", "category", "question", "technique"))
    task_groups: dict[str, list[dict]] = defaultdict(list)
    for row in task_means:
        task_groups[row["question_id"]].append(row)
    best_by_question = []
    for question_rows in task_groups.values():
        highest = max(row["human_overall"] for row in question_rows)
        best_by_question.extend(row for row in question_rows if abs(row["human_overall"] - highest) < 1e-9)
    return {
        "rows": rows,
        "overall": overall,
        "by_category": by_category,
        "variation": variation,
        "best_by_task": best_by_question,
        "completed_experiments": len({r["run_id"] for r in rows}),
        "evaluated_responses": len(rows),
    }


def experiments_dataframe(experiments: list[dict]) -> pd.DataFrame:
    rows = []
    for run in experiments:
        for result in run.get("results", []):
            rows.append({
                "run_id": run.get("run_id"), "timestamp": run.get("timestamp"),
                "question_id": run.get("question_id"), "category": run.get("category"),
                "question": run.get("question"), "is_demo": run.get("is_demo"),
                "result_id": result.get("result_id"), "repetition": result.get("repetition"),
                "technique": result.get("technique"), "prompt": result.get("prompt"),
                "response": result.get("response"), "model": result.get("model"),
                "elapsed_seconds": result.get("elapsed_seconds"),
                "token_usage": json.dumps(result.get("token_usage"), ensure_ascii=False) if result.get("token_usage") is not None else None,
            })
    return pd.DataFrame(rows)


def evaluations_dataframe(evaluations: list[dict], experiments: list[dict]) -> pd.DataFrame:
    """Export unblinded technique-to-rating associations after evaluations exist."""
    return pd.DataFrame(evaluated_rows(experiments, evaluations))


def full_benchmark_summary(experiments: list[dict], evaluations: list[dict]) -> dict[str, Any]:
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope_note": "Rankings are specific to these recorded benchmark questions, model configuration, and human evaluation method. Demo runs are excluded; these results do not establish general scientific conclusions.",
        "experiments": experiments,
        "human_evaluations": evaluations,
        "research_summary": research_summary(experiments, evaluations),
    }

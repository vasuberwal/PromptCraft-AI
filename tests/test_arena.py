"""Tests for PromptCraft Arena's experiment, blind-rating, and research logic."""

import json

import pytest

from promptcraft.arena import (
    BENCHMARK_QUESTIONS, LABELS, RATING_DIMENSIONS, create_blind_group,
    evaluated_rows, evaluations_dataframe, experiments_dataframe, full_benchmark_summary, research_summary,
    save_arena_run, save_human_evaluation,
)
from promptcraft.prompt_techniques import TECHNIQUES


def _real_run(question=BENCHMARK_QUESTIONS[0], ratings_by_label=None, *, repetitions=2):
    results = []
    for repetition in range(1, repetitions + 1):
        for technique in TECHNIQUES:
            results.append({"result_id": f"{question['id']}-{repetition}-{technique}",
                            "repetition": repetition, "technique": technique,
                            "prompt": "rendered prompt", "response": "real model answer",
                            "model": "test-model", "elapsed_seconds": 0.4,
                            "token_usage": {"total_tokens": 42}, "is_demo": False})
    groups = []
    for repetition in range(1, repetitions + 1):
        group_results = [r for r in results if r["repetition"] == repetition]
        group = create_blind_group(question["id"], repetition, group_results)
        groups.append(group)
    run = save_arena_run(question, results, blind_groups=groups,
                         path=_real_run.path)
    return run, groups


@pytest.fixture
def temp_paths(tmp_path):
    _real_run.path = tmp_path / "arena.json"
    return tmp_path


def test_benchmark_catalog_has_ten_questions_across_four_categories():
    assert len(BENCHMARK_QUESTIONS) == 10
    assert {q["category"] for q in BENCHMARK_QUESTIONS} == {"Academic", "Programming", "Reasoning", "Summarization"}


def test_repeated_run_records_prompt_model_timing_and_available_usage(temp_paths):
    run, _ = _real_run(repetitions=3)
    assert len(run["results"]) == 15
    assert {r["repetition"] for r in run["results"]} == {1, 2, 3}
    assert all(r["prompt"] and r["model"] == "test-model" and r["elapsed_seconds"] == .4 for r in run["results"])
    assert all(r["token_usage"]["total_tokens"] == 42 for r in run["results"])


def test_blind_mapping_has_five_unique_anonymous_labels(temp_paths):
    run, groups = _real_run(repetitions=1)
    group = groups[0]
    assert set(group["mapping"]) == set(LABELS)
    assert len(set(group["mapping"].values())) == 5
    assert all("technique" not in group for _ in [0])


def test_evaluation_saved_separately_and_research_summary_uses_human_scores(temp_paths):
    run, groups = _real_run(repetitions=2)
    evaluations_path = temp_paths / "ratings.json"
    evaluations = []
    for group in groups:
        group["run_id"] = run["run_id"]
        ratings = {label: {dimension: 5 for dimension in RATING_DIMENSIONS} for label in LABELS}
        evaluations.append(save_human_evaluation(group, ratings, path=evaluations_path))
    experiments = json.loads(_real_run.path.read_text())
    summary = research_summary(experiments, evaluations)
    assert summary["completed_experiments"] == 1
    assert summary["evaluated_responses"] == 10
    assert all(row["human_overall"] == 5 for row in summary["rows"])
    assert len(summary["best_by_task"]) == 5  # all techniques tie; report every co-leader
    assert len(summary["variation"]) == 5
    assert all(row["std"] == 0 for row in summary["variation"])
    evaluation_csv = evaluations_dataframe(evaluations, experiments).to_csv(index=False)
    assert "technique" in evaluation_csv and "instruction_adherence" in evaluation_csv
    assert "Few-shot" in evaluation_csv
    summary_json = json.dumps(full_benchmark_summary(experiments, evaluations))
    assert '"scope_note"' in summary_json and '"human_evaluations"' in summary_json


def test_demo_experiments_are_excluded_from_research():
    demo_run = {"run_id": "demo", "question_id": "academic_01", "category": "Academic", "question": "q", "is_demo": True,
                "results": [{"result_id": "demo-result", "technique": "Zero-shot", "repetition": 1, "is_demo": True}]}
    evaluation = {"run_id": "demo", "question_id": "academic_01", "repetition": 1,
                  "mapping": {"A": "demo-result"}, "ratings": {"A": {d: 5 for d in RATING_DIMENSIONS}}}
    assert evaluated_rows([demo_run], [evaluation]) == []
    assert research_summary([demo_run], [evaluation])["overall"] == []


def test_incomplete_and_out_of_range_ratings_are_rejected(temp_paths):
    _, groups = _real_run(repetitions=1)
    group = groups[0]
    with pytest.raises(ValueError):
        save_human_evaluation(group, {"A": {}}, path=temp_paths / "ratings.json")
    invalid = {label: {dimension: 4 for dimension in RATING_DIMENSIONS} for label in LABELS}
    invalid["A"]["Clarity"] = 6
    with pytest.raises(ValueError):
        save_human_evaluation(group, invalid, path=temp_paths / "ratings.json")


def test_experiment_csv_frame_includes_usage_and_demo_provenance(temp_paths):
    run, _ = _real_run(repetitions=1)
    frame = experiments_dataframe([run])
    assert len(frame) == 5
    assert frame.iloc[0]["token_usage"] == '{"total_tokens": 42}'
    assert not bool(frame.iloc[0]["is_demo"])
    csv = frame.to_csv(index=False)
    assert "prompt" in csv and "response" in csv and "total_tokens" in csv


def test_live_llm_metadata_is_captured_only_when_provider_returns_it(monkeypatch):
    from promptcraft import llm_service

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"model": "provider-model", "choices": [{"message": {"content": "Answer"}}],
                    "usage": {"prompt_tokens": 12, "completion_tokens": 8, "total_tokens": 20}}

    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder")
    monkeypatch.setattr(llm_service.requests, "post", lambda *args, **kwargs: FakeResponse())
    result = llm_service.generate_response("prompt", "question", "Zero-shot")
    assert result.model == "provider-model"
    assert result.token_usage == {"prompt_tokens": 12, "completion_tokens": 8, "total_tokens": 20}

    class NoUsage(FakeResponse):
        def json(self):
            return {"model": "provider-model", "choices": [{"message": {"content": "Answer"}}]}

    monkeypatch.setattr(llm_service.requests, "post", lambda *args, **kwargs: NoUsage())
    result = llm_service.generate_response("prompt", "question", "Zero-shot")
    assert result.token_usage is None


def test_cloud_secrets_supply_model_configuration_and_environment_overrides(monkeypatch):
    from promptcraft import llm_service

    for name in ("OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL"):
        monkeypatch.delenv(name, raising=False)
    secrets = {
        "OPENAI_API_KEY": "cloud-secret-placeholder",
        "OPENAI_BASE_URL": "https://api.example.test/v1/",
        "OPENAI_MODEL": "cloud-model",
    }
    monkeypatch.setattr(llm_service, "_streamlit_secret", lambda name: secrets.get(name))
    assert llm_service.model_configuration() == (
        "cloud-secret-placeholder", "https://api.example.test/v1", "cloud-model"
    )
    monkeypatch.setenv("OPENAI_MODEL", "environment-model")
    assert llm_service.model_configuration()[2] == "environment-model"


def test_demo_mode_works_without_api_key(monkeypatch):
    from promptcraft.llm_service import generate_response

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr("promptcraft.llm_service._streamlit_secret", lambda _name: None)
    generated = generate_response("prompt", "question", "Zero-shot", demo_mode=True)
    assert generated.is_demo is True
    assert "NOT GENERATED BY AN AI MODEL" in generated.response
    assert generated.token_usage is None


def test_live_mode_without_api_key_fails_with_actionable_message(monkeypatch):
    from promptcraft import llm_service

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(llm_service, "_streamlit_secret", lambda _name: None)
    with pytest.raises(llm_service.LLMError, match="No API key found"):
        llm_service.generate_response("prompt", "question", "Zero-shot", demo_mode=False)


def test_llm_http_error_redacts_key_from_provider_error(monkeypatch):
    import requests
    from promptcraft import llm_service

    api_key = "test-secret-that-must-not-appear"
    monkeypatch.setenv("OPENAI_API_KEY", api_key)
    monkeypatch.setattr(llm_service, "_streamlit_secret", lambda _name: None)
    response = requests.Response()
    response.status_code = 401
    response._content = json.dumps({"error": {"message": f"Invalid key {api_key}"}}).encode()

    class Unauthorized:
        def raise_for_status(self):
            raise requests.HTTPError("unauthorized", response=response)

        def json(self):
            return response.json()

    monkeypatch.setattr(llm_service.requests, "post", lambda *args, **kwargs: Unauthorized())
    with pytest.raises(llm_service.LLMError) as error:
        llm_service.generate_response("prompt", "question", "Zero-shot")
    assert "HTTP 401" in str(error.value)
    assert api_key not in str(error.value)


def test_llm_timeout_and_malformed_response_are_displayable(monkeypatch):
    import requests
    from promptcraft import llm_service

    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder")
    monkeypatch.setattr(llm_service, "_streamlit_secret", lambda _name: None)
    monkeypatch.setattr(llm_service.requests, "post", lambda *args, **kwargs: (_ for _ in ()).throw(requests.Timeout()))
    with pytest.raises(llm_service.LLMError, match="timed out"):
        llm_service.generate_response("prompt", "question", "Zero-shot")

    class Malformed:
        def raise_for_status(self):
            return None

        def json(self):
            return {"unexpected": True}

    monkeypatch.setattr(llm_service.requests, "post", lambda *args, **kwargs: Malformed())
    with pytest.raises(llm_service.LLMError, match="invalid response payload"):
        llm_service.generate_response("prompt", "question", "Zero-shot")


def test_llm_rejects_empty_prompt_and_nonpositive_timeout(monkeypatch):
    from promptcraft.llm_service import LLMError, generate_response

    with pytest.raises(LLMError, match="prompt is empty"):
        generate_response("", "question", "Zero-shot", demo_mode=True)
    with pytest.raises(LLMError, match="timeout must be greater"):
        generate_response("prompt", "question", "Zero-shot", timeout=0)


def test_endpoint_label_hides_embedded_credentials_and_query(monkeypatch):
    from promptcraft.llm_service import safe_endpoint_label

    label = safe_endpoint_label("https://user:password@llm.example.test/v1?token=secret#fragment")
    assert label == "https://llm.example.test/v1"
    assert "password" not in label and "secret" not in label

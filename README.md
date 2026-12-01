# PromptCraft — Intelligent Prompt Engineering, Benchmarking and Evaluation Platform

PromptCraft is an educational Streamlit application for exploring how prompt engineering changes AI-generated responses. Its prompt engineering lab sends one question through selected prompt templates, shows the exact prompts and responses, and compares responses using transparent heuristics.

> **Scope note:** PromptCraft Arena is integrated in this project folder. Demo responses are clearly labeled and excluded from research rankings; real API results and human ratings are required to populate research comparisons.

## Project Overview

PromptCraft contains a prompt engineering lab with five reusable prompt techniques, configurable OpenAI-compatible chat-completions access, an explicitly labeled demo mode, experiment history, heuristic scoring, charts, and CSV export. PromptCraft Arena adds repeated benchmark runs and blind human evaluation in a separate page.

## Problem Statement

Prompt engineering is often taught as a collection of patterns without an easy way to compare their effects. PromptCraft provides a repeatable lab: hold the question constant, vary the prompt technique, and inspect outputs side by side. Arena extends this idea to a fixed benchmark and blind human assessment.

## Project Objectives

- Demonstrate five reusable prompt engineering techniques.
- Make prompts and model outputs inspectable and comparable.
- Provide simple, explainable response heuristics for classroom discussion.
- Preserve experiment history and support CSV and JSON exports where implemented.
- Support a clearly labeled offline demo when no API key is configured.
- Provide a repeatable benchmark and blind rating workflow through PromptCraft Arena.

## Prompting Techniques

| Technique | Description |
|---|---|
| Zero-shot | Gives an instruction and question without examples. |
| Few-shot | Includes examples that demonstrate a response pattern. |
| Role-based | Assigns an educational subject-matter role, audience and tone. |
| Structured output | Requests a JSON object with specified keys. |
| Stepwise prompting | Requests a concise result, approach summary, and check or caveat. It does not request hidden chain-of-thought. |

## Key Features in This Folder

- Five reusable prompt templates.
- Configurable OpenAI-compatible chat-completions endpoint.
- Labeled sample responses in demo mode; samples are not presented as live AI output.
- Clarity, relevance, structure and instruction-adherence heuristic scores (0–100).
- Comparison charts, experiment history, dashboard metrics, and CSV history export.
- Four built-in sample questions in the prompt lab.
- PromptCraft Arena with ten categorized benchmark questions, repeat runs, anonymous human evaluation, research dashboard, leaderboard, and exports.

Scores are text-pattern heuristics. They do not establish factual accuracy and are not scientific benchmark results.

## PromptCraft Arena

### Arena overview

PromptCraft Arena is available through the separate **PromptCraft Arena** page in the sidebar. It compares the five techniques on a fixed question set, stores repeated experiment records, presents anonymous responses for human scoring, and builds summaries only from live responses with submitted human ratings. Demo responses are excluded from research leaderboard calculations.

### Benchmark questions and categories

The Arena catalog contains **10 benchmark questions** across four categories:

| Category | Questions |
|---|---:|
| Academic | 3 |
| Programming | 3 |
| Reasoning | 2 |
| Summarization | 2 |
| **Total** | **10** |

The benchmark is fixed and small; it should not be treated as representative of all tasks or users.

### Techniques and repeated experiments

Arena uses Zero-shot, Few-shot, Role-based, Structured output, and Stepwise structured prompting. The Arena interface supports **one to three repetitions** per selected question and technique. Runs record question/category, technique, repetition, rendered prompt, response, model metadata, elapsed time, demo/live provenance, and token usage only when the provider returns it.

### Anonymous A–E blind human evaluation

For a blind rating set, the five technique responses are assigned anonymous labels **A–E**. The evaluator rates each response on four 1–5 dimensions: Clarity, Relevance, Completeness, and Instruction adherence. The technique mapping and prompts remain hidden while ratings are pending and are revealed after submission. Ratings are stored separately from generated runs and are human judgments, not automated scores.

### Leaderboard and comparison charts

The Arena research view can show an overall human-evaluation leaderboard, category-wise technique comparisons, repeated-run variation, and highest-rated technique by task. These summaries use recorded **live** responses with submitted human ratings; demo placeholders are excluded. No performance numbers or completed human-evaluation results are claimed in this README.

### CSV and JSON exports

The Arena page provides experiment-results CSV, human-evaluation CSV, and complete benchmark-summary JSON downloads. The prompt lab separately provides its experiment-history CSV.

### Arena availability and verification in this copy

Arena is implemented by `promptcraft/arena.py` and `promptcraft/arena_ui.py`, and `app.py` connects it to the sidebar page selector. The automated suite includes `tests/test_arena.py` alongside the original core tests. Test results and any live-provider verification should be reported from the environment in which the suite was run; mocked tests do not establish successful external API connectivity.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.10+ | Application logic |
| Streamlit | User interface |
| Pandas | Experiment tables and CSV data |
| JSON | Local experiment persistence and complete Arena summary export |
| OpenAI-compatible HTTP API | Optional live LLM response generation |
| Plotly | Comparison and research charts |
| pytest | Automated tests |

## Project Folder Structure

### Files in this project folder

```text
.
├── app.py                      # Streamlit prompt lab, dashboard, history and sample cases
├── prompt_engine.py             # Legacy/core prompt helper
├── promptcraft/
│   ├── prompt_techniques.py     # Five prompt templates
│   ├── llm_service.py           # API configuration, requests, errors and demo mode
│   ├── evaluator.py             # Explainable heuristic scores
│   ├── history.py               # JSON persistence and CSV flattening
│   ├── arena.py                 # Benchmark tasks, repeats, blind ratings and research summaries
│   └── arena_ui.py              # PromptCraft Arena Streamlit page
├── tests/test_core.py           # Core prompt application tests
├── tests/test_arena.py          # Arena experiment and leaderboard tests
├── data/                        # Local saved experiment data
├── requirements.txt
├── .env.example
└── README.md
```

## Installation Instructions for macOS

Python 3.10 or later is required. From this folder:

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Installation and Execution

Copy `.env.example` to `.env` if you want to configure a live provider, then start the application:

```bash
cp .env.example .env
streamlit run app.py
```

Open the local URL printed by Streamlit. Select **PromptCraft Arena** under **Pages** in the sidebar to open the benchmark laboratory.

## Demo Mode vs Live API Mode

| Mode | Behavior |
|---|---|
| Demo Mode | Returns visibly labeled sample placeholder responses. This is not model inference and is not included in Arena research summaries. |
| Live API Mode | Sends the rendered prompt to the configured OpenAI-compatible chat-completions endpoint. Requires valid credentials and a provider-supported model. No live API result is claimed here. |

Configure `.env` or process environment variables:

| Variable | Purpose | Default |
|---|---|---|
| `OPENAI_API_KEY` | API credential | Unset |
| `OPENAI_BASE_URL` | API root exposing `/chat/completions` | `https://api.openai.com/v1` |
| `OPENAI_MODEL` | Provider-supported model identifier | `gpt-4o-mini` |

Never commit `.env` or expose API credentials. Without a key, Demo mode starts enabled. Turn it off only after supplying working credentials and model settings.

## Evaluation Methodology

The prompt lab calculates heuristic indicators from observable text patterns, including clarity, relevance, structure, and instruction adherence. These are not factuality, safety, or correctness measures.

The same 10 questions can be repeated one to three times for the five prompting techniques. Human evaluators rate anonymous A–E responses on four dimensions, each from 1 to 5. Leaderboards and category charts are calculated from recorded live answers with submitted human ratings; Demo runs are excluded. Rankings are specific to the benchmark, configuration, and evaluators. No example scores are included in this README.

## Testing Information

Run the available tests from this folder:

```bash
pytest -q
```

The test sources are `tests/test_core.py` and `tests/test_arena.py`; run `pytest -q` from this project folder. Tests that mock provider responses do not establish successful connectivity to an external API.

## Limitations

- Heuristic scores do not verify factual accuracy, safety, reasoning quality, bias, or general usefulness.
- Live API use depends on valid provider credentials, model access, availability, rate limits, and pricing.
- Ten benchmark questions are a small fixed sample and do not represent the full range of prompt tasks.
- Human scores can vary across evaluators; small or unbalanced samples can produce unstable rankings.
- Repetitions measure observed variation only for the stored model/provider configuration.
- JSON files are intended for a small educational application, not concurrent large-scale use.
- Human ratings and benchmark runs are stored as local JSON files under `data/`; they are ignored by Git and should be backed up separately if needed.

## Future Scope

- Expand the benchmark and evaluate inter-rater agreement after collecting enough blind human ratings.
- Add user-defined prompt templates and rubric customization.
- Support additional providers with explicit provenance and available cost metadata.
- Add evaluator agreement analysis after collecting enough blind human ratings.
- Add benchmark filtering, tagging, and downloadable reports.
- Explore reference-based metrics while keeping them separate from human judgments.

## GitHub Repository

[https://github.com/vasuberwal/PromptCraft-AI](https://github.com/vasuberwal/PromptCraft-AI)

## Existing Project Notes

The prompt lab is an educational comparison tool. Review `.env.example` for configuration variables, `requirements.txt` for dependencies, and `tests/test_core.py` for existing test coverage. Demo placeholders must not be represented as live AI output.

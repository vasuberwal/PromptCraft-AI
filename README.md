# PromptCraft – Intelligent Prompt Engineering and Evaluation Platform

PromptCraft is an educational Streamlit application for exploring how prompt engineering changes AI-generated responses. Students submit one question to several prompt templates, inspect the exact prompts and responses, and compare response characteristics with transparent heuristics.

## Problem statement

Prompt engineering is often taught as a collection of patterns without an easy way to compare their effects. PromptCraft provides a repeatable lab: hold the question constant, vary the prompt technique, and inspect the outputs side by side.

## Objectives

- Demonstrate five reusable prompt engineering techniques.
- Make prompts and model outputs inspectable and comparable.
- Provide simple, explainable response heuristics for classroom discussion.
- Preserve experiment history and support CSV export.
- Support a labeled offline demo when no API key is configured.

## Features

- Zero-shot, few-shot, role-based, structured output, and stepwise structured prompts.
- Configurable OpenAI-compatible chat completions endpoint.
- Explicitly labeled sample responses in demo mode; no sample is presented as live AI output.
- Clarity, relevance, structure, and instruction-adherence heuristic scores (0–100).
- Comparison charts, experiment history, dashboard metrics, and CSV export.
- Four built-in academic, programming, AI/ML, and structured-output sample questions.

> Scores are transparent text-pattern heuristics. They do not establish factual accuracy and are not scientific benchmarks.

## Technology stack

Python 3.10+, Streamlit, OpenAI-compatible HTTP API, python-dotenv, Pandas, Plotly, JSON, and pytest.

## Project architecture

```text
.
├── app.py                      # Streamlit dashboard and interaction flow
├── promptcraft/
│   ├── prompt_techniques.py     # Five independently reusable prompt templates
│   ├── llm_service.py           # API configuration, requests, errors, demo mode
│   ├── evaluator.py             # Explainable 0–100 heuristic scores
│   └── history.py               # JSON persistence and CSV flattening
├── tests/test_core.py           # Offline module tests and sample cases
├── data/                        # Created on first saved experiment
├── requirements.txt
└── .env.example
```

## Installation

Python 3.10 or later is required.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## API configuration

Copy `.env.example` to `.env` and set the following variables:

| Variable | Purpose | Default |
|---|---|---|
| `OPENAI_API_KEY` | API credential for the compatible endpoint | unset |
| `OPENAI_BASE_URL` | API root (must expose `/chat/completions`) | `https://api.openai.com/v1` |
| `OPENAI_MODEL` | Model identifier accepted by that endpoint | `gpt-4o-mini` |

The app also reads these values from the process environment. Never commit `.env`. When there is no key, Demo mode starts enabled and clearly labels the sample output as not model-generated. Turn off Demo mode only after configuring a key.

## Run the app

From the project root:

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit. Select techniques, enter a question, and choose **Run experiment**. Use the sidebar toggle to run either labeled demo samples or live model calls.

## Tests

```bash
pytest -q
```

Tests use temporary files and offline sample mode; they do not need a network connection or API key.

## Expected output

The experiment lab shows one result card per technique with the generated prompt, response, response time, individual heuristic scores, and an overall score. Charts compare techniques. The Dashboard and History tabs show only saved experiment data and remain in a clear empty state before the first run. CSV export contains one row per technique response.

## Future scope

- Add user-defined prompt templates and rubric customization.
- Support multiple model providers and repeat runs for variance analysis.
- Add side-by-side human evaluation and anonymized classroom studies.
- Add experiment filtering, tagging, and downloadable reports.
- Expand evaluation with optional, clearly separated reference-based metrics.

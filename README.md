# PromptCraft — Intelligent Prompt Engineering, Benchmarking and Evaluation Platform

PromptCraft is an educational Streamlit application for exploring how prompt engineering changes language-model responses. The prompt lab keeps a question constant across selected templates, displays prompts and responses, and compares responses using transparent text-pattern heuristics.

PromptCraft Arena is integrated in this project. Demo responses are clearly labeled and excluded from research rankings; human-rated research summaries require live model responses and actual submitted ratings.

## Project Overview

The project has a prompt engineering lab and a PromptCraft Arena benchmark experience. The lab supports five prompting techniques, optional OpenAI-compatible chat-completions integration, labeled demo responses, experiment history, heuristic scores, charts, and CSV history export. Arena extends comparisons with a fixed benchmark, repeated runs, anonymous human ratings, leaderboards, category comparisons, and exports.

## Problem Statement

Prompt engineering is commonly taught as a set of patterns without a consistent way to compare them. PromptCraft lets users hold a question constant, vary the technique, and inspect the resulting prompt and response. Arena adds a repeatable benchmark and blind human evaluation.

## Project Objectives

- Demonstrate five reusable prompt techniques.
- Make prompts and outputs inspectable and comparable.
- Provide transparent heuristic indicators for classroom discussion.
- Preserve experiment history and support data export.
- Clearly distinguish demo placeholders, live model outputs, heuristic scores, and human ratings.
- Support benchmark repetitions and blind evaluation in PromptCraft Arena.

## Prompt Engineering Techniques

| Technique | Description |
|---|---|
| Zero-shot | Gives the model an instruction and question without demonstrations. |
| Few-shot | Shows examples of the desired response pattern. |
| Role-based | Assigns an educator role, audience, and tone. |
| Structured output | Requests a JSON object with specified keys. |
| Stepwise prompting | Requests a concise result, approach summary, and check or caveat; it does not ask for hidden chain-of-thought. |

## Key Features in This Folder

- Five reusable prompt templates.
- Configurable OpenAI-compatible chat-completions endpoint.
- Explicitly labeled sample responses in Demo mode; samples are not represented as AI-generated.
- Clarity, relevance, structure, and instruction-adherence heuristic scores on a 0–100 scale.
- Comparison charts, saved experiment history, dashboard metrics, and experiment CSV export.
- Four built-in sample test questions.
- PromptCraft Arena: ten categorized benchmark questions, repeated comparisons, anonymous ratings, leaderboard, and exports.

Heuristic scores reflect observable text patterns only. They do not establish correctness, factuality, safety, or general model quality.

## PromptCraft Arena

### Overview

PromptCraft Arena runs a fixed benchmark across prompt techniques, stores repeated experiment results, supports blind human evaluations, and summarizes only live responses with submitted human ratings. Demo responses are excluded from Arena research summaries.

### Benchmark questions

Arena defines **10 questions** across four categories:

| Category | Number of questions |
|---|---:|
| Academic | 3 |
| Programming | 3 |
| Reasoning | 2 |
| Summarization | 2 |
| **Total** | **10** |

These form a small fixed benchmark, not a representative sample of all possible tasks.

### Techniques and repeated experiments

Arena compares Zero-shot, Few-shot, Role-based, Structured output, and Stepwise structured prompting. The Arena interface supports **1–3 runs** for each selected question and technique. Run records include the question/category, technique, repetition, rendered prompt, response, model information, elapsed time, demo/live provenance, and token usage only when the provider returns it.

### Anonymous A–E blind human evaluation

The five responses for a question/repetition are randomly associated with anonymous labels **A–E**. A human evaluator scores each response on Clarity, Relevance, Completeness, and Instruction adherence, each on a 1–5 scale. Pending evaluations hide technique names and prompts. The technique mapping is revealed after the ratings are submitted. Human ratings are kept separately from generated experiment records.

### Leaderboard and comparison charts

The Arena-enabled research view provides an overall human-evaluation leaderboard, category-wise comparisons, variation across repeated runs, and a highest-rated technique summary by task. These are based on recorded live responses with submitted human ratings; demo runs are excluded. No benchmark results or performance metrics are claimed here.

### CSV and JSON exports

The Arena page provides experiment-results CSV, human-evaluation CSV, and complete benchmark-summary JSON exports. The prompt lab separately provides experiment-history CSV.

### Availability and verification status

The Arena modules are `promptcraft/arena.py` and `promptcraft/arena_ui.py`. `app.py` connects the Arena renderer to the sidebar page selector, and `tests/test_arena.py` covers benchmark persistence, blind ratings, summaries, and exports. Mocked API tests do not establish successful external API connectivity.

## Technology Stack

| Technology | Use |
|---|---|
| Python 3.10+ | Application logic |
| Streamlit | User interface |
| Pandas | Data tables and CSV handling |
| JSON | Local experiment records and Arena summary export |
| OpenAI-compatible HTTP API | Optional live model integration |
| Plotly | Comparison charts |
| pytest | Automated tests |

## Project Folder Structure

### Project files

```text
.
├── app.py                      # Streamlit prompt lab, dashboard, history, and sample cases
├── prompt_engine.py             # Core/legacy prompt helper
├── promptcraft/
│   ├── prompt_techniques.py     # Five prompt templates
│   ├── llm_service.py           # Provider configuration, API requests, demo mode, and errors
│   ├── evaluator.py             # Explainable heuristic scores
│   ├── history.py               # JSON history persistence and CSV flattening
│   ├── arena.py                 # Benchmark data, blind ratings, and research summaries
│   └── arena_ui.py              # Arena Streamlit page
├── tests/test_core.py           # Core application tests
├── tests/test_arena.py          # Arena tests
├── tests/test_app.py            # Streamlit AppTest navigation and demo flows
├── data/                        # Local saved experiment data
├── .streamlit/
│   ├── config.toml              # Dark theme and hosted server defaults
│   └── secrets.toml.example     # Safe template; actual secrets file is ignored
├── requirements.txt
├── .env.example
└── README.md
```

## Installation for macOS

Python 3.10 or later is required. From this folder:

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

For live API use, copy `.env.example` to `.env` and configure the provider variables below. Keep `.env` private and out of version control.

## Run the Application

```bash
source .venv/bin/activate
streamlit run app.py
```

Open the local address printed by Streamlit. Select **PromptCraft Arena** under **Pages** in the sidebar to use the benchmark laboratory.

## Demo Mode vs Live API Mode

| Mode | Behavior |
|---|---|
| Demo Mode | Returns visibly labeled sample placeholders. It does not perform model inference. |
| Live API Mode | Sends the rendered prompt to a configured OpenAI-compatible `/chat/completions` endpoint. Requires a valid key, endpoint, and provider-supported model. |

The app reads settings from `.env`, process environment variables, or Streamlit secrets (including Community Cloud secrets):

| Variable | Purpose | Default |
|---|---|---|
| `OPENAI_API_KEY` | API credential | Unset |
| `OPENAI_BASE_URL` | API root | `https://api.openai.com/v1` |
| `OPENAI_MODEL` | Model identifier accepted by the provider | `gpt-4o-mini` |

Without a key, Demo mode starts enabled and labels placeholder output. Do not turn it off until valid credentials and model settings are configured. In Community Cloud, add the TOML settings under **Advanced settings → Secrets**; never commit the real `.env` or `secrets.toml`.

## Deploy on Streamlit Community Cloud

The Streamlit entry point is the repository-root `app.py`, and `requirements.txt` is alongside it. Commit and push the project files to the GitHub branch you plan to deploy. In Community Cloud, create an app using repository `vasuberwal/PromptCraft-AI`, the desired branch (typically `main`), and entrypoint `app.py`. In **Advanced settings**, select Python 3.12 and add secrets such as:

```toml
OPENAI_API_KEY = "your-provider-key"
OPENAI_BASE_URL = "https://api.openai.com/v1"
OPENAI_MODEL = "gpt-4o-mini"
```

The API key is optional: without it, the app starts in labeled Demo Mode. Add only the key required by your compatible provider. The app reads these values from `st.secrets` on Community Cloud and from environment variables or `.env` locally.

Community Cloud runs the app from the repository. Its local JSON files are suitable for a classroom demo, but should not be treated as durable hosted storage. Use an external database or storage service if benchmark history must survive app restarts or be shared between users. See Streamlit's current [deployment instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management), and [data persistence guidance](https://docs.streamlit.io/develop/concepts/connections/connecting-to-data).

## Evaluation Methodology

The prompt lab computes heuristic indicators from output text patterns. They are not factuality or accuracy measurements.

Arena compares the same 10 tasks across five techniques, with 1–3 repetitions. Human evaluators score anonymous A–E responses on four 1–5 dimensions. Leaderboards and category charts aggregate only live model responses that have actual submitted ratings. Results describe only this benchmark and evaluation method; they should not be generalized beyond that evidence.

## Testing Information

Run the tests present in this folder with:

```bash
pytest -q
```

`tests/test_core.py`, `tests/test_arena.py`, and `tests/test_app.py` cover the prompt lab, Arena, API error handling, and Streamlit Demo Mode navigation. Tests using mocked API responses do not prove live provider connectivity.

## Limitations

- Heuristic scores do not assess factual correctness, safety, bias, or general usefulness.
- Live API behavior depends on provider credentials, model access, pricing, rate limits, and availability.
- The Arena benchmark has only 10 fixed questions; results may vary by task and reviewer.
- Human scores may differ across evaluators, and small samples can make rankings unstable.
- Repeated calls characterize only the stored configuration and may change as hosted models are updated.
- Local JSON persistence is intended for a small educational project, not concurrent large-scale deployment.
- Hosted local JSON storage may be lost when the app environment restarts; use external persistence for durable records.

## Future Scope

- Add durable shared storage for hosted experiment and evaluation records.
- Add configurable benchmarks and rubric customization.
- Support additional model providers with clear provenance and cost reporting when available.
- Add evaluator agreement analysis when enough human ratings exist.
- Add experiment filtering, tags, and downloadable research reports.
- Explore reference-based metrics while keeping them separate from human evaluation.

## GitHub Repository

[PromptCraft-AI](https://github.com/vasuberwal/PromptCraft-AI)

## Existing Project Notes

Review `.env.example` for local configuration names, `requirements.txt` for dependencies, and `tests/` for test coverage. Never commit `.env` or Streamlit secrets, and never describe demo placeholders as live model output.

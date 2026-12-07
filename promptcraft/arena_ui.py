"""Streamlit pages for PromptCraft Arena."""

from __future__ import annotations

import json
import uuid

import pandas as pd
import plotly.express as px
import streamlit as st

from promptcraft.arena import (
    BENCHMARK_QUESTIONS, EVALUATIONS_PATH, EXPERIMENTS_PATH, LABELS,
    RATING_DIMENSIONS, create_blind_group, evaluations_dataframe,
    experiments_dataframe, full_benchmark_summary, load_arena_experiments,
    load_human_evaluations, research_summary, save_arena_run,
    save_human_evaluation,
)
from promptcraft.llm_service import LLMError, generate_response
from promptcraft.prompt_techniques import TECHNIQUES, build_prompt


def _group_index(experiments: list[dict]) -> tuple[list[dict], dict[str, dict]]:
    groups, results = [], {}
    for run in experiments:
        for result in run.get("results", []):
            results[result.get("result_id")] = {**result, "run": run}
        if not run.get("is_demo"):
            for group in run.get("blind_groups", []):
                groups.append({**group, "run_id": run["run_id"], "run": run})
    return groups, results


def render_arena(technique_names: list[str], demo_mode: bool, model: str) -> None:
    st.markdown('<div class="hero"><div class="hero-kicker">PromptCraft Arena · Research mode</div><h1>Benchmark prompts under controlled conditions.</h1><div class="muted">Compare five techniques on identical tasks, repeat runs, collect blind human ratings, and inspect evidence-backed rankings.</div></div>', unsafe_allow_html=True)
    st.warning("Demo Mode responses are illustrative placeholders, not AI experiments. They cannot be rated in Arena research summaries.")
    tab_run, tab_eval, tab_research, tab_export = st.tabs(["🏁 Benchmark runs", "🕶 Blind evaluation", "📈 Research & leaderboard", "⬇ Export"])

    with tab_run:
        st.subheader("Configure a controlled benchmark")
        categories = sorted({q["category"] for q in BENCHMARK_QUESTIONS})
        category_filter = st.multiselect("Filter by category", categories, default=categories)
        question_options = [q for q in BENCHMARK_QUESTIONS if q["category"] in category_filter]
        question_labels = {f"{q['category']} · {q['id']} — {q['question'][:88]}": q for q in question_options}
        selected_labels = st.multiselect("Benchmark questions", list(question_labels), default=[])
        techniques = st.multiselect("Prompt techniques", technique_names, default=technique_names, key="arena_techniques")
        repetitions = st.select_slider("Repetitions per technique", options=[1, 2, 3], value=1)
        st.caption(f"Model: `{model}` · Generation settings remain fixed for every response in this run. Selected questions: {len(selected_labels)}")
        run_clicked = st.button("Run Arena benchmark", type="primary", disabled=not selected_labels or len(techniques) != 5)
        if len(techniques) != 5:
            st.info("Select all five techniques to enable anonymous A–E evaluation and balanced comparisons.")
        if run_clicked:
            progress = st.progress(0, text="Starting benchmark…")
            total = len(selected_labels) * repetitions * len(techniques)
            completed = 0
            all_saved = []
            save_failures = 0
            for label in selected_labels:
                benchmark = question_labels[label]
                results, blind_groups = [], []
                for repetition in range(1, repetitions + 1):
                    group_results = []
                    for technique in techniques:
                        prompt = build_prompt(technique, benchmark["question"]).prompt
                        item = {
                            "result_id": uuid.uuid4().hex, "repetition": repetition,
                            "technique": technique, "prompt": prompt, "response": "",
                            "model": model, "elapsed_seconds": None, "token_usage": None,
                            "is_demo": demo_mode, "error": None,
                        }
                        try:
                            generated = generate_response(prompt, benchmark["question"], technique, demo_mode=demo_mode)
                            item.update(response=generated.response,
                                        elapsed_seconds=round(generated.elapsed_seconds, 4),
                                        model=generated.model or model,
                                        token_usage=generated.token_usage,
                                        is_demo=generated.is_demo)
                        except LLMError as exc:
                            item["error"] = str(exc)
                        results.append(item)
                        group_results.append(item)
                        completed += 1
                        progress.progress(completed / total, text=f"{benchmark['id']} · repetition {repetition} · {technique}")
                    if not demo_mode and all(r["response"] for r in group_results):
                        blind_groups.append(create_blind_group(benchmark["id"], repetition, group_results))
                if any(r["response"] for r in results):
                    try:
                        saved = save_arena_run(benchmark, results, blind_groups=blind_groups)
                        all_saved.append(saved)
                    except OSError:
                        save_failures += 1
            progress.empty()
            st.session_state["arena_last_runs"] = all_saved
            if all_saved:
                st.success(f"Saved {len(all_saved)} benchmark question run(s). {'Demo placeholders are excluded from research metrics.' if demo_mode else 'Live responses are available for blind evaluation.'}")
            if save_failures:
                st.error(f"{save_failures} generated question run(s) could not be saved. Check local storage permissions and try again.")

        for run in st.session_state.get("arena_last_runs", []):
            with st.expander(f"{run['category']} · {run['question_id']} · {'DEMO' if run['is_demo'] else 'LIVE MODEL'}", expanded=False):
                st.write(run["question"])
                submitted_keys = {
                    (item.get("run_id"), item.get("question_id"), item.get("repetition"))
                    for item in load_human_evaluations()
                }
                blind_aliases: dict[str, str] = {}
                if not run["is_demo"]:
                    for blind_group in run.get("blind_groups", []):
                        group_key = (run.get("run_id"), blind_group.get("question_id"), blind_group.get("repetition"))
                        if group_key not in submitted_keys:
                            blind_aliases.update({result_id: label for label, result_id in blind_group["mapping"].items()})
                rows = []
                for result in run["results"]:
                    awaiting_blind_rating = result["result_id"] in blind_aliases
                    rows.append({"Response": f"Response {blind_aliases[result['result_id']]}" if awaiting_blind_rating else result["technique"], "Repeat": result["repetition"],
                                 "Model": result.get("model") or "Unavailable", "Seconds": result.get("elapsed_seconds"),
                                 "Tokens": json.dumps(result["token_usage"]) if result.get("token_usage") is not None else "Unavailable",
                                 "Status": result["error"] or ("Demo sample" if result["is_demo"] else "Live response")})
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                for result in run["results"]:
                    awaiting_blind_rating = result["result_id"] in blind_aliases
                    heading = f"Response {blind_aliases[result['result_id']]} · repeat {result['repetition']}" if awaiting_blind_rating else f"{result['technique']} · repeat {result['repetition']}"
                    with st.expander(heading):
                        if result["error"]:
                            st.error(result["error"])
                        else:
                            if awaiting_blind_rating:
                                st.caption("Prompt details stay hidden until this blind rating is submitted.")
                            else:
                                st.markdown("**Generated prompt**")
                                st.code(result["prompt"], language="text")
                            st.markdown("**Response**")
                            st.write(result["response"])

    with tab_eval:
        st.subheader("Blind human evaluation")
        st.caption("Rate anonymous responses before revealing the technique mapping. Ratings are human judgments, not automated heuristic scores.")
        experiments = load_arena_experiments()
        groups, result_index = _group_index(experiments)
        evaluations = load_human_evaluations()
        completed_keys = {(e.get("question_id"), e.get("repetition"), e.get("run_id")) for e in evaluations}
        pending = [g for g in groups if (g["question_id"], g["repetition"], g["run_id"]) not in completed_keys]
        if not pending:
            st.info("No unevaluated live response groups are available. Run an Arena benchmark with Demo Mode off first.")
        else:
            group_options = {f"{g['run']['category']} · {g['question_id']} · repetition {g['repetition']} · {g['run']['timestamp']}": g for g in pending}
            chosen = st.selectbox("Response set", list(group_options))
            group = group_options[chosen]
            st.markdown(f"**Task:** {group['run']['question']}")
            blind = []
            for label in LABELS:
                result = result_index.get(group["mapping"].get(label))
                if result:
                    blind.append((label, result))
            if len(blind) != 5:
                st.error("This response set is incomplete and cannot be evaluated.")
            else:
                ratings = {}
                cols = st.columns(2)
                for index, (label, result) in enumerate(blind):
                    with cols[index % 2]:
                        st.markdown(f"#### Response {label}")
                        st.write(result["response"])
                        ratings[label] = {}
                        for dimension in RATING_DIMENSIONS:
                            ratings[label][dimension] = st.radio(dimension, [1, 2, 3, 4, 5], horizontal=True,
                                                                  index=None, key=f"rating_{group['run_id']}_{group['repetition']}_{label}_{dimension}")
                if st.button("Submit ratings and reveal techniques", type="primary"):
                    if any(value is None for rate in ratings.values() for value in rate.values()):
                        st.error("Rate every response on all four dimensions before submitting.")
                    else:
                        try:
                            saved = save_human_evaluation(group, ratings)
                        except OSError:
                            st.error("Ratings could not be saved. Check local storage permissions and try again.")
                        else:
                            st.session_state["arena_revealed_evaluation"] = saved
                            st.rerun()

        revealed = st.session_state.get("arena_revealed_evaluation")
        if revealed:
            st.markdown("---")
            st.success("Evaluation submitted. Technique mapping is now revealed for this submitted evaluation.")
            rows = []
            for label, result_id in revealed["mapping"].items():
                result = next((r for run in experiments for r in run.get("results", []) if r.get("result_id") == result_id), {})
                record = {"Anonymous label": label, "Technique": result.get("technique")}
                record.update(revealed["ratings"][label])
                rows.append(record)
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with tab_research:
        st.subheader("Evidence-based research dashboard")
        experiments = load_arena_experiments()
        evaluations = load_human_evaluations()
        summary = research_summary(experiments, evaluations)
        st.caption("Rankings are specific to the selected benchmark, recorded model, and human evaluation method. Demo runs are excluded. Small samples do not establish scientific conclusions.")
        if not summary["rows"]:
            st.info("No completed human evaluations of live model responses yet. Run a live benchmark and submit blind ratings to populate this dashboard.")
        else:
            c1, c2 = st.columns(2)
            c1.metric("Completed human-rated runs", summary["completed_experiments"])
            c2.metric("Evaluation submissions", len(evaluations))
            overall = pd.DataFrame(summary["overall"])
            st.markdown("### Overall leaderboard")
            st.dataframe(overall.rename(columns={"technique": "Technique", "human_overall": "Average human score"}),
                         use_container_width=True, hide_index=True)
            if not overall.empty:
                st.plotly_chart(px.bar(overall, x="technique", y="human_overall", range_y=[0, 5], template="plotly_dark",
                                       labels={"technique": "Technique", "human_overall": "Mean human rating (1–5)"},
                                       title="Average human evaluation by technique"), use_container_width=True)
            cat = pd.DataFrame(summary["by_category"])
            st.markdown("### Results by task category")
            st.dataframe(cat.rename(columns={"category": "Category", "technique": "Technique", "human_overall": "Mean human score"}),
                         use_container_width=True, hide_index=True)
            if not cat.empty:
                st.plotly_chart(px.bar(cat, x="category", y="human_overall", color="technique", barmode="group",
                                       range_y=[0, 5], template="plotly_dark", title="Category-wise human ratings"), use_container_width=True)
            st.markdown("### Variation across repeated experiments")
            variation = pd.DataFrame(summary["variation"])
            st.dataframe(variation.rename(columns={"technique": "Technique", "question_id": "Task", "mean": "Mean", "std": "Standard deviation", "count": "Rated repeats"}),
                         use_container_width=True, hide_index=True)
            st.markdown("### Highest-rated technique for each task")
            best = pd.DataFrame(summary["best_by_task"])
            st.dataframe(best[["category", "question_id", "technique", "human_overall"]].rename(columns={"category": "Category", "question_id": "Task", "technique": "Highest rated", "human_overall": "Mean human score"}),
                         use_container_width=True, hide_index=True)
            dimensions = [d.lower().replace(" ", "_") for d in RATING_DIMENSIONS]
            st.markdown("### Evaluation breakdown")
            st.dataframe(overall[["technique", *dimensions]].rename(columns={"technique": "Technique"}), use_container_width=True, hide_index=True)

    with tab_export:
        st.subheader("Export benchmark evidence")
        experiments = load_arena_experiments()
        evaluations = load_human_evaluations()
        st.caption("Exports preserve demo/live provenance. Research rows and unblinded rating associations exclude demo runs.")
        exp_df = experiments_dataframe(experiments)
        eval_df = evaluations_dataframe(evaluations, experiments)
        full = full_benchmark_summary(experiments, evaluations)
        st.download_button("Experiment results · CSV", exp_df.to_csv(index=False).encode("utf-8"),
                           file_name="promptcraft_arena_experiments.csv", mime="text/csv", disabled=exp_df.empty)
        st.download_button("Human evaluation scores · CSV", eval_df.to_csv(index=False).encode("utf-8"),
                           file_name="promptcraft_arena_human_evaluations.csv", mime="text/csv", disabled=eval_df.empty)
        st.download_button("Complete benchmark summary · JSON", json.dumps(full, indent=2, ensure_ascii=False).encode("utf-8"),
                           file_name="promptcraft_arena_summary.json", mime="application/json", disabled=not experiments)


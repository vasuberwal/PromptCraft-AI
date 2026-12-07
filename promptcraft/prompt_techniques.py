"""Reusable prompt templates for the five techniques demonstrated in PromptCraft."""

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class PromptTemplate:
    """A named prompt technique and the rendered prompt sent to the model."""

    name: str
    prompt: str


def zero_shot(question: str) -> str:
    return f"Answer the following question clearly and accurately.\n\nQuestion: {question}"


def few_shot(question: str) -> str:
    return (
        "Answer the question by following the concise style and pattern in these examples.\n\n"
        "Example 1\nInput: What is photosynthesis?\n"
        "Output: Photosynthesis is the process plants use to convert light, water, and carbon dioxide into sugars and oxygen.\n\n"
        "Example 2\nInput: Why do leaves look green?\n"
        "Output: Leaves look green because chlorophyll absorbs mostly red and blue light and reflects green light.\n\n"
        f"Input: {question}\nOutput:"
    )


def role_based(question: str) -> str:
    return (
        "You are a patient university-level subject-matter expert and educator. "
        "Explain the answer accurately for an undergraduate student, define specialist terms, "
        "and use a professional, approachable tone.\n\n"
        f"Student question: {question}"
    )


def structured_output(question: str) -> str:
    return (
        "Answer the question using only a valid JSON object with these keys: "
        '"answer" (string), "key_points" (array of strings), and "caveats" (array of strings). '
        "Do not wrap the JSON in markdown fences.\n\n"
        f"Question: {question}"
    )


def stepwise_structured(question: str) -> str:
    return (
        "Answer in three labeled stages: (1) Result, (2) Brief approach summary, and "
        "(3) Check or caveat. Give a concise explanation of the approach and the key steps "
        "needed to support the answer. Do not provide private chain-of-thought or hidden reasoning.\n\n"
        f"Question: {question}"
    )


TECHNIQUES: dict[str, Callable[[str], str]] = {
    "Zero-shot": zero_shot,
    "Few-shot": few_shot,
    "Role-based": role_based,
    "Structured output": structured_output,
    "Stepwise structured": stepwise_structured,
}


def build_prompt(technique: str, question: str) -> PromptTemplate:
    """Build a named prompt, rejecting unknown techniques with a useful error."""
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question must be a non-empty string.")
    try:
        return PromptTemplate(technique, TECHNIQUES[technique](question.strip()))
    except KeyError as exc:
        raise ValueError(f"Unknown prompt technique: {technique}") from exc

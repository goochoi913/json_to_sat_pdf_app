"""Load, validate, and normalize SAT question JSON payloads."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

CHOICE_KEYS = ["A", "B", "C", "D"]


def load_json_file(path: str | Path) -> Dict[str, Any]:
    """Load JSON content from a file path."""
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def load_json_bytes(raw_bytes: bytes) -> Dict[str, Any]:
    """Load JSON content from uploaded bytes."""
    text = raw_bytes.decode("utf-8")
    return json.loads(text)


def normalize_domain_for_display(domain: str) -> str:
    """Normalize domain to match reference rendering style."""
    if (domain or "").strip().lower() == "standard english conventions":
        return "Standard English"
    return domain or ""


def normalize_answer_choices(raw_choices: Any) -> Dict[str, str]:
    """Normalize answer choices into A-D keys."""
    normalized = {key: "" for key in CHOICE_KEYS}

    if isinstance(raw_choices, dict):
        for key in CHOICE_KEYS:
            value = raw_choices.get(key)
            if value is not None:
                normalized[key] = str(value)
        return normalized

    if isinstance(raw_choices, list):
        if all(isinstance(item, str) for item in raw_choices):
            for idx, text in enumerate(raw_choices[:4]):
                normalized[CHOICE_KEYS[idx]] = text
            return normalized

        for idx, item in enumerate(raw_choices[:4]):
            if isinstance(item, dict):
                key = str(item.get("label") or item.get("option") or CHOICE_KEYS[idx]).upper()
                text = item.get("text") or item.get("value") or item.get("choice") or ""
                if key in normalized:
                    normalized[key] = str(text)
                else:
                    normalized[CHOICE_KEYS[idx]] = str(text)
            elif item is not None:
                normalized[CHOICE_KEYS[idx]] = str(item)

    return normalized


def _coalesce_metadata(payload: Dict[str, Any], question: Dict[str, Any]) -> Dict[str, str]:
    generation_settings = payload.get("generation_settings") or {}
    global_metadata = payload.get("global_metadata") or payload.get("metadata") or {}
    question_metadata = question.get("metadata") or {}

    merged = {}
    for field in ["assessment", "test", "domain", "skill", "difficulty"]:
        merged[field] = (
            question_metadata.get(field)
            or generation_settings.get(field)
            or global_metadata.get(field)
            or ""
        )

    if not merged["difficulty"]:
        merged["difficulty"] = question.get("question_difficulty") or ""

    return {k: str(v) if v is not None else "" for k, v in merged.items()}


def _normalize_question(
    payload: Dict[str, Any],
    question: Dict[str, Any],
    default_index: int,
) -> Dict[str, Any]:
    metadata = _coalesce_metadata(payload, question)

    index = question.get("index")
    try:
        index = int(index)
    except (TypeError, ValueError):
        index = default_index

    answer_choices = normalize_answer_choices(question.get("answer_choices") or question.get("choices") or [])

    correct_answer = str(question.get("correct_answer") or "").strip().upper()
    if correct_answer and correct_answer not in CHOICE_KEYS:
        correct_answer = ""

    normalized = {
        "index": index,
        "question_id": str(question.get("question_id") or question.get("id") or "").strip(),
        "metadata": {
            "assessment": metadata["assessment"],
            "test": metadata["test"],
            "domain": metadata["domain"],
            "domain_display": normalize_domain_for_display(metadata["domain"]),
            "skill": metadata["skill"],
            "difficulty": metadata["difficulty"],
        },
        "passage": str(question.get("passage") or ""),
        "question_stem": str(question.get("question_stem") or question.get("stem") or ""),
        "answer_choices": answer_choices,
        "correct_answer": correct_answer,
        "rationale": str(question.get("rationale") or ""),
        "question_difficulty": str(question.get("question_difficulty") or metadata["difficulty"] or ""),
        "underlined_text": str(question.get("underlined_text") or ""),
        "underline_detected": bool(question.get("underline_detected")),
    }

    if not normalized["metadata"]["difficulty"] and normalized["question_difficulty"]:
        normalized["metadata"]["difficulty"] = normalized["question_difficulty"]

    return normalized


def _validate_question(question: Dict[str, Any], question_num: int) -> List[str]:
    warnings: List[str] = []
    metadata = question.get("metadata") or {}

    required_checks = [
        ("question_id", question.get("question_id")),
        ("metadata", metadata),
        ("passage", question.get("passage")),
        ("question_stem", question.get("question_stem")),
        ("rationale", question.get("rationale")),
    ]

    for field_name, value in required_checks:
        if not value:
            warnings.append(f"Question {question_num}: missing {field_name}.")

    for field_name in ["assessment", "test", "domain", "skill", "difficulty"]:
        if not metadata.get(field_name):
            warnings.append(f"Question {question_num}: missing metadata.{field_name}.")

    choices = question.get("answer_choices", {})
    for key in CHOICE_KEYS:
        if not choices.get(key):
            warnings.append(f"Question {question_num}: missing answer choice {key}.")

    correct_answer = question.get("correct_answer")
    if not correct_answer:
        warnings.append(f"Question {question_num}: missing correct_answer.")
    elif correct_answer not in CHOICE_KEYS:
        warnings.append(f"Question {question_num}: invalid correct_answer '{correct_answer}'.")

    difficulty = metadata.get("difficulty")
    if not difficulty:
        warnings.append(f"Question {question_num}: missing difficulty.")

    return warnings


def validate_and_normalize(payload: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[str], Dict[str, Any]]:
    """Normalize all questions and return questions, warnings, and summary metadata."""
    warnings: List[str] = []
    raw_questions = payload.get("questions") or []

    if not isinstance(raw_questions, list):
        raise ValueError("JSON is missing a valid 'questions' list.")

    normalized_questions: List[Dict[str, Any]] = []
    for idx, raw_question in enumerate(raw_questions, start=1):
        if not isinstance(raw_question, dict):
            warnings.append(f"Question {idx}: invalid record (not an object). Skipped.")
            continue

        normalized = _normalize_question(payload, raw_question, idx)
        normalized_questions.append(normalized)
        warnings.extend(_validate_question(normalized, idx))

    declared_total = payload.get("total_questions")
    actual_total = len(normalized_questions)
    if declared_total not in (None, actual_total):
        warnings.append(
            f"total_questions is {declared_total}, but found {actual_total} question records. Using {actual_total}."
        )

    summary = {
        "source_file": payload.get("source_file", ""),
        "generation_version": payload.get("generation_version", ""),
        "declared_total_questions": declared_total,
        "actual_total_questions": actual_total,
    }

    return normalized_questions, warnings, summary


def load_and_validate_json(path: str | Path) -> Tuple[List[Dict[str, Any]], List[str], Dict[str, Any]]:
    """Convenience helper for file-based load + normalize + validation."""
    payload = load_json_file(path)
    return validate_and_normalize(payload)


def sanitize_filename(value: str) -> str:
    """Create safe filename fragments from question IDs."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "_", value or "")
    return cleaned or "unknown"

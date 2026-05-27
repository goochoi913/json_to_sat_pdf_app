from json_loader import normalize_answer_choices, validate_and_normalize


def test_normalize_answer_choices_from_list():
    choices = normalize_answer_choices(["A1", "B1", "C1", "D1"])
    assert choices == {"A": "A1", "B": "B1", "C": "C1", "D": "D1"}


def test_validate_and_normalize_with_metadata_fallback():
    payload = {
        "generation_settings": {
            "assessment": "SAT",
            "test": "Reading and Writing",
            "domain": "Standard English Conventions",
            "skill": "Boundaries",
            "difficulty": "Medium",
        },
        "questions": [
            {
                "index": 1,
                "question_id": "abc123",
                "passage": "Passage text",
                "question_stem": "Stem?",
                "answer_choices": ["one", "two", "three", "four"],
                "correct_answer": "C",
                "rationale": "Because reasons.",
            }
        ],
    }

    questions, warnings, summary = validate_and_normalize(payload)

    assert summary["actual_total_questions"] == 1
    assert questions[0]["metadata"]["assessment"] == "SAT"
    assert questions[0]["metadata"]["domain_display"] == "Standard English"
    assert questions[0]["answer_choices"]["C"] == "three"
    assert not any("missing metadata" in warning for warning in warnings)

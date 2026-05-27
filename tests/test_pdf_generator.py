import zipfile
from pathlib import Path

from pdf_generator import generate_question_pdfs, inject_underline_markup


def _sample_question():
    return {
        "index": 1,
        "question_id": "fb2fb5a3",
        "metadata": {
            "assessment": "SAT",
            "test": "Reading and Writing",
            "domain": "Craft and Structure",
            "domain_display": "Craft and Structure",
            "skill": "Text Structure and Purpose",
            "difficulty": "Hard",
        },
        "passage": "The trees seemed to extend their branches like welcoming arms.",
        "question_stem": "Which choice best describes the sentence?",
        "answer_choices": {
            "A": "Choice A",
            "B": "Choice B",
            "C": "Choice C",
            "D": "Choice D",
        },
        "correct_answer": "D",
        "rationale": "Choice D is correct.\n\nChoice A is incorrect.",
        "question_difficulty": "Hard",
        "underlined_text": "their branches like welcoming arms",
        "underline_detected": True,
    }


def test_inject_underline_markup_success():
    markup, found = inject_underline_markup(
        "Hello underlined phrase here.",
        "underlined phrase",
        True,
    )
    assert found is True
    assert "<u>underlined phrase</u>" in markup


def test_generate_question_pdfs_creates_outputs(tmp_path: Path):
    result = generate_question_pdfs([_sample_question()], tmp_path, create_combined=True)

    assert len(result["pdf_paths"]) == 1
    assert result["pdf_paths"][0].exists()
    assert result["zip_path"].exists()
    assert result["combined_pdf_path"] is not None
    assert result["combined_pdf_path"].exists()

    with zipfile.ZipFile(result["zip_path"], "r") as archive:
        names = archive.namelist()
    assert any(name.endswith(".pdf") for name in names)

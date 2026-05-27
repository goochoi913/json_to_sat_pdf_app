"""Generate SAT-style PDFs from normalized question dictionaries."""

from __future__ import annotations

import argparse
import html
import re
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageTemplate,
    PageBreak,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Flowable,
)

from json_loader import load_and_validate_json, sanitize_filename
from styles import (
    AFTER_CHOICES_TO_CORRECT_SPACING,
    CHOICE_SPACING,
    CORRECT_TO_RATIONALE_SPACING,
    DIFFICULTY_EMPTY,
    DIFFICULTY_FILLED,
    DIFFICULTY_BAR_GAP,
    DIFFICULTY_BAR_HEIGHT,
    DIFFICULTY_BAR_STROKE_WIDTH,
    DIFFICULTY_BAR_WIDTH,
    DIFFICULTY_TEXT_TO_BARS_SPACING,
    DIFFICULTY_LEVELS,
    LEFT_MARGIN,
    PAGE_SIZE,
    PASSAGE_TO_STEM_SPACING,
    RATIONALE_PARAGRAPH_SPACING,
    RIGHT_MARGIN,
    STEM_TO_ANSWER_SPACING,
    TABLE_BODY_VALIGN,
    TABLE_BORDER_WIDTH,
    TABLE_COL_WIDTHS,
    TABLE_CELL_BOTTOM_PADDING,
    TABLE_CELL_LEFT_PADDING,
    TABLE_CELL_RIGHT_PADDING,
    TABLE_CELL_TOP_PADDING,
    TABLE_BODY_ROW_HEIGHT,
    TABLE_BORDER,
    TABLE_HEADER_BG,
    TABLE_HEADER_VALIGN,
    TABLE_HEADER_ROW_HEIGHT,
    TABLE_TO_QUESTION_SPACING,
    TOP_MARGIN,
    BOTTOM_MARGIN,
    build_styles,
)


class DifficultyBars(Flowable):
    """Small 3-bar indicator rendered inside difficulty table cell."""

    def __init__(self, difficulty: str, width: float = DIFFICULTY_BAR_WIDTH, height: float = DIFFICULTY_BAR_HEIGHT):
        super().__init__()
        self.width = width
        self.height = height
        self.difficulty = (difficulty or "").strip().upper()

    def wrap(self, availWidth, availHeight):
        return self.width, self.height

    def draw(self):
        filled_count = DIFFICULTY_LEVELS.get(self.difficulty, 0)
        gap = DIFFICULTY_BAR_GAP
        bar_width = (self.width - 2 * gap) / 3
        bar_height = self.height

        for idx in range(3):
            x = idx * (bar_width + gap)
            fill = DIFFICULTY_FILLED if idx < filled_count else DIFFICULTY_EMPTY
            self.canv.setFillColor(fill)
            self.canv.setStrokeColor(colors.HexColor("#3d3d3d"))
            self.canv.setLineWidth(DIFFICULTY_BAR_STROKE_WIDTH)
            self.canv.rect(x, 0, bar_width, bar_height, fill=1, stroke=1)


def _markdown_emphasis_to_italics(text: str) -> str:
    """Convert basic markdown *italic* and _italic_ spans into reportlab italics tags."""

    escaped = html.escape(text, quote=False)

    escaped = re.sub(r"\*(.+?)\*", r"<i>\1</i>", escaped)
    escaped = re.sub(r"_(.+?)_", r"<i>\1</i>", escaped)
    return escaped


def _find_with_normalized_whitespace(haystack: str, needle: str) -> Tuple[int, int] | None:
    """Find a substring by tolerating whitespace differences."""
    tokens = needle.split()
    if not tokens:
        return None

    pattern = r"\\s+".join(re.escape(token) for token in tokens)
    match = re.search(pattern, haystack)
    if not match:
        return None
    return match.start(), match.end()


def inject_underline_markup(passage: str, underlined_text: str, underline_detected: bool) -> Tuple[str, bool]:
    """Underline the first matched underlined_text segment in passage using RL markup."""

    if not underline_detected or not underlined_text.strip():
        return _markdown_emphasis_to_italics(passage), True

    exact_start = passage.find(underlined_text)
    if exact_start >= 0:
        exact_end = exact_start + len(underlined_text)
        before = _markdown_emphasis_to_italics(passage[:exact_start])
        middle = _markdown_emphasis_to_italics(passage[exact_start:exact_end])
        after = _markdown_emphasis_to_italics(passage[exact_end:])
        return f"{before}<u>{middle}</u>{after}", True

    span = _find_with_normalized_whitespace(passage, underlined_text)
    if span:
        start, end = span
        before = _markdown_emphasis_to_italics(passage[:start])
        middle = _markdown_emphasis_to_italics(passage[start:end])
        after = _markdown_emphasis_to_italics(passage[end:])
        return f"{before}<u>{middle}</u>{after}", True

    return _markdown_emphasis_to_italics(passage), False


def _build_metadata_table(question: Dict[str, Any], styles: Dict[str, Any], available_width: float) -> Table:
    metadata = question["metadata"]
    difficulty_text = metadata.get("difficulty") or question.get("question_difficulty") or ""

    header = ["Assessment", "Test", "Domain", "Skill", "Difficulty"]
    difficulty_cell = [
        Paragraph(_markdown_emphasis_to_italics(difficulty_text), styles["difficulty_text"]),
        Spacer(1, DIFFICULTY_TEXT_TO_BARS_SPACING),
        DifficultyBars(difficulty_text),
    ]

    values = [
        Paragraph(_markdown_emphasis_to_italics(metadata.get("assessment", "")), styles["meta_body"]),
        Paragraph(_markdown_emphasis_to_italics(metadata.get("test", "")), styles["meta_body"]),
        Paragraph(_markdown_emphasis_to_italics(metadata.get("domain_display", metadata.get("domain", ""))), styles["meta_body"]),
        Paragraph(_markdown_emphasis_to_italics(metadata.get("skill", "")), styles["meta_body"]),
        difficulty_cell,
    ]

    data = [
        [Paragraph(col, styles["meta_header"]) for col in header],
        values,
    ]

    _ = available_width
    table = Table(data, colWidths=TABLE_COL_WIDTHS, rowHeights=[TABLE_HEADER_ROW_HEIGHT, TABLE_BODY_ROW_HEIGHT])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER_BG),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), TABLE_BORDER_WIDTH, TABLE_BORDER),
                ("VALIGN", (0, 0), (-1, 0), TABLE_HEADER_VALIGN),
                ("VALIGN", (0, 1), (-1, 1), TABLE_BODY_VALIGN),
                ("LEFTPADDING", (0, 0), (-1, -1), TABLE_CELL_LEFT_PADDING),
                ("RIGHTPADDING", (0, 0), (-1, -1), TABLE_CELL_RIGHT_PADDING),
                ("TOPPADDING", (0, 0), (-1, -1), TABLE_CELL_TOP_PADDING),
                ("BOTTOMPADDING", (0, 0), (-1, -1), TABLE_CELL_BOTTOM_PADDING),
            ]
        )
    )
    return table


def _add_rationale_blocks(story: List[Any], rationale: str, styles: Dict[str, Any]) -> None:
    blocks = re.split(r"\n\s*\n", rationale or "")
    if not blocks:
        return

    for idx, block in enumerate(blocks):
        text = block.strip("\n")
        if not text:
            continue
        story.append(Paragraph(_markdown_emphasis_to_italics(text).replace("\n", "<br/>"), styles["rationale"]))
        if idx < len(blocks) - 1:
            story.append(Spacer(1, RATIONALE_PARAGRAPH_SPACING))


def _question_story(question: Dict[str, Any], styles: Dict[str, Any], include_page_break: bool) -> Tuple[List[Any], List[str]]:
    warnings: List[str] = []
    story: List[Any] = []

    question_id = question.get("question_id") or "unknown"
    story.append(Paragraph(f"Question ID: {html.escape(question_id)}", styles["title"]))

    available_width = LETTER[0] - LEFT_MARGIN - RIGHT_MARGIN
    story.append(_build_metadata_table(question, styles, available_width))
    story.append(Spacer(1, TABLE_TO_QUESTION_SPACING))

    story.append(Paragraph("Question", styles["section_label"]))

    passage_markup, underline_found = inject_underline_markup(
        question.get("passage", ""),
        question.get("underlined_text", ""),
        question.get("underline_detected", False),
    )
    if question.get("underline_detected") and question.get("underlined_text") and not underline_found:
        warnings.append(
            f"Question {question.get('index')}: underline text could not be matched exactly in passage."
        )

    story.append(Paragraph(passage_markup.replace("\n", "<br/>"), styles["body"]))
    story.append(Spacer(1, PASSAGE_TO_STEM_SPACING))

    story.append(
        Paragraph(_markdown_emphasis_to_italics(question.get("question_stem", "")).replace("\n", "<br/>"), styles["body"])
    )

    story.append(Spacer(1, STEM_TO_ANSWER_SPACING))
    story.append(Paragraph("Answer", styles["section_label"]))

    choices = question.get("answer_choices", {})
    for key in ["A", "B", "C", "D"]:
        choice_text = choices.get(key, "")
        story.append(
            Paragraph(
                f"{key}. {_markdown_emphasis_to_italics(choice_text)}".replace("\n", "<br/>"),
                styles["choice"],
            )
        )
        story.append(Spacer(1, CHOICE_SPACING))

    story.append(Spacer(1, AFTER_CHOICES_TO_CORRECT_SPACING))
    correct_answer = question.get("correct_answer", "")
    story.append(Paragraph(f"Correct Answer: {html.escape(correct_answer)}", styles["correct_answer"]))

    story.append(Spacer(1, CORRECT_TO_RATIONALE_SPACING))
    story.append(Paragraph("Rationale", styles["section_label"]))
    _add_rationale_blocks(story, question.get("rationale", ""), styles)

    if include_page_break:
        story.append(PageBreak())

    return story, warnings


def _create_doc(output_path: Path | str) -> BaseDocTemplate:
    doc = BaseDocTemplate(
        str(output_path),
        pagesize=PAGE_SIZE,
        leftMargin=LEFT_MARGIN,
        rightMargin=RIGHT_MARGIN,
        topMargin=TOP_MARGIN,
        bottomMargin=BOTTOM_MARGIN,
    )
    frame = Frame(
        LEFT_MARGIN,
        BOTTOM_MARGIN,
        PAGE_SIZE[0] - LEFT_MARGIN - RIGHT_MARGIN,
        PAGE_SIZE[1] - TOP_MARGIN - BOTTOM_MARGIN,
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
        id="main_frame",
    )
    doc.addPageTemplates([PageTemplate(id="main_template", frames=[frame])])
    return doc


def create_question_pdf(question: Dict[str, Any], output_path: Path) -> List[str]:
    """Generate a single PDF for one normalized question."""
    styles = build_styles()
    doc = _create_doc(output_path)

    story, warnings = _question_story(question, styles, include_page_break=False)
    doc.build(story)
    return warnings


def create_combined_pdf(questions: List[Dict[str, Any]], output_path: Path) -> List[str]:
    """Generate one combined PDF containing all questions."""
    styles = build_styles()
    doc = _create_doc(output_path)

    story: List[Any] = []
    warnings: List[str] = []

    for idx, question in enumerate(questions):
        q_story, q_warnings = _question_story(
            question,
            styles,
            include_page_break=(idx < len(questions) - 1),
        )
        story.extend(q_story)
        warnings.extend(q_warnings)

    doc.build(story)
    return warnings


def create_zip(pdf_paths: List[Path], zip_path: Path) -> Path:
    """Package generated PDFs into one ZIP archive."""
    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        for pdf_path in pdf_paths:
            archive.write(pdf_path, arcname=pdf_path.name)
    return zip_path


def generate_question_pdfs(
    questions: List[Dict[str, Any]],
    output_dir: str | Path,
    create_combined: bool = True,
) -> Dict[str, Any]:
    """Create individual PDFs, ZIP package, and optional combined PDF."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    all_warnings: List[str] = []
    pdf_paths: List[Path] = []

    for idx, question in enumerate(questions, start=1):
        q_index = question.get("index") or idx
        question_id = sanitize_filename(question.get("question_id") or "unknown")
        filename = f"Question_{int(q_index):02d}_{question_id}.pdf"
        pdf_path = output_dir / filename

        q_warnings = create_question_pdf(question, pdf_path)
        all_warnings.extend(q_warnings)
        pdf_paths.append(pdf_path)

    zip_path = output_dir / "sat_questions_individual_pdfs.zip"
    create_zip(pdf_paths, zip_path)

    combined_pdf_path = None
    if create_combined and questions:
        combined_pdf_path = output_dir / "sat_questions_combined.pdf"
        all_warnings.extend(create_combined_pdf(questions, combined_pdf_path))

    return {
        "pdf_paths": pdf_paths,
        "zip_path": zip_path,
        "combined_pdf_path": combined_pdf_path,
        "warnings": all_warnings,
    }


def _run_cli():
    parser = argparse.ArgumentParser(description="Generate SAT question PDFs from JSON.")
    parser.add_argument("input_json", help="Path to input JSON file")
    parser.add_argument("--out", default="output", help="Output directory")
    parser.add_argument(
        "--question-id",
        help="Optional question_id filter for calibration (generates only that question).",
    )
    parser.add_argument(
        "--question-index",
        type=int,
        help="Optional question index filter for calibration (generates only that question).",
    )
    parser.add_argument(
        "--no-combined",
        action="store_true",
        help="Do not generate combined PDF",
    )

    args = parser.parse_args()

    questions, warnings, summary = load_and_validate_json(args.input_json)
    if args.question_id:
        questions = [q for q in questions if (q.get("question_id") or "") == args.question_id]
    if args.question_index is not None:
        questions = [q for q in questions if int(q.get("index", -1)) == int(args.question_index)]
    if not questions:
        raise ValueError("No questions matched the provided --question-id/--question-index filter.")

    result = generate_question_pdfs(
        questions,
        args.out,
        create_combined=not args.no_combined,
    )

    print(f"Loaded questions: {summary['actual_total_questions']}")
    print(f"Generated individual PDFs: {len(result['pdf_paths'])}")
    print(f"ZIP: {result['zip_path']}")
    if result["combined_pdf_path"]:
        print(f"Combined PDF: {result['combined_pdf_path']}")

    all_warnings = warnings + result["warnings"]
    if all_warnings:
        print("Warnings:")
        for warning in all_warnings:
            print(f"- {warning}")


if __name__ == "__main__":
    _run_cli()

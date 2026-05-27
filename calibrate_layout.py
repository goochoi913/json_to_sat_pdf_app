"""Generate calibration PDF and compare layout metrics to original reference PDF."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, Any, Tuple

import fitz
from PIL import Image

from json_loader import load_and_validate_json
from pdf_generator import generate_question_pdfs
from styles import (
    BODY_FONT_SIZE,
    BODY_LEADING,
    LEFT_MARGIN,
    PAGE_SIZE,
    RIGHT_MARGIN,
    TABLE_COL_WIDTHS,
    TABLE_WIDTH,
    TITLE_FONT,
    TITLE_FONT_SIZE,
    TITLE_LEADING,
    TOP_MARGIN,
)


def _find_page_with_question(pdf_path: Path, question_id: str) -> tuple[int, fitz.Page]:
    doc = fitz.open(pdf_path)
    for idx, page in enumerate(doc):
        if question_id in page.get_text():
            return idx, page
    return 0, doc[0]


def _render_page_png(pdf_path: Path, page_index: int, png_path: Path, dpi: int) -> None:
    doc = fitz.open(pdf_path)
    page = doc[page_index]
    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    pix.save(str(png_path))


def _search_first(page: fitz.Page, text: str) -> Tuple[float, float, float, float] | None:
    rects = page.search_for(text)
    if not rects:
        return None
    rect = rects[0]
    return rect.x0, rect.y0, rect.x1, rect.y1


def _first_passage_line_bbox(page: fitz.Page) -> Tuple[float, float, float, float] | None:
    d = page.get_text("dict")
    question_seen = False
    for block in d.get("blocks", []):
        for line in block.get("lines", []):
            text = "".join(span.get("text", "") for span in line.get("spans", [])).strip()
            if not text:
                continue
            if text == "Question":
                question_seen = True
                continue
            if question_seen and not text.startswith("Which choice best"):
                x0, y0, x1, y1 = line["bbox"]
                return x0, y0, x1, y1
    return None


def _collect_metrics(page: fitz.Page, question_id: str) -> Dict[str, Any]:
    return {
        "page_size": (page.rect.width, page.rect.height),
        "title_bbox": _search_first(page, f"Question ID: {question_id}"),
        "assessment_bbox": _search_first(page, "Assessment"),
        "question_label_bbox": _search_first(page, "Question"),
        "answer_label_bbox": _search_first(page, "Answer"),
        "correct_answer_bbox": _search_first(page, "Correct Answer:"),
        "rationale_label_bbox": _search_first(page, "Rationale"),
        "first_passage_line_bbox": _first_passage_line_bbox(page),
    }


def _print_metrics(label: str, metrics: Dict[str, Any]) -> None:
    print(f"\n[{label}]")
    for key, value in metrics.items():
        if value is None:
            print(f"  {key}: None")
        elif isinstance(value, tuple):
            print(f"  {key}: {tuple(round(v, 2) for v in value)}")
        else:
            print(f"  {key}: {value}")


def _save_side_by_side(original_png: Path, generated_png: Path, out_png: Path) -> None:
    left = Image.open(original_png)
    right = Image.open(generated_png)

    max_h = max(left.height, right.height)
    total_w = left.width + right.width
    canvas = Image.new("RGB", (total_w, max_h), "white")
    canvas.paste(left, (0, 0))
    canvas.paste(right, (left.width, 0))
    canvas.save(out_png)


def main() -> None:
    parser = argparse.ArgumentParser(description="Calibrate generated PDF layout against original PDF.")
    parser.add_argument("--json", required=True, help="Path to question JSON source")
    parser.add_argument("--original", required=True, help="Path to original reference PDF")
    parser.add_argument("--out", default="output/calibration", help="Output directory")
    parser.add_argument("--question-id", default="2af2016f", help="Question ID to calibrate")
    parser.add_argument("--dpi", type=int, default=200, help="PNG render DPI")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    questions, _, summary = load_and_validate_json(args.json)
    filtered = [q for q in questions if (q.get("question_id") or "") == args.question_id]
    if not filtered:
        raise ValueError(f"Question ID {args.question_id} not found in JSON.")

    generation = generate_question_pdfs(filtered, out_dir, create_combined=True)
    generated_pdf = generation["pdf_paths"][0]

    original_pdf = Path(args.original)

    orig_idx, orig_page = _find_page_with_question(original_pdf, args.question_id)
    gen_idx, gen_page = _find_page_with_question(generated_pdf, args.question_id)

    original_png = out_dir / "original_page.png"
    generated_png = out_dir / "generated_page.png"
    side_by_side_png = out_dir / "comparison_side_by_side.png"

    _render_page_png(original_pdf, orig_idx, original_png, args.dpi)
    _render_page_png(generated_pdf, gen_idx, generated_png, args.dpi)
    _save_side_by_side(original_png, generated_png, side_by_side_png)

    original_metrics = _collect_metrics(orig_page, args.question_id)
    generated_metrics = _collect_metrics(gen_page, args.question_id)

    print(f"Loaded questions from JSON: {summary['actual_total_questions']}")
    print(f"Calibration question ID: {args.question_id}")
    print(f"Generated PDF: {generated_pdf}")
    print(f"Original PNG: {original_png}")
    print(f"Generated PNG: {generated_png}")
    print(f"Side-by-side PNG: {side_by_side_png}")

    _print_metrics("original", original_metrics)
    _print_metrics("generated", generated_metrics)

    print("\n[styles]")
    print(f"  page_size: {PAGE_SIZE}")
    print(f"  margins (L/R/T): {LEFT_MARGIN}/{RIGHT_MARGIN}/{TOP_MARGIN}")
    print(f"  title font/size/leading: {TITLE_FONT}/{TITLE_FONT_SIZE}/{TITLE_LEADING}")
    print(f"  body font/leading: {BODY_FONT_SIZE}/{BODY_LEADING}")
    print(f"  table width: {TABLE_WIDTH}")
    print(f"  table col widths: {[round(v, 2) for v in TABLE_COL_WIDTHS]}")


if __name__ == "__main__":
    main()

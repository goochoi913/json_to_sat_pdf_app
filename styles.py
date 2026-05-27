"""Styling constants and paragraph styles for SAT JSON -> PDF generation."""

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet

# Page setup (reference-like SAT sheet geometry)
PAGE_SIZE = LETTER
PAGE_WIDTH, PAGE_HEIGHT = LETTER
LEFT_MARGIN = 0.25 * 72
RIGHT_MARGIN = 20
TOP_MARGIN = 24
BOTTOM_MARGIN = 0.35 * 72

# Color palette
PAGE_BACKGROUND = colors.white
TEXT_COLOR = colors.black
TABLE_HEADER_BG = colors.HexColor("#333333")
TABLE_HEADER_TEXT = colors.white
TABLE_BORDER = colors.HexColor("#B8B8B8")
DIFFICULTY_FILLED = colors.HexColor("#222222")
DIFFICULTY_EMPTY = colors.white

# Typography
FONT_FAMILY = "Helvetica"
FONT_FAMILY_BOLD = "Helvetica-Bold"

# Title block (controls "Question ID: ...")
TITLE_FONT = FONT_FAMILY_BOLD
TITLE_FONT_SIZE = 13.2
TITLE_SIZE = TITLE_FONT_SIZE
TITLE_LEADING = 15.2
TITLE_TO_TABLE_SPACING = 12

# Metadata table typography and box sizing
TABLE_X = LEFT_MARGIN
TABLE_WIDTH = PAGE_WIDTH - LEFT_MARGIN - RIGHT_MARGIN
TABLE_COL_WIDTHS = [TABLE_WIDTH * 0.2] * 5
TABLE_HEADER_FONT_SIZE = 7.7
TABLE_BODY_FONT_SIZE = 7.9
META_HEADER_SIZE = TABLE_HEADER_FONT_SIZE
META_BODY_SIZE = TABLE_BODY_FONT_SIZE
TABLE_HEADER_HEIGHT = 20
TABLE_BODY_HEIGHT = 41
TABLE_HEADER_ROW_HEIGHT = TABLE_HEADER_HEIGHT
TABLE_BODY_ROW_HEIGHT = TABLE_BODY_HEIGHT
TABLE_CELL_PADDING = 6.7
TABLE_CELL_LEFT_PADDING = TABLE_CELL_PADDING
TABLE_CELL_RIGHT_PADDING = TABLE_CELL_PADDING
TABLE_CELL_TOP_PADDING = 5.2
TABLE_CELL_BOTTOM_PADDING = 5.2
TABLE_BORDER_WIDTH = 0.6
TABLE_HEADER_VALIGN = "MIDDLE"
TABLE_BODY_VALIGN = "TOP"

# Section labels ("Question", "Answer", "Rationale")
SECTION_LABEL_FONT_SIZE = 8.7
SECTION_LABEL_SIZE = SECTION_LABEL_FONT_SIZE
SECTION_LABEL_LEADING = 10.9
SECTION_LABEL_SPACE_AFTER = 2.3

# Body text (passage, stem, answer choices, rationale)
BODY_FONT_SIZE = 9.1
BODY_SIZE = BODY_FONT_SIZE
BODY_LEADING = 14.25
BODY_SPACE_AFTER = 1.8
CHOICE_BODY_SPACE_AFTER = 1.2

# Correct answer line
CORRECT_ANSWER_SIZE = 8.8
CORRECT_ANSWER_LEADING = 11.2
CORRECT_ANSWER_SPACE_AFTER = 5.0

# Rationale text
RATIONALE_FONT_SIZE = BODY_FONT_SIZE
RATIONALE_LEADING = BODY_LEADING
PARAGRAPH_SPACING = 8.0

# Vertical spacing between content blocks
TABLE_TO_QUESTION_SPACING = 17
PASSAGE_TO_STEM_SPACING = 6.2
STEM_TO_ANSWER_SPACING = 16
ANSWER_CHOICE_SPACING = 7.8
CHOICE_SPACING = ANSWER_CHOICE_SPACING
AFTER_CHOICES_TO_CORRECT_SPACING = 16
CORRECT_TO_RATIONALE_SPACING = 12
RATIONALE_PARAGRAPH_SPACING = PARAGRAPH_SPACING

# Difficulty cell bars
DIFFICULTY_BAR_WIDTH = 104
DIFFICULTY_BAR_HEIGHT = 8
DIFFICULTY_BAR_GAP = 2
DIFFICULTY_BAR_STROKE_WIDTH = 0.6
DIFFICULTY_TEXT_TO_BARS_SPACING = 2

DIFFICULTY_LEVELS = {"EASY": 1, "MEDIUM": 2, "HARD": 3}


def build_styles():
    """Build and return paragraph styles used in PDF rendering."""
    base = getSampleStyleSheet()

    styles = {
        "title": ParagraphStyle(
            "Title",
            parent=base["Normal"],
            fontName=TITLE_FONT,
            fontSize=TITLE_SIZE,
            leading=TITLE_LEADING,
            textColor=TEXT_COLOR,
            spaceAfter=TITLE_TO_TABLE_SPACING,
        ),
        "meta_header": ParagraphStyle(
            "MetaHeader",
            parent=base["Normal"],
            fontName=FONT_FAMILY_BOLD,
            fontSize=META_HEADER_SIZE,
            leading=META_HEADER_SIZE + 1.2,
            textColor=TABLE_HEADER_TEXT,
        ),
        "meta_body": ParagraphStyle(
            "MetaBody",
            parent=base["Normal"],
            fontName=FONT_FAMILY,
            fontSize=META_BODY_SIZE,
            leading=META_BODY_SIZE + 1.9,
            textColor=TEXT_COLOR,
        ),
        "section_label": ParagraphStyle(
            "SectionLabel",
            parent=base["Normal"],
            fontName=FONT_FAMILY_BOLD,
            fontSize=SECTION_LABEL_SIZE,
            leading=SECTION_LABEL_LEADING,
            textColor=TEXT_COLOR,
            spaceAfter=SECTION_LABEL_SPACE_AFTER,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontName=FONT_FAMILY,
            fontSize=BODY_SIZE,
            leading=BODY_LEADING,
            textColor=TEXT_COLOR,
            spaceAfter=BODY_SPACE_AFTER,
        ),
        "choice": ParagraphStyle(
            "Choice",
            parent=base["Normal"],
            fontName=FONT_FAMILY,
            fontSize=BODY_SIZE,
            leading=BODY_LEADING,
            leftIndent=0,
            textColor=TEXT_COLOR,
            spaceAfter=CHOICE_BODY_SPACE_AFTER,
        ),
        "correct_answer": ParagraphStyle(
            "CorrectAnswer",
            parent=base["Normal"],
            fontName=FONT_FAMILY_BOLD,
            fontSize=CORRECT_ANSWER_SIZE,
            leading=CORRECT_ANSWER_LEADING,
            textColor=TEXT_COLOR,
            spaceAfter=CORRECT_ANSWER_SPACE_AFTER,
        ),
        "rationale": ParagraphStyle(
            "Rationale",
            parent=base["Normal"],
            fontName=FONT_FAMILY,
            fontSize=RATIONALE_FONT_SIZE,
            leading=RATIONALE_LEADING,
            textColor=TEXT_COLOR,
            spaceAfter=BODY_SPACE_AFTER,
        ),
        "difficulty_text": ParagraphStyle(
            "DifficultyText",
            parent=base["Normal"],
            fontName=FONT_FAMILY,
            fontSize=META_BODY_SIZE,
            leading=META_BODY_SIZE + 1,
            textColor=TEXT_COLOR,
        ),
    }
    return styles

# SAT JSON to PDF (Local App)

This local-only Python app converts SAT Reading and Writing question JSON files into **individual PDF files** (one PDF per question), and packages them into a ZIP.

## Project Folder

`/Users/goomacbook/Documents/Projects/json_to_sat_pdf_app`

## Install

```bash
cd /Users/goomacbook/Documents/Projects/json_to_sat_pdf_app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run Streamlit App

```bash
cd /Users/goomacbook/Documents/Projects/json_to_sat_pdf_app
streamlit run app.py
```

## Streamlit Workflow

1. Upload a SAT question JSON file.
2. Review validation summary and warnings.
3. Click **Generate PDFs**.
4. Download `sat_questions_individual_pdfs.zip`.
5. Optionally download `sat_questions_combined.pdf`.

Generated files are also saved under:

`/Users/goomacbook/Documents/Projects/json_to_sat_pdf_app/output/run_YYYYMMDD_HHMMSS/`

## CLI Mode (Optional)

```bash
cd /Users/goomacbook/Documents/Projects/json_to_sat_pdf_app
python3 pdf_generator.py "/path/to/input.json" --out output
```

Disable combined PDF:

```bash
python3 pdf_generator.py "/path/to/input.json" --out output --no-combined
```

Single-question calibration (helpful for visual matching to original PDF):

```bash
python3 pdf_generator.py "/path/to/input.json" --out output/calibration --question-id 2af2016f
```

You can also filter by numeric question index:

```bash
python3 pdf_generator.py "/path/to/input.json" --out output/calibration --question-index 1
```

Layout calibration against original PDF (renders side-by-side PNGs and prints coordinates):

```bash
python3 calibrate_layout.py \
  --json "/path/to/input.json" \
  --original "/path/to/original.pdf" \
  --out output/calibration \
  --question-id 2af2016f \
  --dpi 200
```

## JSON Expectations

Primary structure:

- Root `questions` list (required)
- Per question:
  - `question_id`
  - `metadata` (`assessment`, `test`, `domain`, `skill`, `difficulty`)
  - `passage`
  - `question_stem`
  - `answer_choices` (`A`-`D`)
  - `correct_answer`
  - `rationale`

Tolerated variations:

- Missing `metadata` falls back to `generation_settings` or `global_metadata`.
- Missing `question_difficulty` falls back to `metadata.difficulty`.
- `answer_choices` can be a dict or list and will be normalized to `A`-`D`.
- `total_questions` is informational; actual count uses `len(questions)`.

## Output Naming

Individual PDFs are named:

`Question_[index]_[question_id].pdf`

Example:

`Question_01_fb2fb5a3.pdf`

ZIP archive name:

`sat_questions_individual_pdfs.zip`

## Underline Matching Behavior

When `underline_detected` is true and `underlined_text` is non-empty:

1. The app tries first exact match in passage.
2. If not found, it tries whitespace-normalized matching.
3. If still not found, the PDF is still generated without underline and a warning appears in UI/CLI.

Only the first matched segment is underlined.

## Known Limitations

- Italics support is basic (`*italic*` / `_italic_` markdown-style spans).
- If complex inline styling appears in source JSON, it may render as plain text.
- The metadata table is fixed on each question start; continuation pages for long text do not repeat the table.
- PDF style is tuned to match provided references and may need minor adjustments for unusual content length.

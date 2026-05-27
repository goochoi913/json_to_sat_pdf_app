"""Streamlit app for converting SAT question JSON files into individual PDFs."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import streamlit as st

from json_loader import load_json_bytes, validate_and_normalize
from pdf_generator import generate_question_pdfs

PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_ROOT = PROJECT_ROOT / "output"

st.set_page_config(page_title="SAT JSON to PDF", layout="centered")
st.title("SAT JSON to Individual PDFs")
st.caption("Local-only converter: one PDF per SAT Reading/Writing question + ZIP package")

uploaded_file = st.file_uploader("Upload SAT question JSON", type=["json"])

if uploaded_file is not None:
    try:
        payload = load_json_bytes(uploaded_file.getvalue())
        questions, warnings, summary = validate_and_normalize(payload)

        st.subheader("Validation Summary")
        st.write(
            {
                "source_file": summary.get("source_file"),
                "generation_version": summary.get("generation_version"),
                "declared_total_questions": summary.get("declared_total_questions"),
                "actual_total_questions": summary.get("actual_total_questions"),
            }
        )

        if warnings:
            st.warning("Validation warnings were found. PDFs can still be generated.")
            for warning in warnings:
                st.write(f"- {warning}")
        else:
            st.success("No validation warnings.")

        create_combined = st.checkbox("Also generate combined PDF (optional)", value=True)

        if st.button("Generate PDFs", type="primary"):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            run_output = OUTPUT_ROOT / f"run_{timestamp}"
            run_output.mkdir(parents=True, exist_ok=True)

            result = generate_question_pdfs(
                questions,
                output_dir=run_output,
                create_combined=create_combined,
            )

            all_warnings = warnings + result["warnings"]

            st.success(f"Generated {len(result['pdf_paths'])} individual PDFs.")
            st.subheader("Generated Files")
            for path in result["pdf_paths"]:
                st.write(f"- {path.name}")

            zip_path = result["zip_path"]
            with open(zip_path, "rb") as handle:
                st.download_button(
                    label="Download ZIP",
                    data=handle.read(),
                    file_name=zip_path.name,
                    mime="application/zip",
                )

            combined_pdf_path = result.get("combined_pdf_path")
            if combined_pdf_path:
                with open(combined_pdf_path, "rb") as handle:
                    st.download_button(
                        label="Download Combined PDF",
                        data=handle.read(),
                        file_name=combined_pdf_path.name,
                        mime="application/pdf",
                    )

            if all_warnings:
                st.warning("Generation completed with warnings.")
                for warning in all_warnings:
                    st.write(f"- {warning}")

            st.caption(f"Output folder: {run_output}")

    except Exception as exc:  # pylint: disable=broad-except
        st.error(f"Failed to process JSON: {exc}")
else:
    st.info("Upload a JSON file to begin.")

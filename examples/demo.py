"""Run from any directory after installing llm-document-privacy."""
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document
from openpyxl import Workbook
from pypdf import PdfReader

from llm_document_privacy import export, restore, summary


def demo(root):
    sample = "Demo Ada ada@example.org 12.345.678-5"
    terms = root / "terms.txt"
    terms.write_text("Ada\n", encoding="utf-8")
    doc = Document()
    doc.add_paragraph(sample)
    doc.save(root / "input.docx")
    book = Workbook()
    book.active["A1"] = sample
    book.save(root / "input.xlsx")
    print(summary(sample, terms=["Ada"], detect=["rut"]))
    for kind in ("docx", "xlsx"):
        pdf = root / f"{kind}.pdf"
        export(root / f"input.{kind}", pdf, terms=terms, detect=["rut"])
        draft = PdfReader(pdf).pages[0].extract_text().strip()
        if draft != "Demo [REDACTED] [REDACTED] [REDACTED]":
            raise RuntimeError("Unexpected output")
        print(kind, draft)
    masked = root / "draft.txt"
    mapping = root / "private.json"
    restored = root / "restored.txt"
    export(root / "input.docx", masked, terms=terms, detect=["rut"], mapping=mapping)
    restore(masked, restored, mapping)
    if restored.read_text(encoding="utf-8") != sample:
        raise RuntimeError("Restore failed")
    print("Local round trip OK")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        demo(Path(directory))

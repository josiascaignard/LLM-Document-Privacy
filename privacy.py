"""Compatibility entry point for source checkouts."""
from llm_document_privacy.cli import main
from llm_document_privacy.core import export, extract_pdf, mask, restore

if __name__ == "__main__":
    main()

"""Create a local text draft for human review."""
import argparse
import logging
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata

from detectors import card_spans, phone_spans, rut_spans

VERSION = "0.2.0"
DETECTORS = {"rut": rut_spans, "phone": phone_spans, "card": card_spans}
LOCAL = r"[\w.!#$%&'*+/=?^_`{|}~-]"
# Only try at the start of a local part, even on long unbroken PDF text.
EMAIL = rf"(?<!{LOCAL}){LOCAL}+@[\w-]+(?:\.[\w-]+)+"


def mask(text, terms=(), detect=()):
    normalize = lambda s: unicodedata.normalize("NFKC", s)
    words = {normalize(t).strip() for t in terms} - {""}
    text = normalize(text)
    spans = [m.span() for m in re.finditer(EMAIL, text)]
    for name in set(detect):
        spans.extend(DETECTORS[name](text))
    for word in words:
        pattern = r"(?=(" + re.escape(word) + "))"
        spans.extend(m.span(1) for m in re.finditer(pattern, text, re.I))
    spans.sort()
    parts, end = [], 0
    for start, stop in spans:
        if start >= end:
            parts.extend((text[end:start], "[REDACTED]"))
        end = max(end, stop)
    return "".join(parts) + text[end:]


def extract_pdf(source):
    from pypdf import PdfReader
    reader = PdfReader(source)
    if reader.is_encrypted or not len(reader.pages):
        raise ValueError
    pages = []
    for page in reader.pages:
        text = page.extract_text()
        if not text.strip():
            raise ValueError
        pages.append(text)
    return "\n\n".join(pages)


def export(source, output, terms=None, detect=()):
    if output.suffix.lower() != ".txt":
        raise ValueError
    words = terms.read_text(encoding="utf-8-sig").splitlines() if terms else []
    draft = mask(extract_pdf(source), words, detect)
    # Publish only after a successful close. link() never replaces a destination.
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=output.parent, delete_on_close=False
    ) as stream:
        stream.write(draft)
        stream.close()
        os.link(stream.name, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--terms", type=Path)
    parser.add_argument("--detect", choices=DETECTORS, action="append", default=[],
                        help="Enable an extra detector. Repeat for multiple types.")
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    try:
        export(args.source, args.output, args.terms, args.detect)
    except FileExistsError:
        sys.exit("Output already exists. Choose a new .txt path.")
    except Exception:
        sys.exit("Export failed. Check PDF text, encryption, terms and output path. Discard partial output.")
    print("Review the text locally before sharing. The original PDF is unchanged.")


if __name__ == "__main__":
    main()

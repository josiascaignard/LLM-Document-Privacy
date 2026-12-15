"""Create a local text draft for human review."""
import argparse
import hashlib
import json
import logging
import secrets
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata

from .detectors import card_spans, phone_spans, rut_spans

VERSION = "0.6.0"
DETECTORS = {"rut": rut_spans, "phone": phone_spans, "card": card_spans}
LOCAL = r"[\w.!#$%&'*+/=?^_`{|}~-]"
# Only try at the start of a local part, even on long unbroken PDF text.
EMAIL = rf"(?<!{LOCAL}){LOCAL}+@[\w-]+(?:\.[\w-]+)+"


def mask(text, terms=(), detect=(), *, replacements=None):
    normalize = lambda s: unicodedata.normalize("NFKC", s)
    words = {normalize(t).strip() for t in terms} - {""}
    text = normalize(text)
    spans = [m.span() for m in re.finditer(EMAIL, text)]
    for name in set(detect):
        spans.extend(DETECTORS[name](text))
    for word in words:
        pattern = r"(?=(" + re.escape(word) + "))"
        spans.extend(m.span(1) for m in re.finditer(pattern, text, re.I))
    merged = []
    for start, stop in sorted(spans):
        if merged and start < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], stop)
        else:
            merged.append([start, stop])
    parts, end = [], 0
    for start, stop in merged:
        token = "[REDACTED]"
        if replacements is not None:
            value = text[start:stop]
            if value not in replacements:
                token = "[PRIVATE-" + secrets.token_hex(16) + "]"
                if token in text or token in replacements.values():
                    raise ValueError
                replacements[value] = token
            token = replacements[value]
        parts.extend((text[end:start], token))
        end = stop
    return "".join(parts) + text[end:]


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def restore(source, output, mapping):
    draft = source.read_bytes().decode("utf-8")
    data = json.loads(mapping.read_text(encoding="utf-8"))
    if data["format"] != 1 or data["draft"] != digest(draft):
        raise ValueError
    values = data["values"]
    restored = re.sub(r"\[PRIVATE-[a-f0-9]{32}\]",
                      lambda m: values.get(m.group(), m.group()), draft)
    if digest(restored) != data["original"]:
        raise ValueError
    publish(output, restored)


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


def extract(source):
    suffix = source.suffix.lower()
    if suffix == ".pdf":
        return extract_pdf(source)
    if suffix == ".docx":
        from .word import extract_docx
        return extract_docx(source)
    if suffix == ".xlsx":
        from .sheets import extract_xlsx
        return extract_xlsx(source)
    raise ValueError("Unsupported file type")


def export(source, output, terms=None, detect=(), mapping=None):
    if output.suffix.lower() not in (".txt", ".pdf"):
        raise ValueError
    words = terms.read_text(encoding="utf-8-sig").splitlines() if terms else []
    text = extract(source)
    replacements = {} if mapping else None
    draft = mask(text, words, detect, replacements=replacements)
    if output.suffix.lower() == ".pdf":
        if mapping:
            raise ValueError
        from .pdf_output import render
        draft = render(draft)
    if mapping:
        if mapping.suffix.lower() != ".json":
            raise ValueError
        if output.exists() or output.is_symlink():
            raise FileExistsError
        data = {"format": 1, "draft": digest(draft),
                "original": digest(unicodedata.normalize("NFKC", text)),
                "values": {v: k for k, v in replacements.items()}}
        publish(mapping, json.dumps(data, ensure_ascii=False))
    publish(output, draft)


def publish(output, draft):
    # Publish only after a successful close. link() never replaces a destination.
    with tempfile.NamedTemporaryFile(
        mode="wb", dir=output.parent, delete_on_close=False
    ) as stream:
        stream.write(draft.encode("utf-8") if isinstance(draft, str) else draft)
        stream.close()
        os.link(stream.name, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("source", type=Path, help="PDF, DOCX, XLSX or a draft for --restore")
    parser.add_argument("output", type=Path, help="New .txt or text-only .pdf file")
    parser.add_argument("--terms", type=Path)
    parser.add_argument("--detect", choices=DETECTORS, action="append", default=[],
                        help="Enable an extra detector. Repeat for multiple types.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--map", type=Path, help="Save sensitive plaintext JSON for reversal.")
    mode.add_argument("--restore", type=Path, help="Restore unchanged draft using local JSON.")
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    try:
        if args.restore:
            if args.terms or args.detect or args.output.suffix.lower() != ".txt":
                raise ValueError
            restore(args.source, args.output, args.restore)
            print("Restored sensitive text. Keep it private.")
            return
        if args.map:
            print("Keep the plaintext JSON private, even if export fails.", file=sys.stderr)
        export(args.source, args.output, args.terms, args.detect, args.map)
    except FileExistsError:
        sys.exit("Output already exists. Choose a new path.")
    except Exception:
        sys.exit("Operation failed. Check input, options, map and output paths.")
    print("Review the text locally before sharing. The source file is unchanged.")


if __name__ == "__main__":
    main()

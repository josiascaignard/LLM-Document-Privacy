"""Create a local text draft for human review."""
import argparse
from array import array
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

from .detectors import card_spans, compact_rut_spans, phone_spans, rut_spans

VERSION = "0.9.0"
DETECTORS = {
    "rut": rut_spans,
    "rut-compact": compact_rut_spans,
    "phone": phone_spans,
    "card": card_spans,
}
LOCAL = r"[\w.!#$%&'*+/=?^_`{|}~-]"
# Only try at the start of a local part, even on long unbroken PDF text.
EMAIL = (rf"(?<!{LOCAL}){LOCAL}+\s*@\s*[\w-]+"
         r"(?:\.(?:[ \t]*\r?\n[ \t]*)?[\w-]+)+")
IGNORED = "\u00ad\u200b\u2060\ufeff"
REMOVE_BREAKS = str.maketrans("", "", IGNORED)


TOKEN = re.compile(r"\[PRIVATE-[a-f0-9]{32}\]")


def _scan(text, terms, detect):
    def normalize(value):
        return unicodedata.normalize("NFKC", value)

    if isinstance(terms, str):
        terms = [terms]
    if isinstance(detect, str):
        detect = [detect]
    words = {normalize(t).translate(REMOVE_BREAKS).strip() for t in terms} - {""}
    original = normalize(text)
    text = original.translate(REMOVE_BREAKS) if any(c in original for c in IGNORED) else original
    spans = [m.span() for m in re.finditer(EMAIL, text)]
    counts = {"email": len(spans)}
    for name in sorted(set(detect)):
        before = len(spans)
        spans.extend(DETECTORS[name](text))
        counts[name] = len(spans) - before
    before = len(spans)
    for word in words:
        literal = r"\s+".join(re.escape(part) for part in word.split())
        pattern = r"(?=(" + literal + "))"
        spans.extend(m.span(1) for m in re.finditer(pattern, text, re.I))
    counts["terms"] = len(spans) - before
    merged = []
    for start, stop in sorted(spans):
        if merged and start < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], stop)
        else:
            merged.append([start, stop])
    counts["regions"] = len(merged)
    # Match on a simplified copy but replace spans in the normalized original.
    if merged and len(text) != len(original):
        positions = array("Q", (i for i, char in enumerate(original) if char not in IGNORED))
        merged = [(positions[a], positions[b - 1] + 1) for a, b in merged]
    return original, merged, counts


def summary(text, terms=(), detect=()):
    """Count matches by rule and distinct regions without returning source text."""
    return _scan(text, terms, detect)[2]


def mask(text, terms=(), detect=(), *, replacements=None):
    """Mask overlapping matches, optionally collecting a private plaintext map."""
    text, merged, _ = _scan(text, terms, detect)
    if replacements is not None:
        reserved = set(TOKEN.findall(text))
        reserved.update(replacements.values())
    parts, end = [], 0
    for start, stop in merged:
        token = "[REDACTED]"
        if replacements is not None:
            value = text[start:stop]
            if value not in replacements:
                token = "[PRIVATE-" + secrets.token_hex(16) + "]"
                if token in reserved:
                    raise ValueError
                reserved.add(token)
                replacements[value] = token
            token = replacements[value]
        parts.extend((text[end:start], token))
        end = stop
    return "".join(parts) + text[end:]


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def restore(source, output, mapping):
    source, output, mapping = Path(source), Path(output), Path(mapping)
    if output.suffix.lower() != ".txt":
        raise ValueError("Restore requires a TXT destination")
    draft = source.read_bytes().decode("utf-8")
    data = json.loads(mapping.read_text(encoding="utf-8"))
    if data["format"] != 1 or data["draft"] != digest(draft):
        raise ValueError
    values = data["values"]
    restored = TOKEN.sub(lambda m: values.get(m.group(), m.group()), draft)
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
    if suffix == ".txt":
        text = source.read_bytes().decode("utf-8-sig")
        if not text.strip() or "\x00" in text:
            raise ValueError("Expected nonempty UTF-8 text")
        return text
    if suffix == ".pdf":
        return extract_pdf(source)
    if suffix == ".docx":
        from .word import extract_docx
        return extract_docx(source)
    if suffix == ".xlsx":
        from .sheets import extract_xlsx
        return extract_xlsx(source)
    raise ValueError("Unsupported file type")


class TermsError(ValueError):
    """The requested filtering rules could not be loaded."""


def read_terms(path):
    if path is None:
        return []
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise TermsError from exc
    words = [line.strip() for line in text.splitlines() if line.strip()]
    if not words or "\x00" in text or any(not word.translate(REMOVE_BREAKS).strip() for word in words):
        raise TermsError
    return words


def export(source, output, terms=None, detect=(), mapping=None):
    source, output = Path(source), Path(output)
    mapping = Path(mapping) if mapping is not None else None
    if output.suffix.lower() not in (".txt", ".pdf"):
        raise ValueError
    words = read_terms(terms)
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
    parser.add_argument("source", type=Path, help="PDF, DOCX, XLSX, UTF-8 TXT or a draft for --restore")
    parser.add_argument("output", type=Path, nargs="?", help="New .txt or text-only .pdf file")
    parser.add_argument("--terms", type=Path)
    parser.add_argument("--detect", choices=DETECTORS, action="append", default=[],
                        help="Enable an extra detector. Repeat for multiple types.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--summary", action="store_true", help="Print counts only. Omit output.")
    mode.add_argument("--map", type=Path, help="Save sensitive plaintext JSON for reversal.")
    mode.add_argument("--restore", type=Path, help="Restore unchanged draft using local JSON.")
    args = parser.parse_args()
    if args.summary == bool(args.output):
        parser.error("Provide an output path or select --summary without an output.")
    logging.disable(logging.CRITICAL)
    try:
        if args.summary:
            terms = read_terms(args.terms)
            print(json.dumps(summary(extract(args.source), terms, args.detect)))
            return
        if args.restore:
            if args.terms or args.detect or args.output.suffix.lower() != ".txt":
                raise ValueError
            restore(args.source, args.output, args.restore)
            print("Restored sensitive text. Keep it private.")
            return
        if args.map:
            print("Keep the plaintext JSON private, even if export fails.", file=sys.stderr)
        export(args.source, args.output, args.terms, args.detect, args.map)
    except TermsError:
        sys.exit("Check --terms. Use a readable UTF-8 file with at least one nonempty term.")
    except FileExistsError:
        sys.exit("Output already exists. Choose a new path.")
    except Exception:
        sys.exit("Operation failed. Check input, options, map and output paths.")
    print("Review the text locally before sharing. The source file is unchanged.")


if __name__ == "__main__":
    main()

"""Prepare a local document draft for human review."""
import argparse
import json
import logging
from pathlib import Path
import sys
import warnings

from .core import DETECTORS, VERSION, TermsError, export, extract, read_terms, restore, summary


class PrivateParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse may include arbitrary argument values or private paths.
        self.print_usage(sys.stderr)
        self.exit(2, "Invalid arguments. Use --help to check options.\n")


def main():
    parser = PrivateParser(description=__doc__, allow_abbrev=False)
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
    previous_level = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        with warnings.catch_warnings(record=True) as caught:
            try:
                run(args)
            finally:
                if caught:
                    print("Reader warning. Check the original for omitted or altered data.",
                          file=sys.stderr)
    finally:
        logging.disable(previous_level)


def run(args):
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
    except UnicodeEncodeError:
        sys.exit("Cannot encode this document. Try a .txt destination.")
    except Exception:
        sys.exit("Operation failed. Check input, options, map and output paths.")
    print("Review the text locally before sharing. The source file is unchanged.")


if __name__ == "__main__":
    main()

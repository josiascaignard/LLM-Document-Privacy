# LLM Document Privacy

[![Synthetic document tests](https://github.com/josiascaignard/LLM-Document-Privacy/actions/workflows/tests.yml/badge.svg)](https://github.com/josiascaignard/LLM-Document-Privacy/actions/workflows/tests.yml)
[Descargar / Download](https://github.com/josiascaignard/LLM-Document-Privacy/releases/latest) · [Guía en español](GUIA.md) · [Format reference](docs/formats.md) · [Contribute](CONTRIBUTING.md)

Prepare a local copy of document text for **human review before sharing it with an LLM**.
Read PDF, DOCX, XLSX or UTF-8 TXT. Write a text file or a new text-only PDF.
Processing runs locally without a model, API key or upload.

Prepara un borrador local de PDF, Word, Excel o texto para revisarlo antes de usar
un modelo. [Prueba el ejemplo en español](GUIA.md) con datos ficticios.

| Input | Output with the RUT filter and “Ana Pérez” in the terms file |
| --- | --- |
| Ana Pérez, 12.345.678-5 | `[REDACTED], [REDACTED]` |
| Contact ana@example.org | `Contact [REDACTED]` |

**Review the entire draft.** Names, dates and indirect identifiers can remain.
The output is not a guarantee of anonymity. Keep originals, drafts, terms and
token maps in a private directory outside source control and cloud sync.

## Install and try it

Use Python 3.12 or later on Linux or macOS with a local filesystem that
supports hard links. Installation downloads dependencies. To try it without
your own files, run these commands from the repository root.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/llm-document-privacy --version
.venv/bin/python examples/demo.py
```

The demo generates synthetic Word and Excel inputs, reads back filtered PDFs
and checks local text restoration in a temporary folder. It should end with
`Local round trip OK`. To install without a checkout, download the wheel from
[GitHub Releases](https://github.com/josiascaignard/LLM-Document-Privacy/releases/latest)
and pass its path to pip instead of `.`.

## Review a document

Activate the environment and work in a private folder. Replace `sample.pdf`
with a trusted input. The tool refuses to overwrite existing output files.

```sh
. .venv/bin/activate
cd /path/to/private/folder
printf 'Ana Pérez\n' > terms.txt
llm-document-privacy sample.pdf --summary --terms terms.txt --detect rut
llm-document-privacy sample.pdf review.txt --terms terms.txt --detect rut
```

The first command that reads the PDF prints JSON counts only. Each rule
counts its own matches. `regions` counts the spans after merging overlaps.
Zero matches can also mean a detector missed the data.

| Option | What it does |
| --- | --- |
| Default | Masks common email addresses |
| `--terms terms.txt` | Reads one UTF-8 phrase per line. Matches substrings without regard to case and allows whitespace variations |
| `--detect rut` | Checks Chilean RUTs with a hyphen and a valid check digit |
| `--detect rut-compact` | Checks unpunctuated RUTs, including numeric spreadsheet cells |
| `--detect phone` | Checks common Chilean phone formats and international numbers with + |
| `--detect card` | Checks 13–19 digits with Luhn |
| `--map private.json` | Uses reversible tokens for TXT output and stores sensitive values in **plaintext** |
| `--restore private.json` | Recovers normalized text from the unchanged TXT draft |

Repeat `--detect` to combine rules. The checks can mask unrelated numbers.
See [example commands and limitations](docs/formats.md) for each format.

## What can go wrong?

- **PDF** needs selectable text. No OCR. A new PDF reflows the draft on A4
  and requires Windows-1252 characters. It does not edit the original.
- **Word and Excel** readers extract selected content. Visible layout, hidden
  styles, formulas, dates and leading zeros may differ from the application.
- **Tokens** reveal repetitions. Anyone with the JSON map can read the
  matched data. Never upload it. Model responses cannot be restored.
- **Text** is Unicode-normalized with NFKC. Some line breaks and invisible
  separators are handled, but fragmented identifiers can escape detection.

## Python

```python
from llm_document_privacy import mask, summary

text = "Contact ada@example.org"
assert mask(text) == "Contact [REDACTED]"
assert summary(text)["regions"] == 1
```

[Python examples](docs/python.md) · [Version history](RELEASE.md) · [MIT license](LICENSE)

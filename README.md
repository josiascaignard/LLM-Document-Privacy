# LLM Document Privacy

Local text preparation for LLM workflows. The first prototype reads PDFs with
selectable text and writes a **draft for human review**. It makes no network
requests during processing. No API key or model required.

[Español](#español) · [Example](#example) · [Tests](#tests)

## Example

Use Python 3.12 on Linux or macOS with a local filesystem supporting hard links. Start with a synthetic PDF containing
`Ada ada+demo@example.org OK`. Run from the project folder.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
printf 'Ada\n' > terms.txt
.venv/bin/python privacy.py sample.pdf review.txt --terms terms.txt
```

Expected text is `[REDACTED] [REDACTED] OK`. Omit `--terms` for email filtering
alone. Each nonempty UTF-8 line matches a case-insensitive literal substring.
The tool normalizes Unicode (NFKC) and refuses to overwrite existing files.

**Review every line before sharing.** The original PDF remains sensitive.
Only extracted text goes into the draft. Layout, images and metadata are
not preserved. A scan with a text layer may produce incomplete text.
Encrypted files and pages without extractable text stop the export.
No OCR. Split emails, names, identifiers and contextual clues can survive.
Keep the terms file and output private. Use trusted inputs only.

## Español

Usa Python 3.12 en Linux o macOS con un sistema de archivos local que admita enlaces duros.
Este prototipo prepara texto para revisarlo antes de usarlo con un modelo.
Procesa el PDF localmente y deja el original intacto. Sigue los comandos del
[ejemplo](#example) con un PDF sintético llamado `sample.pdf`.

El programa oculta correos comunes y, opcionalmente, las expresiones de
`terms.txt`, una por línea, sin distinguir mayúsculas. También encuentra
coincidencias dentro de palabras. Elige un nombre nuevo para cada salida.

**Revisa todo el contenido de `review.txt` antes de compartirlo.** Pueden
quedar nombres, identificadores, correos divididos y pistas que permitan
identificar personas. Protege también la lista de términos. Usa solo archivos
de confianza. No hay OCR y la extracción puede perder datos o alterar el orden.
El proceso se detiene ante PDFs cifrados o páginas sin texto extraíble.

## Tests

```sh
.venv/bin/python -m unittest -v
```

Tests generate synthetic documents in a temporary directory. Please use only
fictional examples in issues and pull requests. To add another format, keep
extraction separate from the shared text filter in `privacy.py`.

## Optional detectors / Detectores opcionales

```sh
.venv/bin/python privacy.py sample.pdf extra.txt --detect rut --detect phone --detect card
```

Repeat `--detect` for the categories you want. Combine with `--terms` as needed.
Without these flags only the usual email filter runs. The checks recognize
patterns, not identities. Valid identifiers may be missed and unrelated numbers
may be masked. Always review the output.

Repite `--detect` para cada categoría que quieras ocultar. Puedes combinarlo
con `--terms`. Sin opciones solo se filtran correos comunes.

| Flag | English | Español |
| --- | --- | --- |
| `rut` | Chilean RUT with hyphen and valid check digit | RUT chileno con guion y dígito verificador válido |
| `phone` | Chilean phone numbers and international numbers with + | Teléfonos chilenos e internacionales con + |
| `card` | 13–19 digits passing Luhn | Secuencias de 13 a 19 dígitos que pasan Luhn |

Los detectores pueden omitir datos o marcar números sin relación. Los
dígitos de control no demuestran que un RUT o una tarjeta existan.
Revisa especialmente los números partidos entre líneas.

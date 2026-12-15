# LLM Document Privacy

Local text preparation for LLM workflows. Read PDF, DOCX, XLSX or TXT files
and create a **TXT or PDF draft for human review**. It makes no network
requests during processing. No API key or model required.

[Guía rápida en español](GUIA.md) · [Español](#español) · [Example](#example) · [Tests](#tests)

## Install / Instalación

Python 3.12+, Linux or macOS. From the repository root / Desde la raíz del repositorio

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/llm-document-privacy --version
.venv/bin/llm-document-privacy sample.pdf review.txt --detect rut
```

Alternatively install the wheel from GitHub Releases with pip. The command works
outside the project directory. The original `python privacy.py` entry point
still works in a checkout. Use a private working directory for sensitive files.

También puedes instalar con pip el archivo .whl de esta versión. El comando
funciona fuera del repositorio. Trabaja con documentos sensibles en una
carpeta privada. Revisa el resultado antes de compartirlo.

### Python

```python
from llm_document_privacy import mask

assert mask("Contact ada@example.org") == "Contact [REDACTED]"
assert mask("ID 12.345.678-5", detect=["rut"]) == "ID [REDACTED]"
```

## Count matches / Contar coincidencias

```sh
.venv/bin/llm-document-privacy sample.pdf --summary --detect rut --terms terms.txt
```

Print JSON counts without writing a draft. Each rule counts its matches.
`regions` counts spans after merging overlaps. Zero matches do not establish
that sharing is safe. This version also speeds up token generation for large
sets of distinct values.

El resumen muestra cantidades sin imprimir el texto ni crear archivos de salida.
Si dos reglas detectan el mismo fragmento, `regions` lo cuenta una vez.
Un resultado de cero no garantiza que el documento esté libre de datos privados.

Run the synthetic demo after installation from the repository root.
Para probar con datos ficticios tras instalar, ejecuta desde el repositorio

```sh
.venv/bin/python examples/demo.py
```

The demo uses a temporary folder and removes it on exit.
La demostración usa una carpeta temporal que se elimina al salir.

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
alone. Each nonempty UTF-8 line matches a case-insensitive substring with flexible whitespace.
The tool normalizes Unicode (NFKC) and refuses to overwrite existing files.

**Review every line before sharing.** The original PDF remains sensitive.
Only extracted text goes into the draft. Layout, images and metadata are
not preserved. A scan with a text layer may produce incomplete text.
Encrypted files and pages without extractable text stop the export.
No OCR. Split emails, names, identifiers and contextual clues can survive.
Keep the terms file and output private. Use trusted inputs only.

## Español

Usa Python 3.12 en Linux o macOS con un sistema de archivos local que admita enlaces duros.
Este prototipo prepara texto de PDF, DOCX, XLSX y TXT para revisarlo antes de usarlo con un modelo.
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
extraction separate from the shared text filter in `llm_document_privacy/core.py`.

## Layout-aware matching / Detección con saltos de línea

The filter now recognizes common invisible separators inside identifiers,
line breaks around @ and after domain dots, spaces around a RUT hyphen,
and parentheses around Chilean area codes. Spaces inside a custom phrase
match runs of whitespace, including line breaks. Review output for missed
matches and unexpected combinations across lines.

El filtro reconoce separadores invisibles frecuentes, algunos saltos de
línea en correos, espacios alrededor del guion del RUT y paréntesis en
códigos de área chilenos. Los espacios en frases personalizadas admiten
saltos de línea. Revisa posibles omisiones y uniones entre líneas.
La restauración conserva el espaciado del texto normalizado.

## UTF-8 text and Chilean identifiers / Texto UTF-8 e identificadores chilenos

```sh
.venv/bin/llm-document-privacy input.txt --summary --detect rut --detect rut-compact
.venv/bin/llm-document-privacy input.txt draft.txt --detect rut --detect rut-compact
```

Read TXT alongside PDF, DOCX and XLSX. UTF-8 byte order marks are removed.
The optional `rut-compact` rule checks eight or nine characters without
punctuation. It can also match unrelated numbers by chance. Enable both
rules for mixed RUT formats. More phone formats with Chilean prefixes are
recognized. An explicitly requested terms file must contain usable UTF-8
terms or the command stops before writing.

Se admite TXT en UTF-8 además de PDF, DOCX y XLSX. Se quita la marca BOM.
La opción `rut-compact` verifica ocho o nueve caracteres sin puntuación.
Puede coincidir por azar con otros números. Activa ambas reglas si conviven
RUT con y sin guion. También se reconocen más teléfonos con prefijo chileno.
Si solicitas una lista de términos y está vacía o es ilegible, la operación
se detiene antes de escribir.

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
| `rut-compact` | Chilean RUT without punctuation | RUT sin puntos ni guion |
| `phone` | Chilean phone numbers and international numbers with + | Teléfonos chilenos e internacionales con + |
| `card` | 13–19 digits passing Luhn | Secuencias de 13 a 19 dígitos que pasan Luhn |

Los detectores pueden omitir datos o marcar números sin relación. Los
dígitos de control no demuestran que un RUT o una tarjeta existan.
Revisa especialmente los números partidos entre líneas.

## Reversible text / Texto reversible

```sh
.venv/bin/python privacy.py sample.pdf draft.txt --terms terms.txt --map private.json
.venv/bin/python privacy.py draft.txt restored.txt --restore private.json
```

**Keep private.json offline and private.** It stores matched values in plaintext.
Use a private directory outside your repository and cloud sync. The map is
written first and can remain if draft creation fails. Only enable this feature
when you need to recover the normalized extracted text. Exact repeats share
a token within one export. Anyone reading the draft can see these repetitions.
Checksums detect accidental changes, not malicious modifications. Use trusted
files only. Edited drafts and model responses cannot be restored. The default
without `--map` remains irreversible masking of matches.

**El mapa private.json contiene los datos detectados sin cifrar.** Guárdalo
fuera del repositorio y de carpetas sincronizadas. Nunca lo envíes al modelo.
Se escribe primero y puede quedar guardado si falla la creación del borrador.
Cada valor idéntico comparte un identificador dentro del archivo, por lo que
las repeticiones son visibles. Solo se recupera el texto extraído y normalizado
del borrador intacto. No se reconstruye el PDF ni se restauran respuestas del
modelo. Las sumas de comprobación detectan cambios accidentales. Usa solo
archivos de confianza. Sin `--map` no se guarda ninguna equivalencia.

## New text-only PDF / PDF nuevo de solo texto

```sh
.venv/bin/python privacy.py sample.pdf review.pdf --terms terms.txt --detect rut
```

A new PDF contains only the filtered text, reflowed on A4. The original
document, formatting, images, links, annotations and metadata are never copied
as PDF objects. Visible text from the original can still contain sensitive
information. Check every page before sharing. Use .txt for reversible tokens
or characters outside Windows-1252. No OCR or layout preservation.

Se genera un PDF A4 nuevo con el texto filtrado. No se importan objetos del
PDF original. Se pierde el formato y pueden cambiar los saltos de línea y
página. El texto puede conservar datos sensibles. Revisa cada página antes
de compartirla. Usa .txt para identificadores reversibles o caracteres fuera
de Windows-1252. No incluye OCR.

## Word and Excel / Word y Excel

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python privacy.py sample.docx word.txt --terms terms.txt
.venv/bin/python privacy.py sample.xlsx sheet.pdf --detect rut --detect phone
```

Use trusted local files. These readers extract selected content for review.
They do not reproduce the Office interface or save edited Office files.

- DOCX reads main paragraphs and tables. Headers, footers, images and text in
  some fields may be absent. Visibility inherited from styles can differ.
- XLSX reads cell values, skips formula cells and explicitly hidden sheets,
  rows and columns. Formatting, filters and display precision may differ.
  Check numeric identifiers, dates and leading zeros manually.

Usa archivos locales de confianza. La salida es un borrador TXT o PDF.
Los originales permanecen intactos.

- DOCX incluye párrafos y tablas del cuerpo. Pueden faltar campos, imágenes,
  encabezados y pies de página. Los estilos pueden ocultar texto que sí se extrae.
- XLSX incluye valores de celdas y omite fórmulas, hojas, filas y columnas
  ocultas explícitamente. Los filtros y formatos de pantalla pueden variar.
  Revisa fechas, identificadores numéricos y ceros iniciales.

[Contributing / Cómo contribuir](CONTRIBUTING.md)

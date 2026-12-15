# Format and filter reference / Referencia de formatos y filtros

[Home / Inicio](../README.md) · [Guía rápida](../GUIA.md)

Run these commands from the repository root after installation.
Ejecuta estos comandos desde la raíz del repositorio tras instalar.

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
.venv/bin/llm-document-privacy sample.pdf extra.txt --detect rut --detect phone --detect card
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
.venv/bin/llm-document-privacy sample.pdf draft.txt --terms terms.txt --map private.json
.venv/bin/llm-document-privacy draft.txt restored.txt --restore private.json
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
.venv/bin/llm-document-privacy sample.pdf review.pdf --terms terms.txt --detect rut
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
.venv/bin/llm-document-privacy sample.docx word.txt --terms terms.txt
.venv/bin/llm-document-privacy sample.xlsx sheet.pdf --detect rut --detect phone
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

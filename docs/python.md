# Python API

Install the package from the [project root](../README.md). These examples
use fictional data and run without a model.

## In memory

```python
from llm_document_privacy import mask, summary

text = "Ana Pérez · ana@example.org · 12.345.678-5"
options = {"terms": ["Ana Pérez"], "detect": ["rut"]}
assert summary(text, **options) == {"email": 1, "rut": 1, "terms": 1, "regions": 3}
assert mask(text, **options) == "[REDACTED] · [REDACTED] · [REDACTED]"
```

`terms` accepts a phrase or iterable of phrases in memory. For file exports
it takes a path to a UTF-8 terms file. `detect` accepts a rule or an iterable
of rules. See the [list of detectors](../README.md#review-a-document).

## Files

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from llm_document_privacy import export, restore

with TemporaryDirectory() as folder:
    root = Path(folder)
    source = root / "demo.txt"
    draft = root / "draft.txt"
    mapping = root / "private.json"
    restored = root / "restored.txt"
    source.write_text("Contact ada@example.org", encoding="utf-8")
    export(source, draft, mapping=mapping)
    assert "ada@example.org" not in draft.read_text(encoding="utf-8")
    restore(draft, restored, mapping)
    assert restored.read_bytes() == source.read_bytes()
```

`export` and `restore` accept paths as strings or Path objects. They write
new files and return None. An existing output raises FileExistsError.
The JSON map is written first and may remain if publishing the draft fails.
Keep it private. Use trusted local inputs and handle parser exceptions
without logging sensitive paths or document contents.

Restoration checks the draft and reconstructed text against the digests in
the map. This catches accidental changes. It does not authenticate the map.
Restoration recovers NFKC-normalized text, not original file bytes in general.

## Diagnostics

The CLI replaces parser warnings with a general notice. Library integrations
must manage logging, warnings and exceptions themselves. Spreadsheet readers
can include cell values in warnings. Avoid persisting raw diagnostics in shared
logs, including in test fixtures and issue reports.

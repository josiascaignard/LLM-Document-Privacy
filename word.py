"""Read paragraphs and tables from the main DOCX story."""
from docx import Document
from docx.table import Table
from docx.text.run import Run


def blocks(container):
    for item in container.iter_inner_content():
        if isinstance(item, Table):
            seen = set()
            for row in item.rows:
                for cell in row.cells:
                    if cell._tc not in seen:
                        seen.add(cell._tc)
                        yield from blocks(cell)
        else:
            parts = []
            for part in item.iter_inner_content():
                runs = [part] if isinstance(part, Run) else part.runs
                parts.extend(run.text for run in runs if not run.font.hidden)
            yield "".join(parts)


def extract_docx(path):
    text = "\n".join(blocks(Document(path)))
    if not text.strip():
        raise ValueError("No body text")
    return text

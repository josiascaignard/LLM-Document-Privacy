"""Create a new, text-only PDF without importing objects from the source."""
from io import BytesIO
import textwrap

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


def render(text):
    """Render WinAnsi text on A4 in fixed-width Courier."""
    lines = []
    for line in text.splitlines():
        lines.extend(textwrap.wrap(line, width=84, break_on_hyphens=False) or [""])
    if not lines:
        raise ValueError("Empty draft")
    writer = PdfWriter()
    font = DictionaryObject({
        NameObject(k): NameObject(v) for k, v in (
            ("/Type", "/Font"), ("/Subtype", "/Type1"),
            ("/BaseFont", "/Courier"), ("/Encoding", "/WinAnsiEncoding")
        )
    })
    for offset in range(0, len(lines), 54):
        page = writer.add_blank_page(595, 842)
        page["/Resources"][NameObject("/Font")] = DictionaryObject({NameObject("/F"): font})
        commands = ["BT /F 10 Tf 42 792 Td 14 TL"]
        for line in lines[offset:offset + 54]:
            if not line.isprintable():
                raise ValueError("Unsupported control character")
            commands.append(f"<{line.encode('cp1252').hex()}> Tj T*")
        commands.append("ET")
        stream = DecodedStreamObject()
        stream.set_data("\n".join(commands).encode("ascii"))
        page[NameObject("/Contents")] = writer._add_object(stream)
    result = BytesIO()
    writer.write(result)
    return result.getvalue()

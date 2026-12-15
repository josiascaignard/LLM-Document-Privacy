"""Extract visible spreadsheet cell values for privacy scanning."""

from pathlib import Path

from openpyxl import load_workbook


def extract_xlsx(path):
    """Return visible, nonempty cell values as tab/newline separated text.

    Hidden sheets, rows, columns, formulas, comments, and sheet names are omitted.
    """
    workbook = load_workbook(Path(path), read_only=False, data_only=False, keep_links=False)
    try:
        lines = []
        for sheet in workbook.worksheets:
            if sheet.sheet_state != "visible":
                continue

            hidden_rows = {
                idx for idx, dim in sheet.row_dimensions.items() if dim.hidden
            }
            hidden_columns = set()
            for dim in sheet.column_dimensions.values():
                if dim.hidden:
                    start = dim.min
                    end = dim.max
                    if start is not None and end is not None:
                        hidden_columns.update(range(start, end + 1))

            # Iterate instantiated cells only, avoiding a potentially enormous
            # rectangle caused by a distant formatted cell.
            cells_by_row = {}
            for cell in sheet._cells.values():
                if cell.row in hidden_rows or cell.column in hidden_columns:
                    continue
                if cell.data_type == "f":
                    continue
                value = cell.value
                if value is None or (isinstance(value, str) and not value.strip()):
                    continue
                cells_by_row.setdefault(cell.row, []).append((cell.column, str(value)))

            for row in sorted(cells_by_row):
                ordered = sorted(cells_by_row[row])
                lines.append("\t".join(value for _, value in ordered))
        result = "\n".join(lines)
        if not result:
            raise ValueError("Workbook contains no visible nonempty cell values")
        return result
    finally:
        workbook.close()

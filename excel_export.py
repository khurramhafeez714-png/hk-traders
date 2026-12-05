"""Excel Export Engine for HK Traders using openpyxl."""
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


HEADER_FILL = PatternFill(start_color="0F2744", end_color="0F2744", fill_type="solid")
TOTAL_FILL = PatternFill(start_color="F5F0E1", end_color="F5F0E1", fill_type="solid")
MEND_FILL = PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid")
UNMEND_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")

TITLE_FONT = Font(name="Calibri", size=15, bold=True, color="0F2744")
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="475569")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BOLD_FONT = Font(name="Calibri", size=11, bold=True, color="0F172A")
REGULAR_FONT = Font(name="Calibri", size=10, color="1E293B")

THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)


def build_excel_bytes(title, subtitle, headers, rows, totals_row=None, status_col_idx=None):
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(len(headers), 1))
    c1 = ws.cell(row=1, column=1, value=f"HK Traders — {title}")
    c1.font = TITLE_FONT
    c1.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 26

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max(len(headers), 1))
    c2 = ws.cell(row=2, column=1, value=subtitle)
    c2.font = SUBTITLE_FONT
    ws.row_dimensions[2].height = 18

    start_row = 4
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=start_row, column=col_idx, value=h)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[start_row].height = 24

    r_idx = start_row + 1
    for row in rows:
        for col_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=col_idx, value=val)
            cell.font = REGULAR_FONT
            cell.border = THIN_BORDER
            if isinstance(val, (int, float)):
                cell.number_format = "#,##0.00"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")
            if status_col_idx and col_idx == status_col_idx:
                cell.alignment = Alignment(horizontal="center", vertical="center")
                if str(val) == "Mend":
                    cell.fill = MEND_FILL
                    cell.font = Font(name="Calibri", size=10, bold=True, color="065F46")
                elif str(val) == "Unmend":
                    cell.fill = UNMEND_FILL
                    cell.font = Font(name="Calibri", size=10, bold=True, color="92400E")
        ws.row_dimensions[r_idx].height = 20
        r_idx += 1

    if totals_row:
        for col_idx, val in enumerate(totals_row, start=1):
            cell = ws.cell(row=r_idx, column=col_idx, value=val)
            cell.font = BOLD_FONT
            cell.fill = TOTAL_FILL
            cell.border = THIN_BORDER
            if isinstance(val, (int, float)):
                cell.number_format = "#,##0.00"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[r_idx].height = 22

    for col_idx in range(1, len(headers) + 1):
        col_letter = get_column_letter(col_idx)
        max_len = len(str(headers[col_idx - 1]))
        for r in range(start_row + 1, r_idx + 1):
            v = ws.cell(row=r, column=col_idx).value
            if v is not None:
                max_len = max(max_len, len(str(v)))
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 40)

    ws.freeze_panes = f"A{start_row + 1}"
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def parse_excel_rows(file_stream):
    """
    Parse an uploaded .xlsx workbook into a list of normalized dict rows.
    Handles both HK Traders exported reports (title rows + row 4 header) and plain row-1 header sheets.
    Skips blank rows and TOTAL summary rows.
    """
    import datetime as _dt
    from openpyxl import load_workbook

    wb = load_workbook(file_stream, data_only=True)
    ws = wb.active

    def _norm(s):
        return "".join(ch for ch in str(s or "").strip().lower() if ch.isalnum() or ch == " ").strip()

    def _cell_val(v):
        if isinstance(v, _dt.datetime):
            return v.date().isoformat()
        if isinstance(v, _dt.date):
            return v.isoformat()
        return v

    header_row_idx = None
    headers = []
    for idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        vals = [v for v in row if v is not None and str(v).strip() != ""]
        if len(vals) >= 2:
            first_str = str(vals[0]).strip()
            if first_str.startswith("HK Traders"):
                continue
            header_row_idx = idx
            headers = [_norm(c) for c in row]
            break

    if not header_row_idx:
        return []

    parsed = []
    for row in ws.iter_rows(min_row=header_row_idx + 1, values_only=True):
        if not any(v is not None and str(v).strip() != "" for v in row):
            continue
        first_cell = str(row[0] or "").strip().upper()
        if first_cell.startswith("TOTAL"):
            continue
        item = {}
        for h, v in zip(headers, row):
            if h:
                item[h] = _cell_val(v)
        if item:
            parsed.append(item)
    return parsed

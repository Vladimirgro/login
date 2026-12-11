import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment


def generate_plaguicidas_excel(headers, rows):
    """Construye y devuelve un flujo BytesIO de Excel (.xlsx) formateado a partir de encabezados y filas."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Plaguicidas"

    header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
    header_fill = PatternFill(
        start_color="0F5132", end_color="0F5132", fill_type="solid"
    )
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ws.append(headers)

    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align

    for row in rows:
        ws.append(row)

    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        col_letter = col[0].column_letter
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 40)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output

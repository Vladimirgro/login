from openpyxl.styles import PatternFill, Font, Border, Side, Alignment

# Paleta institucional Guinda
PRIMARY_COLOR = "691C31"  # R105 G28 B49

# Estilos de encabezado y totales para openpyxl
HEADER_FILL = PatternFill(
    start_color=PRIMARY_COLOR, end_color=PRIMARY_COLOR, fill_type="solid"
)
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

TOTAL_FILL = PatternFill(
    start_color=PRIMARY_COLOR, end_color=PRIMARY_COLOR, fill_type="solid"
)
TOTAL_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

BLACK_BORDER = Border(
    left=Side(style="thin", color="000000"),
    right=Side(style="thin", color="000000"),
    top=Side(style="thin", color="000000"),
    bottom=Side(style="thin", color="000000"),
)


def write_styled_table(
    ws, start_row: int, section_title: str, col_headers: list, rows_data: list
) -> int:
    """Escribe y da formato con bordes negros a una tabla temática en una hoja openpyxl.

    Returns:
        int: La siguiente fila disponible en la hoja.
    """
    cell_sec = ws.cell(row=start_row, column=1, value=section_title)
    cell_sec.font = Font(name="Calibri", size=11, bold=True, color=PRIMARY_COLOR)

    header_r = start_row + 1
    for c_idx, h_text in enumerate(col_headers, start=1):
        cell = ws.cell(row=header_r, column=c_idx, value=h_text)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(
            horizontal="center" if c_idx > 1 else "left", vertical="center"
        )
        cell.border = BLACK_BORDER

    curr_r = header_r + 1
    for r_items in rows_data:
        is_tot = str(r_items[0]).strip().upper() == "TOTAL"
        for c_idx, val in enumerate(r_items, start=1):
            cell = ws.cell(row=curr_r, column=c_idx, value=val)
            cell.border = BLACK_BORDER
            if is_tot:
                cell.fill = TOTAL_FILL
                cell.font = TOTAL_FONT
                cell.alignment = Alignment(
                    horizontal="center" if c_idx > 1 else "left", vertical="center"
                )
            else:
                cell.font = Font(name="Calibri", size=11)
                cell.alignment = Alignment(
                    horizontal="center" if c_idx > 1 else "left", vertical="center"
                )
        curr_r += 1

    return curr_r


def auto_fit_columns(ws, padding: int = 4, min_width: int = 16):
    """Ajusta automáticamente el ancho de las columnas en una hoja de Excel."""
    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        col_letter = col[0].column_letter
        ws.column_dimensions[col_letter].width = max(max_len + padding, min_width)

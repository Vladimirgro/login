from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image as PILImage

from app.edas.services.endemic_channel import EndemicChannelData, render_endemic_channel_png
from app.edas.services.olap_catalog import format_jurisdiccion_display


class ExcelReportExporter:
    """Generador de reportes Excel (.xlsx) con paleta institucional (#691B31) y soporte de logo."""

    INSTITUTIONAL_HEX = "691B31"
    INSTITUTIONAL_DARK_HEX = "4D1324"
    INSTITUTIONAL_SOFT_HEX = "F4E7EB"
    MUNI_SUBTOTAL_HEX = "F6ECEF"
    INSTITUTIONAL_SUBTOTAL_HEX = "EAD5DC"
    ZEBRA_HEX = "FAF5F7"
    BORDER_HEX = "D9C2C9"

    PRIMARY_FILL = PatternFill(start_color=INSTITUTIONAL_HEX, end_color=INSTITUTIONAL_HEX, fill_type="solid")
    DARK_FILL = PatternFill(start_color=INSTITUTIONAL_DARK_HEX, end_color=INSTITUTIONAL_DARK_HEX, fill_type="solid")
    SUBHEADER_FILL = PatternFill(start_color=INSTITUTIONAL_SOFT_HEX, end_color=INSTITUTIONAL_SOFT_HEX, fill_type="solid")
    MUNI_SUBTOTAL_FILL = PatternFill(start_color=MUNI_SUBTOTAL_HEX, end_color=MUNI_SUBTOTAL_HEX, fill_type="solid")
    SUBTOTAL_FILL = PatternFill(start_color=INSTITUTIONAL_SUBTOTAL_HEX, end_color=INSTITUTIONAL_SUBTOTAL_HEX, fill_type="solid")
    ZEBRA_FILL = PatternFill(start_color=ZEBRA_HEX, end_color=ZEBRA_HEX, fill_type="solid")

    UP_FILL = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
    DOWN_FILL = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")

    DOC_TITLE_FONT = Font(name="Montserrat", size=14, bold=True, color=INSTITUTIONAL_HEX)
    DOC_SUBTITLE_FONT = Font(name="Montserrat", size=12, bold=True, color="1E293B")
    DOC_META_FONT = Font(name="Montserrat", size=12, bold=True, color="475569")

    TITLE_FONT = Font(name="Montserrat", size=14, bold=True, color="FFFFFF")
    META_FONT = Font(name="Montserrat", size=10, italic=True, color=INSTITUTIONAL_HEX)
    SECTION_FONT = Font(name="Montserrat", size=11, bold=True, color=INSTITUTIONAL_HEX)
    HEADER_FONT = Font(name="Montserrat", size=11, bold=True, color="FFFFFF")
    BODY_FONT = Font(name="Montserrat", size=10, color="1E293B")
    MUNI_SUBTOTAL_FONT = Font(name="Montserrat", size=10, bold=True, italic=True, color=INSTITUTIONAL_DARK_HEX)
    SUBTOTAL_FONT = Font(name="Montserrat", size=10, bold=True, color=INSTITUTIONAL_DARK_HEX)
    GRAND_TOTAL_FONT = Font(name="Montserrat", size=11, bold=True, color="FFFFFF")
    UP_FONT = Font(name="Montserrat", size=10, bold=True, color="991B1B")
    DOWN_FONT = Font(name="Montserrat", size=10, bold=True, color="166534")

    THIN_SIDE = Side(style="thin", color=BORDER_HEX)
    INST_THIN_SIDE = Side(style="thin", color=INSTITUTIONAL_HEX)
    INST_MEDIUM_SIDE = Side(style="medium", color=INSTITUTIONAL_HEX)
    DOUBLE_BOTTOM = Side(style="double", color=INSTITUTIONAL_HEX)

    CELL_BORDER = Border(
        left=THIN_SIDE,
        right=THIN_SIDE,
        top=THIN_SIDE,
        bottom=THIN_SIDE,
    )
    SECTION_BORDER = Border(
        left=INST_MEDIUM_SIDE,
        right=THIN_SIDE,
        top=THIN_SIDE,
        bottom=THIN_SIDE,
    )
    MUNI_SUBTOTAL_BORDER = Border(
        left=THIN_SIDE,
        right=THIN_SIDE,
        top=INST_THIN_SIDE,
        bottom=INST_THIN_SIDE,
    )
    SUBTOTAL_BORDER = Border(
        left=THIN_SIDE,
        right=THIN_SIDE,
        top=INST_THIN_SIDE,
        bottom=INST_MEDIUM_SIDE,
    )
    GRAND_TOTAL_BORDER = Border(
        left=INST_THIN_SIDE,
        right=INST_THIN_SIDE,
        top=INST_MEDIUM_SIDE,
        bottom=DOUBLE_BOTTOM,
    )
    HEADER_ACCENT_BOTTOM = Border(bottom=INST_MEDIUM_SIDE)

    @staticmethod
    def _embed_logo(ws, logo_path: Path | str | None, max_height_px: int = 74, max_width_px: int = 175) -> bool:
        """Inserta un logo escalado proporcionalmente en la celda A1 si el archivo existe."""
        if not logo_path:
            return False
        path = Path(logo_path)
        if not path.is_file():
            return False

        try:
            with PILImage.open(path) as pil_img:
                orig_w, orig_h = pil_img.size
            if orig_w <= 0 or orig_h <= 0:
                return False

            scale = min(max_width_px / orig_w, max_height_px / orig_h, 1.0)
            xl_img = XLImage(str(path))
            xl_img.width = int(round(orig_w * scale))
            xl_img.height = int(round(orig_h * scale))
            ws.add_image(xl_img, "A1")
            return True
        except Exception:
            return False

    def build_formatted_report(
        self,
        df: pd.DataFrame,
        title: str,
        subtitle: str = "Subdirección de Epidemiología",
        sheet_name: str = "Reporte",
        metadata: dict[str, Any] | None = None,
        include_totals: bool = True,
        logo_path: Path | str | None = None,
    ) -> BytesIO:
        """Crea un archivo Excel genérico en memoria con color institucional #691B31."""
        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name[:31]
        ws.views.sheetView[0].showGridLines = True

        total_cols = max(len(df.columns), 1)
        last_col_letter = get_column_letter(total_cols)

        ws.merge_cells(f"A1:{last_col_letter}1")
        title_cell = ws["A1"]
        title_cell.value = title
        title_cell.font = self.TITLE_FONT
        title_cell.fill = self.PRIMARY_FILL
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 28

        ws.merge_cells(f"A2:{last_col_letter}2")
        sub_cell = ws["A2"]
        sub_cell.value = subtitle
        sub_cell.font = self.META_FONT
        sub_cell.fill = self.SUBHEADER_FILL
        sub_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[2].height = 20

        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        meta_parts = [f"Generado: {generated_at}"]
        if metadata:
            for key, value in metadata.items():
                if value is not None and str(value).strip():
                    meta_parts.append(f"{key}: {value}")
        ws.merge_cells(f"A3:{last_col_letter}3")
        meta_cell = ws["A3"]
        meta_cell.value = " | ".join(meta_parts)
        meta_cell.font = Font(name="Montserrat", size=9, color="475569")
        meta_cell.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[3].height = 18

        self._embed_logo(ws, logo_path, max_height_px=62, max_width_px=150)

        header_row = 5

        if df.empty and len(df.columns) == 0:
            ws.cell(row=header_row, column=1, value="Sin resultados para la consulta.").font = self.BODY_FONT
        else:
            for col_idx, col_name in enumerate(df.columns, start=1):
                cell = ws.cell(row=header_row, column=col_idx, value=str(col_name))
                cell.font = self.HEADER_FONT
                cell.fill = self.PRIMARY_FILL
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = self.CELL_BORDER
            ws.row_dimensions[header_row].height = 24

            data_start_row = header_row + 1
            for row_offset, row_values in enumerate(df.itertuples(index=False, name=None)):
                excel_row = data_start_row + row_offset
                is_even = row_offset % 2 == 1
                for col_idx, value in enumerate(row_values, start=1):
                    cell_value = None if pd.isna(value) else value
                    cell = ws.cell(row=excel_row, column=col_idx, value=cell_value)
                    cell.font = self.BODY_FONT
                    cell.border = self.CELL_BORDER
                    if is_even:
                        cell.fill = self.ZEBRA_FILL

                    if isinstance(cell_value, (int, float)) and not isinstance(cell_value, bool):
                        cell.alignment = Alignment(horizontal="right", vertical="center")
                        cell.number_format = "#,##0" if isinstance(cell_value, int) else "#,##0.00"
                    else:
                        cell.alignment = Alignment(horizontal="left", vertical="center")

            data_end_row = data_start_row + len(df) - 1

            if include_totals and len(df) > 0:
                total_row = data_end_row + 1
                for col_idx, col_name in enumerate(df.columns, start=1):
                    cell = ws.cell(row=total_row, column=col_idx)
                    cell.font = self.SUBTOTAL_FONT
                    cell.fill = self.SUBTOTAL_FILL
                    cell.border = self.SUBTOTAL_BORDER

                    if col_idx == 1:
                        cell.value = "TOTAL GENERAL"
                        cell.alignment = Alignment(horizontal="left", vertical="center")
                    elif "%" in str(col_name):
                        cell.value = ""
                        cell.alignment = Alignment(horizontal="right", vertical="center")
                    elif pd.api.types.is_numeric_dtype(df[col_name]):
                        col_letter = get_column_letter(col_idx)
                        cell.value = f"=SUM({col_letter}{data_start_row}:{col_letter}{data_end_row})"
                        cell.alignment = Alignment(horizontal="right", vertical="center")
                        cell.number_format = (
                            "#,##0"
                            if pd.api.types.is_integer_dtype(df[col_name])
                            else "#,##0.00"
                        )

            ws.freeze_panes = f"A{data_start_row}"
            ws.auto_filter.ref = f"A{header_row}:{last_col_letter}{max(data_end_row, header_row)}"
            self._autofit_columns(ws, df, header_row)

        output = BytesIO()
        wb.save(output)
        output.seek(0)
        return output

    def build_comparative_variation_report(
        self,
        df: pd.DataFrame,
        filters: dict[str, Any],
        anio_base: int = 2025,
        anio_comparado: int = 2026,
        sheet_name: str = "EDAS por Institucion",
        logo_path: Path | str | None = None,
        endemic_channels: list[EndemicChannelData] | None = None,
    ) -> BytesIO:
        """
        Genera el informe comparativo en Excel con encabezado institucional,
        tablas separadas por Institución, subtotales por municipio, total general
        y hoja de Canales Endémicos.
        """
        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name[:31]
        ws.views.sheetView[0].showGridLines = True

        col_base = str(anio_base)
        col_comp = str(anio_comparado)
        col_var = "Variación %"
        jur_display = format_jurisdiccion_display(filters.get("jurisdiccion", ""))
        semana_fin = int(filters.get("semana_fin", 45))

        ws.merge_cells("A1:E1")
        ws["A1"] = "Subdirección de Epidemiología"
        ws["A1"].font = self.DOC_TITLE_FONT
        ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 24

        ws.merge_cells("A2:E2")
        ws["A2"] = "Enfermedades Diarreicas Agudas por institución"
        ws["A2"].font = self.DOC_SUBTITLE_FONT
        ws["A2"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[2].height = 22

        ws.merge_cells("A3:E3")
        ws["A3"] = f"Jurisdicción {jur_display}, {anio_base}-{anio_comparado}, Hasta semana epidemiológica No. {semana_fin}"
        ws["A3"].font = self.DOC_META_FONT
        ws["A3"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[3].height = 22

        for col_idx in range(1, 6):
            ws.cell(row=3, column=col_idx).border = self.HEADER_ACCENT_BOTTOM

        self._embed_logo(ws, logo_path, max_height_px=74, max_width_px=175)

        ws.row_dimensions[4].height = 10
        current_row = 5

        if df.empty:
            ws.merge_cells(f"A{current_row}:E{current_row}")
            empty_cell = ws.cell(row=current_row, column=1, value="Sin resultados para los filtros seleccionados.")
            empty_cell.font = self.BODY_FONT
            empty_cell.alignment = Alignment(horizontal="center", vertical="center")
        else:
            headers = ["Municipio", "Unidad médica", col_base, col_comp, col_var]
            subtotal_rows: list[int] = []

            for inst_name, group_df in df.groupby("Institución", sort=True):
                ws.merge_cells(f"A{current_row}:E{current_row}")
                sec_cell = ws.cell(row=current_row, column=1, value=f"Institución: {inst_name}")
                sec_cell.font = self.SECTION_FONT
                sec_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
                for col_idx in range(1, 6):
                    c = ws.cell(row=current_row, column=col_idx)
                    c.fill = self.SUBHEADER_FILL
                    c.border = self.SECTION_BORDER if col_idx == 1 else self.CELL_BORDER
                ws.row_dimensions[current_row].height = 22
                current_row += 1

                ws.row_dimensions[current_row].height = 24
                for col_idx, col_name in enumerate(headers, start=1):
                    cell = ws.cell(row=current_row, column=col_idx, value=col_name)
                    cell.font = self.HEADER_FONT
                    cell.fill = self.PRIMARY_FILL
                    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                    cell.border = self.CELL_BORDER
                current_row += 1

                muni_subtotal_rows: list[int] = []
                for muni_name, muni_df in group_df.groupby("Municipio", sort=True):
                    muni_start_row = current_row
                    for row_offset, rec in enumerate(muni_df.to_dict(orient="records")):
                        is_even = row_offset % 2 == 1
                        val_base = int(rec.get(col_base, 0) or 0)
                        val_comp = int(rec.get(col_comp, 0) or 0)

                        row_cells = [
                            (1, rec.get("Municipio", ""), "left", None),
                            (2, rec.get("Unidad médica", ""), "left", None),
                            (3, val_base, "right", "#,##0"),
                            (4, val_comp, "right", "#,##0"),
                            (5, f'=IF(C{current_row}=0,IF(D{current_row}>0,1,""),(D{current_row}-C{current_row})/C{current_row})', "right", "0.00%"),
                        ]

                        for col_idx, val, align, num_fmt in row_cells:
                            cell = ws.cell(row=current_row, column=col_idx, value=val)
                            cell.font = self.BODY_FONT
                            cell.border = self.CELL_BORDER
                            cell.alignment = Alignment(horizontal=align, vertical="center")
                            if num_fmt:
                                cell.number_format = num_fmt
                            if is_even and col_idx < 5:
                                cell.fill = self.ZEBRA_FILL

                        var_cell = ws.cell(row=current_row, column=5)
                        if val_base == 0 and val_comp > 0:
                            var_cell.fill = self.UP_FILL
                            var_cell.font = self.UP_FONT
                        elif val_base > 0:
                            diff = val_comp - val_base
                            if diff > 0:
                                var_cell.fill = self.UP_FILL
                                var_cell.font = self.UP_FONT
                            elif diff < 0:
                                var_cell.fill = self.DOWN_FILL
                                var_cell.font = self.DOWN_FONT
                            elif is_even:
                                var_cell.fill = self.ZEBRA_FILL
                        elif is_even:
                            var_cell.fill = self.ZEBRA_FILL

                        current_row += 1

                    muni_end_row = current_row - 1

                    ws.row_dimensions[current_row].height = 20
                    ws.merge_cells(f"A{current_row}:B{current_row}")
                    for col_idx in range(1, 6):
                        c = ws.cell(row=current_row, column=col_idx)
                        c.font = self.MUNI_SUBTOTAL_FONT
                        c.fill = self.MUNI_SUBTOTAL_FILL
                        c.border = self.MUNI_SUBTOTAL_BORDER

                    ws.cell(row=current_row, column=1, value=f"Subtotal {muni_name}").alignment = Alignment(
                        horizontal="left", vertical="center", indent=1
                    )
                    c_m_base = ws.cell(row=current_row, column=3, value=f"=SUM(C{muni_start_row}:C{muni_end_row})")
                    c_m_base.alignment = Alignment(horizontal="right", vertical="center")
                    c_m_base.number_format = "#,##0"

                    c_m_comp = ws.cell(row=current_row, column=4, value=f"=SUM(D{muni_start_row}:D{muni_end_row})")
                    c_m_comp.alignment = Alignment(horizontal="right", vertical="center")
                    c_m_comp.number_format = "#,##0"

                    c_m_var = ws.cell(
                        row=current_row,
                        column=5,
                        value=f'=IF(C{current_row}=0,IF(D{current_row}>0,1,""),(D{current_row}-C{current_row})/C{current_row})',
                    )
                    c_m_var.alignment = Alignment(horizontal="right", vertical="center")
                    c_m_var.number_format = "0.00%"

                    muni_subtotal_rows.append(current_row)
                    current_row += 1

                ws.row_dimensions[current_row].height = 22
                ws.merge_cells(f"A{current_row}:B{current_row}")
                for col_idx in range(1, 6):
                    c = ws.cell(row=current_row, column=col_idx)
                    c.font = self.SUBTOTAL_FONT
                    c.fill = self.SUBTOTAL_FILL
                    c.border = self.SUBTOTAL_BORDER

                muni_base_refs = ",".join(f"C{r}" for r in muni_subtotal_rows)
                muni_comp_refs = ",".join(f"D{r}" for r in muni_subtotal_rows)

                ws.cell(row=current_row, column=1, value=f"Total {inst_name}").alignment = Alignment(
                    horizontal="left", vertical="center"
                )
                c_sub_base = ws.cell(row=current_row, column=3, value=f"=SUM({muni_base_refs})")
                c_sub_base.alignment = Alignment(horizontal="right", vertical="center")
                c_sub_base.number_format = "#,##0"

                c_sub_comp = ws.cell(row=current_row, column=4, value=f"=SUM({muni_comp_refs})")
                c_sub_comp.alignment = Alignment(horizontal="right", vertical="center")
                c_sub_comp.number_format = "#,##0"

                c_sub_var = ws.cell(
                    row=current_row,
                    column=5,
                    value=f'=IF(C{current_row}=0,IF(D{current_row}>0,1,""),(D{current_row}-C{current_row})/C{current_row})',
                )
                c_sub_var.alignment = Alignment(horizontal="right", vertical="center")
                c_sub_var.number_format = "0.00%"

                subtotal_rows.append(current_row)
                current_row += 2

            gt_row = current_row
            ws.row_dimensions[gt_row].height = 26
            ws.merge_cells(f"A{gt_row}:B{gt_row}")
            for col_idx in range(1, 6):
                c = ws.cell(row=gt_row, column=col_idx)
                c.font = self.GRAND_TOTAL_FONT
                c.fill = self.PRIMARY_FILL
                c.border = self.GRAND_TOTAL_BORDER

            ws.cell(row=gt_row, column=1, value="TOTAL GENERAL").alignment = Alignment(
                horizontal="left", vertical="center"
            )

            base_refs = ",".join(f"C{r}" for r in subtotal_rows)
            comp_refs = ",".join(f"D{r}" for r in subtotal_rows)

            c_gt_base = ws.cell(row=gt_row, column=3, value=f"=SUM({base_refs})")
            c_gt_base.alignment = Alignment(horizontal="right", vertical="center")
            c_gt_base.number_format = "#,##0"

            c_gt_comp = ws.cell(row=gt_row, column=4, value=f"=SUM({comp_refs})")
            c_gt_comp.alignment = Alignment(horizontal="right", vertical="center")
            c_gt_comp.number_format = "#,##0"

            c_gt_var = ws.cell(
                row=gt_row,
                column=5,
                value=f'=IF(C{gt_row}=0,IF(D{gt_row}>0,1,""),(D{gt_row}-C{gt_row})/C{gt_row})',
            )
            c_gt_var.alignment = Alignment(horizontal="right", vertical="center")
            c_gt_var.number_format = "0.00%"

        footer_row = current_row + 2
        ws.merge_cells(f"A{footer_row}:E{footer_row}")
        footer_cell = ws.cell(
            row=footer_row,
            column=1,
            value=(
                f"Fuente: Cubo SINAVE (Cubo_2003_Actual) | Entidad: {filters.get('entidad', '13 Hidalgo')} | "
                f"Grupo: {filters.get('grupo_diagnostico', 'Enfermedades diarreicas agudas')} | "
                f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            ),
        )
        footer_cell.font = Font(name="Montserrat", size=8, italic=True, color="64748B")
        footer_cell.alignment = Alignment(horizontal="left", vertical="center")

        col_widths = {
            "A": 28,
            "B": 46,
            "C": 15,
            "D": 15,
            "E": 22,
        }
        for col_letter, width in col_widths.items():
            ws.column_dimensions[col_letter].width = width

        ws.freeze_panes = "A5"
        ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
        ws.page_setup.paperSize = ws.PAPERSIZE_LETTER
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.print_title_rows = "1:3"

        chart_buffers: list[BytesIO] = []
        if endemic_channels:
            self._append_endemic_channels_sheet(
                wb=wb,
                endemic_channels=endemic_channels,
                filters=filters,
                logo_path=logo_path,
                chart_buffers=chart_buffers,
            )

        output = BytesIO()
        wb.save(output)
        output.seek(0)
        return output

    def _append_endemic_channels_sheet(
        self,
        wb: Workbook,
        endemic_channels: list[EndemicChannelData],
        filters: dict[str, Any],
        logo_path: Path | str | None,
        chart_buffers: list[BytesIO],
    ) -> None:
        """Agrega la hoja 'Canales Endémicos' con tabla semanal (fórmulas Q1/Q2/Q3) y gráfica del corredor."""
        ws = wb.create_sheet(title="Canales Endémicos")
        ws.views.sheetView[0].showGridLines = True

        first_ch = endemic_channels[0]
        jur_display = format_jurisdiccion_display(filters.get("jurisdiccion", ""))
        hist_label = (
            f"{first_ch.hist_years[0]}-{first_ch.hist_years[-1]}"
            if first_ch.hist_years
            else "histórico"
        )
        semana_corte = first_ch.semana_corte
        total_cols = 54
        last_header_col = "M"

        ws.merge_cells(f"A1:{last_header_col}1")
        ws["A1"] = "Subdirección de Epidemiología"
        ws["A1"].font = self.DOC_TITLE_FONT
        ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 24

        ws.merge_cells(f"A2:{last_header_col}2")
        ws["A2"] = "Canales Endémicos · Enfermedades Diarreicas Agudas (General y por Institución)"
        ws["A2"].font = self.DOC_SUBTITLE_FONT
        ws["A2"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[2].height = 22

        ws.merge_cells(f"A3:{last_header_col}3")
        ws["A3"] = (
            f"Jurisdicción {jur_display}, {first_ch.anio_objetivo} (Serie histórica {hist_label}), "
            f"Hasta semana epidemiológica No. {semana_corte}"
        )
        ws["A3"].font = self.DOC_META_FONT
        ws["A3"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[3].height = 22

        for col_idx in range(1, 14):
            ws.cell(row=3, column=col_idx).border = self.HEADER_ACCENT_BOTTOM

        self._embed_logo(ws, logo_path, max_height_px=74, max_width_px=175)
        ws.row_dimensions[4].height = 10

        small_header_font = Font(name="Montserrat", size=8, bold=True, color="FFFFFF")
        small_body_font = Font(name="Montserrat", size=8, color="1E293B")
        small_bold_font = Font(name="Montserrat", size=8, bold=True, color="1E293B")
        q3_fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
        q2_fill = PatternFill(start_color="FFFFCC", end_color="FFFFCC", fill_type="solid")
        q1_fill = PatternFill(start_color="D9F2D9", end_color="D9F2D9", fill_type="solid")
        curr_fill = PatternFill(start_color="DBEAFE", end_color="DBEAFE", fill_type="solid")

        current_row = 5
        for ch in endemic_channels:
            ws.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=14)
            sec_cell = ws.cell(
                row=current_row,
                column=1,
                value=(
                    f"{ch.title}  |  Semana {ch.semana_corte:02d}: "
                    f"{ch.current_week_stats['cases']:,} casos ({ch.current_week_zone})"
                ),
            )
            sec_cell.font = self.SECTION_FONT
            sec_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
            for col_idx in range(1, 15):
                c = ws.cell(row=current_row, column=col_idx)
                c.fill = self.SUBHEADER_FILL
                c.border = self.SECTION_BORDER if col_idx == 1 else self.CELL_BORDER
            ws.row_dimensions[current_row].height = 22
            current_row += 1

            chart_buf = render_endemic_channel_png(ch, width_in=8.8, height_in=3.25, dpi=150)
            chart_buffers.append(chart_buf)
            xl_chart_img = XLImage(chart_buf)
            xl_chart_img.width = 760
            xl_chart_img.height = 280
            ws.add_image(xl_chart_img, f"A{current_row}")

            for img_r in range(current_row, current_row + 15):
                ws.row_dimensions[img_r].height = 19
            current_row += 15

            ws.row_dimensions[current_row].height = 20
            hdr_a = ws.cell(row=current_row, column=1, value="AÑO / SERIE")
            hdr_a.font = small_header_font
            hdr_a.fill = self.PRIMARY_FILL
            hdr_a.alignment = Alignment(horizontal="center", vertical="center")
            hdr_a.border = self.CELL_BORDER

            for w_idx, w_str in enumerate(ch.weeks, start=2):
                hc = ws.cell(row=current_row, column=w_idx, value=w_str)
                hc.font = small_header_font
                hc.fill = self.PRIMARY_FILL
                hc.alignment = Alignment(horizontal="center", vertical="center")
                hc.border = self.CELL_BORDER

            hdr_tot = ws.cell(row=current_row, column=total_cols, value="TOTAL")
            hdr_tot.font = small_header_font
            hdr_tot.fill = self.PRIMARY_FILL
            hdr_tot.alignment = Alignment(horizontal="center", vertical="center")
            hdr_tot.border = self.CELL_BORDER
            current_row += 1

            hist_start_row = current_row
            for year in ch.hist_years:
                vals = ch.yearly_rows.get(year, [0] * 52)
                c_lbl = ws.cell(row=current_row, column=1, value=year)
                c_lbl.font = small_bold_font
                c_lbl.alignment = Alignment(horizontal="center", vertical="center")
                c_lbl.border = self.CELL_BORDER
                for w_idx, val in enumerate(vals, start=2):
                    vc = ws.cell(row=current_row, column=w_idx, value=int(val))
                    vc.font = small_body_font
                    vc.alignment = Alignment(horizontal="right", vertical="center")
                    vc.number_format = "#,##0"
                    vc.border = self.CELL_BORDER
                c_tot = ws.cell(row=current_row, column=total_cols, value=f"=SUM(B{current_row}:BA{current_row})")
                c_tot.font = small_bold_font
                c_tot.alignment = Alignment(horizontal="right", vertical="center")
                c_tot.number_format = "#,##0"
                c_tot.border = self.CELL_BORDER
                current_row += 1
            hist_end_row = current_row - 1

            curr_year_row = current_row
            curr_vals = ch.yearly_rows.get(ch.anio_objetivo, [0] * 52)
            c_lbl = ws.cell(row=current_row, column=1, value=ch.anio_objetivo)
            c_lbl.font = small_bold_font
            c_lbl.fill = curr_fill
            c_lbl.alignment = Alignment(horizontal="center", vertical="center")
            c_lbl.border = self.CELL_BORDER
            for w_idx, val in enumerate(curr_vals, start=2):
                vc = ws.cell(row=current_row, column=w_idx, value=int(val))
                vc.font = small_bold_font
                vc.fill = curr_fill
                vc.alignment = Alignment(horizontal="right", vertical="center")
                vc.number_format = "#,##0"
                vc.border = self.CELL_BORDER
            c_tot = ws.cell(row=current_row, column=total_cols, value=f"=SUM(B{current_row}:BA{current_row})")
            c_tot.font = small_bold_font
            c_tot.fill = curr_fill
            c_tot.alignment = Alignment(horizontal="right", vertical="center")
            c_tot.number_format = "#,##0"
            c_tot.border = self.CELL_BORDER
            current_row += 1

            use_exact_7 = len(ch.hist_years) == 7
            stat_specs = [
                ("Q3 (Alarma)", q3_fill, lambda col: f"=LARGE({col}{hist_start_row}:{col}{hist_end_row},2)" if use_exact_7 else f"=QUARTILE({col}{hist_start_row}:{col}{hist_end_row},3)"),
                ("Q2 (Mediana)", q2_fill, lambda col: f"=QUARTILE({col}{hist_start_row}:{col}{hist_end_row},2)"),
                ("Q1 (Éxito)", q1_fill, lambda col: f"=SMALL({col}{hist_start_row}:{col}{hist_end_row},2)" if use_exact_7 else f"=QUARTILE({col}{hist_start_row}:{col}{hist_end_row},1)"),
            ]
            for stat_label, stat_fill, formula_fn in stat_specs:
                lbl_cell = ws.cell(row=current_row, column=1, value=stat_label)
                lbl_cell.font = small_bold_font
                lbl_cell.fill = stat_fill
                lbl_cell.alignment = Alignment(horizontal="left", vertical="center")
                lbl_cell.border = self.CELL_BORDER
                for w_idx in range(2, 54):
                    col_letter = get_column_letter(w_idx)
                    sc = ws.cell(
                        row=current_row,
                        column=w_idx,
                        value=formula_fn(col_letter) if ch.hist_years else 0,
                    )
                    sc.font = small_body_font
                    sc.fill = stat_fill
                    sc.alignment = Alignment(horizontal="right", vertical="center")
                    sc.number_format = "#,##0.0"
                    sc.border = self.CELL_BORDER
                c_tot = ws.cell(row=current_row, column=total_cols, value=f"=SUM(B{current_row}:BA{current_row})")
                c_tot.font = small_bold_font
                c_tot.fill = stat_fill
                c_tot.alignment = Alignment(horizontal="right", vertical="center")
                c_tot.number_format = "#,##0.0"
                c_tot.border = self.CELL_BORDER
                current_row += 1

            lbl_inc = ws.cell(row=current_row, column=1, value="Casos incidentes")
            lbl_inc.font = Font(name="Montserrat", size=8, bold=True, color="0000FF")
            lbl_inc.alignment = Alignment(horizontal="left", vertical="center")
            lbl_inc.border = self.CELL_BORDER
            for w_idx in range(2, 54):
                week_num = w_idx - 1
                col_letter = get_column_letter(w_idx)
                ic = ws.cell(
                    row=current_row,
                    column=w_idx,
                    value=f"={col_letter}{curr_year_row}" if week_num <= ch.semana_corte else "=NA()",
                )
                ic.font = Font(name="Montserrat", size=8, bold=True, color="0000FF")
                ic.alignment = Alignment(horizontal="right", vertical="center")
                ic.number_format = "#,##0"
                ic.border = self.CELL_BORDER
            c_tot_inc = ws.cell(
                row=current_row,
                column=total_cols,
                value=f"=SUM(B{curr_year_row}:{get_column_letter(ch.semana_corte + 1)}{curr_year_row})",
            )
            c_tot_inc.font = Font(name="Montserrat", size=8, bold=True, color="0000FF")
            c_tot_inc.alignment = Alignment(horizontal="right", vertical="center")
            c_tot_inc.number_format = "#,##0"
            c_tot_inc.border = self.CELL_BORDER
            current_row += 3

        ws.column_dimensions["A"].width = 18
        for w_idx in range(2, 54):
            ws.column_dimensions[get_column_letter(w_idx)].width = 5.2
        ws.column_dimensions[get_column_letter(total_cols)].width = 9

        ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
        ws.page_setup.paperSize = ws.PAPERSIZE_LETTER
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0

    @staticmethod
    def _autofit_columns(ws, df: pd.DataFrame, header_row: int) -> None:
        for col_idx, col_name in enumerate(df.columns, start=1):
            max_len = len(str(col_name))
            for value in df[col_name].head(500):
                if not pd.isna(value):
                    max_len = max(max_len, len(str(value)))
            col_letter = get_column_letter(col_idx)
            ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 45)

import os
import re
from datetime import datetime
from typing import List
import pandas as pd
from openpyxl.styles import Font
from werkzeug.utils import secure_filename

from ..analysis import build_institution_stats
from ..transform import (
    filter_open_cases,
    filter_erroneous_dates,
    filter_inopportune_cases,
)
from .styles import write_styled_table, auto_fit_columns, PRIMARY_COLOR


def generate_excel_report(
    df: pd.DataFrame,
    excel_path: str = os.path.join(
        "data", "output", "Reporte_MorbilidadMaterna_ESTATAL.xlsx"
    ),
) -> str:
    """Genera el reporte Estatal en Excel con portada de Estadísticas y hojas de detalle."""
    os.makedirs(os.path.dirname(excel_path), exist_ok=True)
    target_excel = excel_path

    current_year = datetime.now().year

    df_abiertos = filter_open_cases(df)
    df_fec_erronea = filter_erroneous_dates(df, current_year)
    df_inoportunos = filter_inopportune_cases(df)

    stats = build_institution_stats(df, df_abiertos)
    total_filtrados = stats["total_filtrados"]

    def write_workbook(path):
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            # 1. Hoja Estadísticas al inicio
            ws_stats = writer.book.create_sheet(title="Estadísticas", index=0)

            title_c = ws_stats.cell(
                row=1,
                column=1,
                value="RESUMEN ESTADÍSTICO DE MORBILIDAD MATERNA - ESTATAL",
            )
            title_c.font = Font(name="Calibri", size=14, bold=True, color=PRIMARY_COLOR)

            ws_stats.cell(
                row=2, column=1, value="Total de registros analizados:"
            ).font = Font(name="Calibri", size=11, bold=True)
            ws_stats.cell(row=2, column=2, value=total_filtrados).font = Font(
                name="Calibri", size=11, bold=True, color=PRIMARY_COLOR
            )

            # Tabla 1: Casos por Institución Notificante
            r1 = write_styled_table(
                ws_stats,
                4,
                "1. CASOS POR INSTITUCIÓN NOTIFICANTE (INST_NOT)",
                ["Institución Notificante (INST_NOT)", "Cantidad", "Porcentaje (%)"],
                stats["inst_rows"],
            )

            # Tabla 2: Estatus
            r2 = write_styled_table(
                ws_stats,
                r1 + 1,
                "2. ESTATUS DE CASOS",
                ["Estatus", "Cantidad", "Porcentaje (%)"],
                stats["estatus_rows"],
            )

            # Tabla 3: Casos Abiertos por Institución Notificante
            r3 = write_styled_table(
                ws_stats,
                r2 + 1,
                "3. CASOS ABIERTOS POR INSTITUCIÓN NOTIFICANTE (INST_NOT)",
                [
                    "Institución Notificante (INST_NOT)",
                    "Casos Abiertos",
                    "Porcentaje (%)",
                ],
                stats["abiertos_inst_rows"],
            )

            # Tabla 4: Oportunidad Notificación 24 Horas
            r4 = write_styled_table(
                ws_stats,
                r3 + 1,
                "4. OPORTUNIDAD DE NOTIFICACIÓN EN PLATAFORMA (24 HORAS)",
                [
                    "Oportunidad de Notificación en Plataforma",
                    "Cantidad",
                    "Porcentaje (%)",
                ],
                stats["oportunidad_rows"],
            )

            # Tabla 5: Casos de MMEG por Diagnóstico de Egreso
            r5 = write_styled_table(
                ws_stats,
                r4 + 1,
                "5. CASOS DE MMEG POR DIAGNÓSTICO DE EGRESO (DIAG_EG_SUBGPO1)",
                ["Diagnóstico de Egreso", "Cantidad", "Porcentaje (%)"],
                stats["diag_rows"],
            )

            auto_fit_columns(ws_stats)

            if "Sheet" in writer.book.sheetnames:
                writer.book.remove(writer.book["Sheet"])

            # 2. Hojas de detalle
            df.to_excel(writer, sheet_name="Datos procesados", index=False)
            df_abiertos.to_excel(writer, sheet_name="Casos abiertos", index=False)
            df_fec_erronea.to_excel(writer, sheet_name="FEC_CAP erronea", index=False)
            df_inoportunos.to_excel(writer, sheet_name="Casos inoportunos", index=False)

    try:
        write_workbook(target_excel)
    except PermissionError:
        target_excel = excel_path.replace(".xlsx", "_nuevo.xlsx")
        write_workbook(target_excel)

    return target_excel


def generate_excel_by_institution(
    df: pd.DataFrame,
    output_dir: str = os.path.join("data", "output"),
    base_file_name: str = "MorbilidadMaternaHGSSA007815",
) -> List[str]:
    """Crea archivos .xlsx por cada institución o grupo."""
    os.makedirs(output_dir, exist_ok=True)
    now = datetime.now()
    date_str = now.strftime("%d%m%y")
    current_year = now.year

    clean_base = os.path.splitext(os.path.basename(base_file_name))[0]
    if clean_base.startswith("processed_"):
        clean_base = clean_base.replace("processed_", "", 1)

    grouped_insts = {"SS IMSS BIENESTAR": ["SSA", "SERVICIOS DE SALUD IMSS BIENESTAR"]}

    if "INST_NOT" in df.columns:
        unique_insts = df["INST_NOT"].dropna().unique()
        for inst in unique_insts:
            inst_str = str(inst).strip()
            if not inst_str:
                continue
            if inst_str not in ["SSA", "SERVICIOS DE SALUD IMSS BIENESTAR"]:
                grouped_insts[inst_str] = [inst_str]

    generated_files = []

    for group_label, inst_list in grouped_insts.items():
        df_group = df[df["INST_NOT"].isin(inst_list)]
        if df_group.empty:
            continue

        df_group_abiertos = filter_open_cases(df_group)
        df_group_fec_erronea = filter_erroneous_dates(df_group, current_year)
        df_group_inoportunos = filter_inopportune_cases(df_group)

        stats = build_institution_stats(df_group, df_group_abiertos)
        total_filtrados = stats["total_filtrados"]

        safe_label = re.sub(r'[\\/*?:"<>|]', "_", group_label)
        filename = secure_filename(f"{clean_base}_{safe_label}_{date_str}.xlsx")
        target_path = os.path.join(output_dir, filename)
        sheet_name_inst = safe_label[:30] if len(safe_label) > 30 else safe_label

        def write_workbook(path):
            with pd.ExcelWriter(path, engine="openpyxl") as writer:
                ws_stats = writer.book.create_sheet(title="Estadísticas", index=0)

                title_c = ws_stats.cell(
                    row=1,
                    column=1,
                    value=f"RESUMEN ESTADÍSTICO - {group_label.upper()}",
                )
                title_c.font = Font(
                    name="Calibri", size=14, bold=True, color=PRIMARY_COLOR
                )

                ws_stats.cell(
                    row=2, column=1, value="Total de registros filtrados:"
                ).font = Font(name="Calibri", size=11, bold=True)
                ws_stats.cell(row=2, column=2, value=total_filtrados).font = Font(
                    name="Calibri", size=11, bold=True, color=PRIMARY_COLOR
                )

                r1 = write_styled_table(
                    ws_stats,
                    4,
                    "1. CASOS POR INSTITUCIÓN NOTIFICANTE (INST_NOT)",
                    [
                        "Institución Notificante (INST_NOT)",
                        "Cantidad",
                        "Porcentaje (%)",
                    ],
                    stats["inst_rows"],
                )

                r2 = write_styled_table(
                    ws_stats,
                    r1 + 1,
                    "2. ESTATUS DE CASOS",
                    ["Estatus", "Cantidad", "Porcentaje (%)"],
                    stats["estatus_rows"],
                )

                r3 = write_styled_table(
                    ws_stats,
                    r2 + 1,
                    "3. CASOS ABIERTOS POR INSTITUCIÓN NOTIFICANTE (INST_NOT)",
                    [
                        "Institución Notificante (INST_NOT)",
                        "Casos Abiertos",
                        "Porcentaje (%)",
                    ],
                    stats["abiertos_inst_rows"],
                )

                r4 = write_styled_table(
                    ws_stats,
                    r3 + 1,
                    "4. OPORTUNIDAD DE NOTIFICACIÓN EN PLATAFORMA (24 HORAS)",
                    [
                        "Oportunidad de Notificación en Plataforma",
                        "Cantidad",
                        "Porcentaje (%)",
                    ],
                    stats["oportunidad_rows"],
                )

                r5 = write_styled_table(
                    ws_stats,
                    r4 + 1,
                    "5. CASOS DE MMEG POR DIAGNÓSTICO DE EGRESO (DIAG_EG_SUBGPO1)",
                    ["Diagnóstico de Egreso", "Cantidad", "Porcentaje (%)"],
                    stats["diag_rows"],
                )

                auto_fit_columns(ws_stats)

                if "Sheet" in writer.book.sheetnames:
                    writer.book.remove(writer.book["Sheet"])

                df_group.to_excel(writer, sheet_name=sheet_name_inst, index=False)
                df_group_abiertos.to_excel(
                    writer, sheet_name="Casos abiertos", index=False
                )
                df_group_fec_erronea.to_excel(
                    writer, sheet_name="FEC_CAP erronea", index=False
                )
                df_group_inoportunos.to_excel(
                    writer, sheet_name="Casos inoportunos", index=False
                )

        try:
            write_workbook(target_path)
            generated_files.append(target_path)
        except PermissionError:
            alt_path = target_path.replace(".xlsx", "_nuevo.xlsx")
            write_workbook(alt_path)
            generated_files.append(alt_path)

    return generated_files

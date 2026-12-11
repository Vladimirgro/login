import pandas as pd

from openpyxl.styles import PatternFill, Font, Border, Side

try:
    from app.iaas.src.analysis.pivot import tabla_pivote
    from app.iaas.src.transform.date_filter import filtrar_reporte_iaas
except ImportError:
    from src.analysis.pivot import tabla_pivote
    from src.transform.date_filter import filtrar_reporte_iaas


def exportar_unidades_mes(df, reportes_config, archivo_salida, orden_meses):
    try:
        with pd.ExcelWriter(archivo_salida, engine="openpyxl") as writer:
            # =====================================
            # ESTILOS
            # =====================================

            COLOR_ENCABEZADO = "691C31"

            fill_encabezado = PatternFill(
                start_color=COLOR_ENCABEZADO,
                end_color=COLOR_ENCABEZADO,
                fill_type="solid",
            )

            font_encabezado = Font(name="Montserrat", color="FFFFFF", bold=True)

            font_datos = Font(name="Montserrat", color="000000")

            borde_delgado = Side(style="thin", color="000000")

            border_tabla = Border(
                left=borde_delgado,
                right=borde_delgado,
                top=borde_delgado,
                bottom=borde_delgado,
            )

            # =====================================
            # CATALOGO UNIDADES
            # =====================================

            orden_unidades = [
                "HGZMF 1 PACHUCA",
                "HOSPITAL GENERAL PACHUCA",
                "HOSPITAL GENERAL ISSSTE PACHUCA",
                "HOSPITAL DEL NIÑO DIF (GOB. DE HGO.)",
            ]

            unidades_df = df["UNI_NOTIF"].dropna().unique().tolist()

            catalogo_unidades = orden_unidades + sorted(
                [u for u in unidades_df if u not in orden_unidades]
            )

            for reporte in reportes_config:
                # ==============================
                # FILTRAR REPORTE
                # ==============================
                if reporte.get("tipo") == "mortalidad":
                    df_reporte = df[
                        (df["MOT_EGRESO"] == 5) & (df["CAU_MUERT"] == 1)
                    ].copy()
                else:
                    df_reporte = filtrar_reporte_iaas(df, reporte["filtro"])

                if df_reporte.empty:
                    continue

                # ==============================
                # CREAR TABLA
                # ==============================
                tabla = tabla_pivote(
                    df_reporte,
                    filas="UNI_NOTIF",
                    columnas="MES",
                    nombre_filas="UNIDAD NOTIFICANTE",
                    incluir_porcentaje=False,
                    orden_personalizado_columnas=orden_meses,
                    catalogo_filas=catalogo_unidades,
                )

                # ==============================
                # NOMBRE HOJA
                # ==============================
                nombre_hoja = reporte["nombre"][:31]

                # ==============================
                # EXPORTAR
                # ==============================
                tabla.to_excel(writer, sheet_name=nombre_hoja, index=False)

                ws = writer.sheets[nombre_hoja]

                # ==============================
                # ENCABEZADO
                # ==============================
                for cell in ws[1]:
                    cell.fill = fill_encabezado
                    cell.font = font_encabezado

                # ==============================
                # FILA TOTAL
                # ==============================
                fila_total = len(tabla) + 1

                for cell in ws[fila_total]:
                    cell.fill = fill_encabezado
                    cell.font = font_encabezado

                # ==============================
                # BORDES Y FUENTES DATOS
                # ==============================
                for fila in ws.iter_rows(
                    min_row=1, max_row=ws.max_row, min_col=1, max_col=ws.max_column
                ):
                    for cell in fila:
                        cell.border = border_tabla
                        if cell.row not in (1, fila_total):
                            cell.font = font_datos

                # ==============================
                # AUTOAJUSTE
                # ==============================
                for column_cells in ws.columns:
                    longitud_maxima = 0
                    columna = column_cells[0].column_letter
                    for cell in column_cells:
                        try:
                            if len(str(cell.value)) > longitud_maxima:
                                longitud_maxima = len(str(cell.value))
                        except:
                            pass
                    ws.column_dimensions[columna].width = max(longitud_maxima + 5, 12)

        print("Reporte unidades/mes exportado")

    except PermissionError:
        print(
            f"ERROR: No se pudo guardar '{archivo_salida}' porque el archivo está abierto en Excel. Por favor ciérralo y vuelve a ejecutar."
        )

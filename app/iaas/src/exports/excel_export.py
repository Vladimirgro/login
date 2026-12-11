import os
import pandas as pd

try:
    import win32com.client as win32
except ImportError:
    win32 = None

import openpyxl
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font, Border, Side

try:
    from app.iaas.src.analysis.tables import tabla_frecuencia
    from app.iaas.src.analysis.charts import crear_grafica
    from app.iaas.src.analysis.pivot import tabla_pivote
except ImportError:
    from src.analysis.tables import tabla_frecuencia
    from src.analysis.charts import crear_grafica
    from src.analysis.pivot import tabla_pivote


def aplicar_porcentajes_grafica(
    archivo_salida, nombre_hoja="Edad_Sexo", nombre_grafica="Chart 1"
):
    """
    Abre el archivo Excel con Excel COM y aplica formato
    de porcentaje a las etiquetas de datos de las series
    de una gráfica existente.

    Equivalente al VBA:

        ActiveSheet.ChartObjects("Chart 1").Activate
        ActiveChart.FullSeriesCollection(1).DataLabels.Select
        Selection.NumberFormat = "0.0%;[Negro]0.0%"
        ActiveChart.FullSeriesCollection(2).DataLabels.Select
        Selection.NumberFormat = "0.0%"
    """

    if win32 is None:
        return

    excel = None
    wb = None

    try:
        excel = win32.DispatchEx("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False

        # Abrir archivo
        wb = excel.Workbooks.Open(os.path.abspath(archivo_salida))

        # Obtener hoja
        ws = wb.Worksheets(nombre_hoja)

        # Obtener gráfica existente
        try:
            chart_object = ws.ChartObjects(nombre_grafica)
        except Exception:
            chart_object = ws.ChartObjects(1)
        chart = chart_object.Chart

        # ==============================
        # SERIE 1
        # ==============================
        if chart.FullSeriesCollection().Count >= 1:
            serie_1 = chart.FullSeriesCollection(1)
            serie_1.HasDataLabels = True
            try:
                dl_1 = serie_1.DataLabels()
                dl_1.NumberFormatLinked = False
                dl_1.NumberFormat = "0.0%;0.0%"
            except Exception:
                pass

        # ==============================
        # SERIE 2
        # ==============================
        if chart.FullSeriesCollection().Count >= 2:
            serie_2 = chart.FullSeriesCollection(2)
            serie_2.HasDataLabels = True
            try:
                dl_2 = serie_2.DataLabels()
                dl_2.NumberFormatLinked = False
                dl_2.NumberFormat = "0.0%"
            except Exception:
                pass

        # ==============================
        # GUARDAR
        # ==============================
        wb.Save()

        print(f"Formato de porcentajes aplicado a {nombre_hoja} - {nombre_grafica}")

    except Exception as e:
        print(f"ERROR al aplicar porcentajes a la gráfica: {e}")

    finally:
        if wb is not None:
            wb.Close(SaveChanges=True)

        if excel is not None:
            excel.Quit()


def exportar_tablas_excel(df, tablas_config, archivo_salida, incluir_graficas=True):
    # =====================================
    # ABRIR O CREAR DOCUMENTO EXCEL CON OPENPYXL
    # =====================================
    if os.path.exists(archivo_salida):
        try:
            wb = load_workbook(archivo_salida)
        except Exception:
            wb = openpyxl.Workbook()
    else:
        wb = openpyxl.Workbook()

    # =====================================
    # ESTILOS
    # =====================================
    COLOR_ENCABEZADO = "691C31"

    fill_encabezado = PatternFill(
        start_color=COLOR_ENCABEZADO, end_color=COLOR_ENCABEZADO, fill_type="solid"
    )

    font_encabezado = Font(name="Montserrat", color="FFFFFF", bold=True)

    font_datos = Font(name="Montserrat", color="000000")

    font_titulo = Font(name="Montserrat", color="000000", bold=True)

    # =====================================
    # BORDES
    # =====================================
    borde_delgado = Side(style="thin", color="000000")

    border_tabla = Border(
        left=borde_delgado, right=borde_delgado, top=borde_delgado, bottom=borde_delgado
    )

    # =====================================
    # RECORRER CONFIGURACIONES
    # =====================================
    for i, config in enumerate(tablas_config):
        # =====================================
        # GENERAR TABLA
        # =====================================
        tipo_tabla = config.get("tipo_tabla", "frecuencia")

        # TABLA FRECUENCIA
        if tipo_tabla == "frecuencia":
            tabla = tabla_frecuencia(
                df,
                columna=config["columna"],
                nombre_dimension=config.get("nombre_dimension"),
                nombre_casos=config.get("nombre_casos", "Total"),
                ordenar=config.get("ordenar", False),
                ascending=config.get("ascending", False),
                reemplazos=config.get("reemplazos"),
                orden_personalizado=config.get("orden_personalizado"),
            )
            if tabla.empty:
                continue

        # TABLA PIVOTE
        elif tipo_tabla == "pivote":
            tabla = tabla_pivote(
                df,
                filas=config["filas"],
                columnas=config["columnas"],
                valores=config.get("valores"),
                aggfunc=config.get("aggfunc", "size"),
                fill_value=config.get("fill_value", 0),
                nombre_filas=config.get("nombre_filas"),
                nombre_columnas=config.get("nombre_columnas"),
                nombre_total=config.get("nombre_total", "Total"),
                incluir_total=config.get("incluir_total", True),
                ordenar=config.get("ordenar", False),
                ascending=config.get("ascending", False),
                orden_personalizado=config.get("orden_personalizado"),
                reemplazos_filas=config.get("reemplazos_filas"),
                reemplazos_columnas=config.get("reemplazos_columnas"),
                orden_personalizado_columnas=config.get("orden_personalizado_columnas"),
                catalogo_filas=config.get("catalogo_filas"),
            )
            if tabla.empty:
                continue

        else:
            raise ValueError(f"Tipo tabla no soportado: {tipo_tabla}")

        # =====================================
        # NOMBRE HOJA
        # =====================================
        nombre_hoja = config.get("hoja", f"Tabla_{i + 1}")[:31]

        # =====================================
        # OBTENER O CREAR HOJA EN EL LIBRO
        # =====================================
        headers = list(tabla.columns)
        num_cols_nuevos = len(headers)

        if nombre_hoja in wb.sheetnames:
            ws = wb[nombre_hoja]
            # Determinar cuántas columnas tenía la tabla anterior (en la fila 2 de encabezados)
            prev_cols = 0
            for c in range(1, ws.max_column + 1):
                if ws.cell(row=2, column=c).value is not None:
                    prev_cols = c

            if "max_col_limpieza" in config:
                cols_a_limpiar = config["max_col_limpieza"]
            else:
                cols_a_limpiar = max(num_cols_nuevos, prev_cols)

            if "max_row_limpieza" in config:
                rows_a_limpiar = config["max_row_limpieza"]
            else:
                rows_a_limpiar = ws.max_row

            # Limpiar EXCLUSIVAMENTE el rango de celdas de la tabla (filas 1..rows_a_limpiar, columnas 1..cols_a_limpiar)
            empty_fill = PatternFill(fill_type=None)
            empty_border = Border()
            for r in range(1, rows_a_limpiar + 1):
                for c in range(1, cols_a_limpiar + 1):
                    cell = ws.cell(row=r, column=c)
                    cell.value = None
                    cell.fill = empty_fill
                    cell.border = empty_border
        else:
            ws = wb.create_sheet(title=nombre_hoja)

        # =====================================
        # TITULO
        # =====================================
        cell_titulo = ws.cell(row=1, column=1, value=config["titulo"])
        cell_titulo.font = font_titulo

        # =====================================
        # ENCABEZADO DE TABLA (FILA 2)
        # =====================================
        for col_idx, col_name in enumerate(headers, start=1):
            cell = ws.cell(row=2, column=col_idx, value=col_name)
            cell.fill = fill_encabezado
            cell.font = font_encabezado
            cell.border = border_tabla

        # =====================================
        # ESCRIBIR FILAS DE DATOS (DESDE FILA 3)
        # =====================================
        for row_idx, row_values in enumerate(tabla.itertuples(index=False), start=3):
            for col_idx, val in enumerate(row_values, start=1):
                cell = ws.cell(row=row_idx, column=col_idx, value=val)
                cell.font = font_datos
                cell.border = border_tabla

        # =====================================
        # ESTILO FILA TOTAL
        # =====================================
        fila_total_excel = len(tabla) + 2
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=fila_total_excel, column=col_idx)
            cell.fill = fill_encabezado
            cell.font = font_encabezado
            cell.border = border_tabla

        # =====================================
        # CREAR GRAFICA (SI CORRESPONDE Y NO EXISTEN GRAFICAS PREVIAS)
        # =====================================
        if incluir_graficas and len(ws._charts) == 0:
            if tipo_tabla == "frecuencia":
                crear_grafica(
                    ws=ws,
                    tabla=tabla,
                    columna_dimension=config.get("nombre_dimension", config["columna"]),
                    columna_valores=config.get("nombre_casos", "IAAS NOTIFICADAS"),
                    titulo=config["titulo"],
                    tipo=config.get("grafica", "barras"),
                    mostrar=config.get("mostrar", "porcentaje"),
                )
            elif tipo_tabla == "pivote":
                crear_grafica(
                    ws=ws,
                    tabla=tabla,
                    columna_dimension=config.get("nombre_filas", config["filas"]),
                    columna_valores=config.get("nombre_total", "TOTAL"),
                    titulo=config.get("titulo"),
                    tipo=config.get("grafica", "piramide_poblacional"),
                    mostrar=config.get("mostrar", "valor"),
                )

        # =====================================
        # AJUSTAR ANCHO EXCLUSIVAMENTE EN COLUMNAS DE LA TABLA
        # =====================================
        for col_idx in range(1, num_cols_nuevos + 1):
            columna = openpyxl.utils.get_column_letter(col_idx)
            longitud_maxima = 0
            for row_idx in range(1, len(tabla) + 3):
                cell_val = ws.cell(row=row_idx, column=col_idx).value
                if cell_val is not None and len(str(cell_val)) > longitud_maxima:
                    longitud_maxima = len(str(cell_val))
            ws.column_dimensions[columna].width = max(longitud_maxima + 5, 12)

    # Eliminar hoja por defecto 'Sheet' si existen otras hojas
    if "Sheet" in wb.sheetnames and len(wb.sheetnames) > 1:
        wb.remove(wb["Sheet"])

    try:
        wb.save(archivo_salida)
        wb.close()
        print(f"Excel exportado/actualizado correctamente: {archivo_salida}")
    except PermissionError:
        print(
            f"ERROR: No se pudo guardar '{archivo_salida}' "
            f"porque el archivo está abierto en Excel. "
            f"Por favor ciérralo y vuelve a ejecutar."
        )
        return

    # =====================================
    # APLICAR FORMATO DE PORCENTAJES
    # A LA GRÁFICA EXISTENTE
    # =====================================
    if incluir_graficas:
        if any(
            config.get("hoja") == "Edad_Sexo"
            and config.get("grafica") == "piramide_poblacional"
            for config in tablas_config
        ):
            aplicar_porcentajes_grafica(
                archivo_salida, nombre_hoja="Edad_Sexo", nombre_grafica="Chart 1"
            )

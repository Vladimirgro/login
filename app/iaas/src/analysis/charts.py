# src/analysis/charts.py

from openpyxl.chart import BarChart, PieChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList


def crear_grafica(
    ws,
    tabla,
    columna_dimension,
    columna_valores,
    titulo,
    tipo="barras",
    mostrar=None,
    posicion="F2",
):
    """
    Genera gráficas nativas en Excel usando openpyxl.

    Parámetros:
    ----------
    ws : Worksheet (openpyxl)
    tabla : DataFrame (pandas)
    columna_dimension : str
    columna_valores : str
    titulo : str
    tipo : str
        - barras
        - barras_horizontal
        - pastel
        - linea
        - piramide_poblacional
    mostrar : str
        - porcentaje
        - valor
    posicion : str
        Celda en la hoja de Excel donde se ubica la gráfica (por defecto "F2")
    """

    if tabla is None or tabla.empty:
        return

    # Leer encabezados de la fila 2 del worksheet
    headers = [cell.value for cell in ws[2]]

    # La primera fila de datos es la fila 3
    min_row = 3

    # Determinar si la última fila es 'TOTAL'
    total_filas = len(tabla)

    ultima_categoria = (
        str(tabla[columna_dimension].iloc[-1]).upper()
        if (columna_dimension in tabla.columns and len(tabla) > 0)
        else ""
    )

    if ultima_categoria == "TOTAL":
        max_row = total_filas + 1  # Excluir la fila TOTAL
    else:
        max_row = total_filas + 2

    # Si no hay filas de datos para graficar
    if max_row < min_row:
        return

    # Buscar índice de columna dimensión (1-indexed para openpyxl)
    if columna_dimension in headers:
        col_dim_idx = headers.index(columna_dimension) + 1
    else:
        col_dim_idx = 1

    # Colores corporativos (hexadecimal)
    COLOR_PRINCIPAL = "691C31"
    COLOR_SECUNDARIO = "DDC9A3"
    COLOR_TERCIARIO = "98989A"

    # Determinar columna de valores
    if mostrar == "porcentaje" and "PORCENTAJE" in headers:
        col_val_idx = headers.index("PORCENTAJE") + 1
    elif columna_valores in headers:
        col_val_idx = headers.index(columna_valores) + 1
    else:
        col_val_idx = 2

    # =========================
    # BARRAS VERTICALES
    # =========================
    if tipo == "barras":
        chart = BarChart()
        chart.type = "col"
        chart.style = 10
        chart.title = titulo
        chart.y_axis.title = (
            "PORCENTAJE"
            if (mostrar == "porcentaje" and "PORCENTAJE" in headers)
            else columna_valores
        )
        chart.x_axis.title = columna_dimension
        chart.legend = None

        data = Reference(ws, min_col=col_val_idx, min_row=2, max_row=max_row)
        cats = Reference(ws, min_col=col_dim_idx, min_row=min_row, max_row=max_row)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)

        chart.dataLabels = DataLabelList()
        chart.dataLabels.showVal = True

        for s in chart.series:
            s.graphicalProperties.solidFill = COLOR_PRINCIPAL

    # =========================
    # BARRAS HORIZONTALES
    # =========================
    elif tipo == "barras_horizontal":
        chart = BarChart()
        chart.type = "bar"
        chart.style = 10
        chart.title = titulo
        chart.x_axis.title = (
            "PORCENTAJE"
            if (mostrar == "porcentaje" and "PORCENTAJE" in headers)
            else columna_valores
        )
        chart.y_axis.title = columna_dimension
        chart.legend = None

        data = Reference(ws, min_col=col_val_idx, min_row=2, max_row=max_row)
        cats = Reference(ws, min_col=col_dim_idx, min_row=min_row, max_row=max_row)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)

        chart.dataLabels = DataLabelList()
        chart.dataLabels.showVal = True

        for s in chart.series:
            s.graphicalProperties.solidFill = COLOR_PRINCIPAL

    # =========================
    # PASTEL
    # =========================
    elif tipo == "pastel":
        chart = PieChart()
        chart.title = titulo

        data = Reference(ws, min_col=col_val_idx, min_row=2, max_row=max_row)
        cats = Reference(ws, min_col=col_dim_idx, min_row=min_row, max_row=max_row)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)

        chart.dataLabels = DataLabelList()
        chart.dataLabels.showPercent = True
        chart.dataLabels.showVal = False

    # =========================
    # LÍNEA
    # =========================
    elif tipo == "linea":
        chart = LineChart()
        chart.title = titulo
        chart.style = 13
        chart.y_axis.title = columna_valores
        chart.x_axis.title = columna_dimension
        chart.legend = None

        data = Reference(ws, min_col=col_val_idx, min_row=2, max_row=max_row)
        cats = Reference(ws, min_col=col_dim_idx, min_row=min_row, max_row=max_row)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)

        chart.dataLabels = DataLabelList()
        chart.dataLabels.showVal = True

        for s in chart.series:
            s.graphicalProperties.line.solidFill = COLOR_PRINCIPAL

    # =========================
    # PIRÁMIDE POBLACIONAL / PIVOTE
    # =========================
    elif tipo == "piramide_poblacional":
        chart = BarChart()
        chart.type = "bar"
        chart.grouping = "clustered"
        chart.title = titulo
        chart.x_axis.title = "Casos"
        chart.y_axis.title = columna_dimension

        min_data_col = 2
        if "TOTAL" in headers:
            max_data_col = headers.index("TOTAL")
        else:
            max_data_col = len(headers)

        if max_data_col < min_data_col:
            max_data_col = min_data_col

        data = Reference(
            ws, min_col=min_data_col, min_row=2, max_col=max_data_col, max_row=max_row
        )
        cats = Reference(ws, min_col=col_dim_idx, min_row=min_row, max_row=max_row)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)

        chart.dataLabels = DataLabelList()
        chart.dataLabels.showVal = True

        colores = [COLOR_PRINCIPAL, COLOR_SECUNDARIO, COLOR_TERCIARIO]
        for i, s in enumerate(chart.series):
            s.graphicalProperties.solidFill = colores[i % len(colores)]

    else:
        raise ValueError(f"Tipo de gráfica no soportado: {tipo}")

    # Dimensiones de la gráfica en Excel
    chart.width = 16
    chart.height = 10

    # Agregar la gráfica a la hoja de Excel
    ws.add_chart(chart, posicion)

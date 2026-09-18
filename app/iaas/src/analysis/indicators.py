# src/analysis/indicators.py

import numpy as np
import pandas as pd

from openpyxl import load_workbook

from openpyxl.styles import (
    PatternFill,
    Font,
    Border,
    Side
)


def calcular_indicadores_excel(
    archivo_indicadores,
    archivo_denominadores,
    relacion_hojas
):
    """
    Calcula indicadores epidemiológicos:

    (numerador / denominador) * 100

    y sobrescribe las hojas dentro del mismo
    archivo INDICADORES_IAAS.xlsx
    """

    # =====================================
    # LEER LIBROS
    # =====================================

    excel_indicadores = pd.ExcelFile(
        archivo_indicadores
    )

    excel_denominadores = pd.ExcelFile(
        archivo_denominadores
    )

    # =====================================
    # CARGAR WORKBOOK
    # =====================================

    wb = load_workbook(
        archivo_indicadores
    )

    # =====================================
    # ESTILOS
    # =====================================

    COLOR_ENCABEZADO = "691C31"

    fill_encabezado = PatternFill(
        start_color=COLOR_ENCABEZADO,
        end_color=COLOR_ENCABEZADO,
        fill_type="solid"
    )

    font_blanca = Font(
        color="FFFFFF",
        bold=True
    )

    borde_delgado = Side(
        style="thin",
        color="000000"
    )

    border_tabla = Border(
        left=borde_delgado,
        right=borde_delgado,
        top=borde_delgado,
        bottom=borde_delgado
    )

    # =====================================
    # RECORRER RELACIONES
    # =====================================

    for hoja_indicador, hoja_denominador in relacion_hojas.items():

        # =================================
        # VALIDAR EXISTENCIA
        # =================================

        if hoja_indicador not in excel_indicadores.sheet_names:

            print(
                f"No existe hoja indicadores: "
                f"{hoja_indicador}"
            )

            continue

        if hoja_denominador not in excel_denominadores.sheet_names:

            print(
                f"No existe hoja denominador: "
                f"{hoja_denominador}"
            )

            continue

        # =================================
        # LEER HOJAS
        # =================================

        df_ind = pd.read_excel(
            archivo_indicadores,
            sheet_name=hoja_indicador
        )

        df_den = pd.read_excel(
            archivo_denominadores,
            sheet_name=hoja_denominador
        )

        # =================================
        # ELIMINAR FILA TOTAL
        # =================================

        primera_columna = df_ind.columns[0]

        df_ind = df_ind[
            df_ind[primera_columna] != "TOTAL"
        ].copy()

        df_den = df_den[
            df_den[df_den.columns[0]] != "TOTAL"
        ].copy()

        # =================================
        # INDEXAR
        # =================================

        df_ind = df_ind.set_index(
            primera_columna
        )

        df_den = df_den.set_index(
            df_den.columns[0]
        )

        # =================================
        # ALINEAR UNIDADES
        # =================================


        df_den = df_den.reindex(
            df_ind.index,
            fill_value=0
        )

        # =================================
        # COLUMNAS MESES
        # =================================

        columnas_meses = [
            col for col in df_ind.columns
            if col in df_den.columns
        ]

        # =================================
        # CALCULAR INDICADORES
        # =================================

        resultado = df_ind.copy()

        for col in columnas_meses:

            numerador = pd.to_numeric(
                df_ind[col],
                errors="coerce"
            ).fillna(0)

            denominador = pd.to_numeric(
                df_den[col],
                errors="coerce"
            ).fillna(0)

            resultado[col] = np.where(
                denominador == 0,
                0,
                (numerador / denominador) * 100
            ).round(2)

        # =================================
        # TOTAL FILA
        # =================================

        resultado["TOTAL"] = (
            resultado[columnas_meses]
            .sum(axis=1)
            .round(2)
        )

        # =================================
        # FILA TOTAL
        # =================================

        fila_total = {
            resultado.index.name: "TOTAL"
        }

        for col in resultado.columns:

            fila_total[col] = (
                resultado[col]
                .sum()
                .round(2)
            )

        resultado = pd.concat(
            [
                resultado.reset_index(),
                pd.DataFrame([fila_total])
            ],
            ignore_index=True
        )

        # =================================
        # ELIMINAR HOJA EXISTENTE
        # =================================

        if hoja_indicador in wb.sheetnames:

            ws_old = wb[hoja_indicador]

            wb.remove(ws_old)

        # =================================
        # CREAR NUEVA HOJA
        # =================================

        ws = wb.create_sheet(
            hoja_indicador
        )

        # =================================
        # ESCRIBIR DATAFRAME
        # =================================

        for fila_idx, fila in enumerate(
            resultado.itertuples(index=False),
            start=2
        ):

            for col_idx, valor in enumerate(
                fila,
                start=1
            ):

                ws.cell(
                    row=fila_idx,
                    column=col_idx,
                    value=valor
                )

        # =================================
        # ENCABEZADOS
        # =================================

        for col_idx, col_name in enumerate(
            resultado.columns,
            start=1
        ):

            cell = ws.cell(
                row=1,
                column=col_idx,
                value=col_name
            )

            cell.fill = fill_encabezado
            cell.font = font_blanca
            cell.border = border_tabla

        # =================================
        # FILA TOTAL
        # =================================

        fila_total_excel = ws.max_row

        for cell in ws[fila_total_excel]:

            cell.fill = fill_encabezado
            cell.font = font_blanca

        # =================================
        # BORDES
        # =================================

        for fila in ws.iter_rows():

            for cell in fila:

                cell.border = border_tabla

        # =================================
        # AUTOAJUSTE
        # =================================

        for column_cells in ws.columns:

            longitud_maxima = 0

            columna = column_cells[0].column_letter

            for cell in column_cells:

                try:

                    if len(str(cell.value)) > longitud_maxima:

                        longitud_maxima = len(
                            str(cell.value)
                        )

                except:

                    pass

            ws.column_dimensions[
                columna
            ].width = longitud_maxima + 5

    # =====================================
    # GUARDAR
    # =====================================

    wb.save(
        archivo_indicadores
    )

    print(
        "Indicadores calculados correctamente"
    )
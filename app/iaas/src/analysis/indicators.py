# src/analysis/indicators.py

import os
import numpy as np
import pandas as pd

import openpyxl
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font, Border, Side


def calcular_indicadores_excel(
    archivo_indicadores,
    archivo_denominadores,
    relacion_hojas,
    archivo_salida=None,
    archivo_salida_detalle=None,
):
    """
    Calcula indicadores epidemiológicos:
    (numerador / denominador) * factor

    Donde factor es:
    - 100 para IAAS_Acum, Mortalidad(porcentaje / por 100)
    - 1000 para Tasa_IAAS, NAV, ITS, IVU, ICD (por 1,000 días estancia/dispositivo)

    Concatena por UNIDAD NOTIFICANTE, realiza la división mes a mes,
    y exporta el resumen y el detalle de numerador, denominador y factor a archivos
    separados. El detalle se guarda junto al resumen con el sufijo "_detallado"
    cuando no se especifica otra ruta.
    """
    if archivo_salida is None:
        archivo_salida = "data/exports/Indicadores.xlsx"

    if archivo_salida_detalle is None:
        nombre, extension = os.path.splitext(archivo_salida)
        archivo_salida_detalle = f"{nombre}_detallado{extension}"

    if os.path.abspath(archivo_salida) == os.path.abspath(archivo_salida_detalle):
        raise ValueError(
            "Los archivos de salida de indicadores y detalle deben ser distintos."
        )

    if not os.path.exists(archivo_indicadores):
        print(f"No existe el archivo de indicadores: {archivo_indicadores}")
        return

    if not os.path.exists(archivo_denominadores):
        print(f"No existe el archivo de denominadores: {archivo_denominadores}")
        return

    excel_indicadores = pd.ExcelFile(archivo_indicadores)
    excel_denominadores = pd.ExcelFile(archivo_denominadores)

    if os.path.exists(archivo_salida):
        try:
            wb = load_workbook(archivo_salida)
        except Exception:
            wb = openpyxl.Workbook()
    else:
        wb = openpyxl.Workbook()

    if os.path.exists(archivo_salida_detalle):
        try:
            wb_detalle = load_workbook(archivo_salida_detalle)
        except Exception:
            wb_detalle = openpyxl.Workbook()
    else:
        wb_detalle = openpyxl.Workbook()

    # Estilos
    COLOR_ENCABEZADO = "691C31"

    fill_encabezado = PatternFill(
        start_color=COLOR_ENCABEZADO, end_color=COLOR_ENCABEZADO, fill_type="solid"
    )

    font_encabezado = Font(name="Montserrat", color="FFFFFF", bold=True)

    font_datos = Font(name="Montserrat", color="000000")

    borde_delgado = Side(style="thin", color="000000")

    border_tabla = Border(
        left=borde_delgado, right=borde_delgado, top=borde_delgado, bottom=borde_delgado
    )

    # Mapeo flexible de nombres de meses
    MAP_MESES = {
        "ENE": "ENERO",
        "ENERO": "ENERO",
        "FEB": "FEBRERO",
        "FEBRERO": "FEBRERO",
        "MAR": "MARZO",
        "MARZO": "MARZO",
        "ABR": "ABRIL",
        "ABRIL": "ABRIL",
        "MAY": "MAYO",
        "MAYO": "MAYO",
        "MY": "MAYO",
        "JUN": "JUNIO",
        "JUNIO": "JUNIO",
        "JUL": "JULIO",
        "JULIO": "JULIO",
        "AGO": "AGOSTO",
        "AGOSTO": "AGOSTO",
        "SEP": "SEPTIEMBRE",
        "SEPTIEMBRE": "SEPTIEMBRE",
        "SEPT": "SEPTIEMBRE",
        "OCT": "OCTUBRE",
        "OCTUBRE": "OCTUBRE",
        "NOV": "NOVIEMBRE",
        "NOVIEMBRE": "NOVIEMBRE",
        "DIC": "DICIEMBRE",
        "DICIEMBRE": "DICIEMBRE",
    }

    # Factores multiplicadores por tipo de indicador
    # Por omisión es 1000 (tasas por 1,000 días paciente/dispositivo)
    # Para proporciones/porcentajes (IAAS acumuladas, mortalidad, ISQ) se usa 100
    FACTORES_INDICADOR = {"IAAS_Acum": 100, "ICD": 10000, "Mortalidad": 100}

    ENCABEZADOS_DETALLE = {
        "IAAS_Acum": ("casos", "Egresos"),
        "Tasa_IAAS": ("casos", "DE"),
        "NAV": ("casos", "DV"),
        "ITS": ("casos", "DCC"),
        "IVU": ("casos", "DCU"),
        "ISQ": ("casos", "CT"),
        "ICD": ("casos", "CT"),
        "Mortalidad": ("n DEF", "n IAAS"),
    }

    meses_orden = [
        "ENERO",
        "FEBRERO",
        "MARZO",
        "ABRIL",
        "MAYO",
        "JUNIO",
        "JULIO",
        "AGOSTO",
        "SEPTIEMBRE",
        "OCTUBRE",
        "NOVIEMBRE",
        "DICIEMBRE",
    ]

    for hoja_indicador, hoja_denominador in relacion_hojas.items():
        if hoja_indicador not in excel_indicadores.sheet_names:
            print(f"No existe hoja indicadores: {hoja_indicador}")
            continue

        df_ind = pd.read_excel(archivo_indicadores, sheet_name=hoja_indicador)

        df_ind = df_ind.rename(
            columns=lambda c: MAP_MESES.get(str(c).strip().upper(), str(c).strip())
        )

        col_unidad_ind = None

        for col in df_ind.columns:
            if any(
                term in str(col).upper()
                for term in ["UNIDAD", "INSTITUCION", "HOSPITAL"]
            ):
                col_unidad_ind = col
                break
        if col_unidad_ind is None:
            col_unidad_ind = df_ind.columns[0]

        # Cargar hoja(s) de denominador
        hojas_den_list = (
            [hoja_denominador]
            if isinstance(hoja_denominador, (str, bytes))
            else list(hoja_denominador)
        )

        dfs_den_raw = []
        for h_den in hojas_den_list:
            d_df = None
            # 1. Búsqueda directa o case-insensitive en excel_denominadores
            for s in excel_denominadores.sheet_names:
                if (
                    s == h_den
                    or s.upper().strip() == str(h_den).upper().strip()
                    or str(h_den).upper().strip() in s.upper().strip()
                ):
                    d_df = pd.read_excel(archivo_denominadores, sheet_name=s)
                    break

            # 2. Búsqueda en excel_indicadores si no estuvo en denominadores
            if d_df is None:
                for s in excel_indicadores.sheet_names:
                    if (
                        s == h_den
                        or s.upper().strip() == str(h_den).upper().strip()
                        or str(h_den).upper().strip() in s.upper().strip()
                    ):
                        d_df = pd.read_excel(archivo_indicadores, sheet_name=s)
                        break

            if d_df is not None:
                dfs_den_raw.append(d_df)
            else:
                print(f"No existe hoja denominador: {h_den}")

        if not dfs_den_raw:
            print(f"No se pudieron cargar denominadores para {hoja_indicador}")
            continue

        # Procesar y normalizar cada hoja de denominador
        dfs_den_procesados = []
        for d_df in dfs_den_raw:
            if any(str(col).startswith("Unnamed:") for col in d_df.columns):
                d_df.columns = d_df.iloc[0]
                d_df = d_df.iloc[1:].reset_index(drop=True)

            d_df = d_df.rename(
                columns=lambda c: MAP_MESES.get(str(c).strip().upper(), str(c).strip())
            )

            col_u = None
            for col in d_df.columns:
                if any(
                    term in str(col).upper()
                    for term in ["UNIDAD", "INSTITUCION", "HOSPITAL"]
                ):
                    col_u = col
                    break
            if col_u is None:
                col_u = d_df.columns[0]

            d_df = d_df[
                d_df[col_u].astype(str).str.upper().str.strip() != "TOTAL"
            ].copy()
            d_df[col_u] = d_df[col_u].astype(str).str.strip()
            d_df["_join_key"] = d_df[col_u].str.upper()

            # Asegurar numérico en columnas de meses
            for mc in [c for c in meses_orden if c in d_df.columns]:
                d_df[mc] = pd.to_numeric(d_df[mc], errors="coerce").fillna(0)

            dfs_den_procesados.append((col_u, d_df))

        # Combinar/sumar denominadores si son múltiples hojas
        if len(dfs_den_procesados) == 1:
            df_den = dfs_den_procesados[0][1]
            col_unidad_den = dfs_den_procesados[0][0]
        else:
            col_unidad_den, df_den = dfs_den_procesados[0]
            df_den = df_den.copy()

            for other_col_u, other_df in dfs_den_procesados[1:]:
                meses_other = [c for c in meses_orden if c in other_df.columns]
                merged_temp = pd.merge(
                    df_den,
                    other_df[["_join_key"] + meses_other],
                    on="_join_key",
                    how="outer",
                    suffixes=("", "_other"),
                )

                if (
                    col_unidad_den not in merged_temp.columns
                    and other_col_u in merged_temp.columns
                ):
                    merged_temp[col_unidad_den] = merged_temp[other_col_u]

                all_months_both = list(
                    set([c for c in df_den.columns if c in meses_orden] + meses_other)
                )
                for mc in all_months_both:
                    c1 = merged_temp[mc] if mc in merged_temp.columns else 0
                    c2 = (
                        merged_temp[f"{mc}_other"]
                        if f"{mc}_other" in merged_temp.columns
                        else 0
                    )
                    merged_temp[mc] = pd.to_numeric(c1, errors="coerce").fillna(
                        0
                    ) + pd.to_numeric(c2, errors="coerce").fillna(0)
                    if f"{mc}_other" in merged_temp.columns:
                        merged_temp.drop(columns=[f"{mc}_other"], inplace=True)

                df_den = merged_temp

        # Eliminar filas de TOTAL
        df_ind = df_ind[
            df_ind[col_unidad_ind].astype(str).str.upper().str.strip() != "TOTAL"
        ].copy()
        df_den = df_den[
            df_den[col_unidad_den].astype(str).str.upper().str.strip() != "TOTAL"
        ].copy()

        df_ind[col_unidad_ind] = df_ind[col_unidad_ind].astype(str).str.strip()
        df_den[col_unidad_den] = df_den[col_unidad_den].astype(str).str.strip()

        # Crear clave de unión estandarizada (mayúsculas y sin espacios extras)
        df_ind["_join_key"] = df_ind[col_unidad_ind].str.upper()
        df_den["_join_key"] = df_den[col_unidad_den].str.upper()

        # Identificar meses
        meses_orden = [
            "ENERO",
            "FEBRERO",
            "MARZO",
            "ABRIL",
            "MAYO",
            "JUNIO",
            "JULIO",
            "AGOSTO",
            "SEPTIEMBRE",
            "OCTUBRE",
            "NOVIEMBRE",
            "DICIEMBRE",
        ]
        columnas_meses = [
            col for col in meses_orden if col in df_ind.columns or col in df_den.columns
        ]

        if not columnas_meses:
            columnas_meses = [
                col
                for col in df_ind.columns
                if str(col).upper()
                not in (str(col_unidad_ind).upper(), "TOTAL", "TOTALES", "_JOIN_KEY")
            ]

        # Asegurar que ambas hojas tengan todas las columnas de meses
        for col in columnas_meses:
            if col not in df_ind.columns:
                df_ind[col] = 0
            if col not in df_den.columns:
                df_den[col] = 0

        # Merge por clave estandarizada de UNIDAD NOTIFICANTE
        df_merged = pd.merge(
            df_ind[["_join_key", col_unidad_ind] + columnas_meses],
            df_den[["_join_key"] + columnas_meses],
            on="_join_key",
            suffixes=("_num", "_den"),
            how="inner",
        )

        if df_merged.empty:
            print(
                f"No se encontraron coincidencias de unidades entre {hoja_indicador} y {hoja_denominador}"
            )
            continue

        # Convertir a numérico todas las columnas de meses en df_merged
        for m in columnas_meses:
            df_merged[f"{m}_num"] = pd.to_numeric(
                df_merged[f"{m}_num"], errors="coerce"
            ).fillna(0)
            df_merged[f"{m}_den"] = pd.to_numeric(
                df_merged[f"{m}_den"], errors="coerce"
            ).fillna(0)

        # Determinar el factor multiplicador (100 para proporciones %, 1000 para tasas)
        factor = FACTORES_INDICADOR.get(hoja_indicador, 1000)

        # Crear dataframe de resultado
        resultado = pd.DataFrame()
        resultado["UNIDAD NOTIFICANTE"] = df_merged[col_unidad_ind]

        # Calcular tasa/indicador mes a mes
        for col in columnas_meses:
            numerador = df_merged[f"{col}_num"]
            denominador = df_merged[f"{col}_den"]

            tasa = (numerador / denominador.replace(0, np.nan)) * factor
            resultado[col] = tasa.fillna(0.0).round(1)

        # Total por fila (Suma numeradores acumulados / Suma denominadores acumulados * factor)
        tot_num_fila = df_merged[[f"{m}_num" for m in columnas_meses]].sum(axis=1)
        tot_den_fila = df_merged[[f"{m}_den" for m in columnas_meses]].sum(axis=1)
        tasa_tot = (tot_num_fila / tot_den_fila.replace(0, np.nan)) * factor
        resultado["Total"] = tasa_tot.fillna(0.0).round(1)

        # Desglosar cada indicador en numerador, denominador y tasa.
        detalle = pd.DataFrame({"UNIDAD NOTIFICANTE": df_merged[col_unidad_ind]})
        encabezado_numerador, encabezado_denominador = ENCABEZADOS_DETALLE.get(
            hoja_indicador, ("Numerador", "Denominador")
        )
        for col in columnas_meses:
            numerador = df_merged[f"{col}_num"]
            denominador = df_merged[f"{col}_den"]
            tasa_detallada = (
                numerador / denominador.replace(0, np.nan) * factor
            ).fillna(0.0)
            detalle[f"{col} {encabezado_numerador}"] = numerador
            detalle[f"{col} {encabezado_denominador}"] = denominador
            detalle[f"{col} %"] = tasa_detallada.round(1)

        detalle[f"Total {encabezado_numerador}"] = tot_num_fila
        detalle[f"Total {encabezado_denominador}"] = tot_den_fila
        detalle["Total %"] = tasa_tot.fillna(0.0).round(1)

        # Fila Mediana por mes
        fila_mediana = {"UNIDAD NOTIFICANTE": "Mediana"}
        for col in columnas_meses:
            fila_mediana[col] = round(float(resultado[col].median()), 1)
        fila_mediana["Total"] = round(float(resultado["Total"].median()), 1)

        # Fila TOTAL general al final (Suma total de numeradores / Suma total de denominadores * factor)
        fila_total = {"UNIDAD NOTIFICANTE": "Total"}
        fila_total_detalle = {"UNIDAD NOTIFICANTE": "Total"}
        fila_mediana_detalle = {"UNIDAD NOTIFICANTE": "Mediana"}
        for col in columnas_meses:
            n_sum = df_merged[f"{col}_num"].sum()
            d_sum = df_merged[f"{col}_den"].sum()
            fila_total[col] = round((n_sum / d_sum) * factor, 1) if d_sum > 0 else 0.0
            tasa_total_detallada = (n_sum / d_sum) * factor if d_sum > 0 else 0.0
            fila_total_detalle[f"{col} {encabezado_numerador}"] = n_sum
            fila_total_detalle[f"{col} {encabezado_denominador}"] = d_sum
            fila_total_detalle[f"{col} %"] = round(tasa_total_detallada, 1)
            fila_mediana_detalle[f"{col} {encabezado_numerador}"] = None
            fila_mediana_detalle[f"{col} {encabezado_denominador}"] = None
            fila_mediana_detalle[f"{col} %"] = round(float(resultado[col].median()), 1)

        n_glob = df_merged[[f"{m}_num" for m in columnas_meses]].sum().sum()
        d_glob = df_merged[[f"{m}_den" for m in columnas_meses]].sum().sum()
        fila_total["Total"] = (
            round((n_glob / d_glob) * factor, 1) if d_glob > 0 else 0.0
        )
        tasa_total_global_detallada = (n_glob / d_glob) * factor if d_glob > 0 else 0.0
        fila_total_detalle[f"Total {encabezado_numerador}"] = n_glob
        fila_total_detalle[f"Total {encabezado_denominador}"] = d_glob
        fila_total_detalle["Total %"] = round(tasa_total_global_detallada, 1)
        fila_mediana_detalle[f"Total {encabezado_numerador}"] = None
        fila_mediana_detalle[f"Total {encabezado_denominador}"] = None
        fila_mediana_detalle["Total %"] = round(float(resultado["Total"].median()), 1)

        detalle = pd.concat(
            [detalle, pd.DataFrame([fila_total_detalle, fila_mediana_detalle])],
            ignore_index=True,
        )

        if hoja_indicador in wb_detalle.sheetnames:
            wb_detalle.remove(wb_detalle[hoja_indicador])

        ws_detalle = wb_detalle.create_sheet(hoja_indicador)
        headers_detalle = list(detalle.columns)
        unidad_header = ws_detalle.cell(row=1, column=1, value=headers_detalle[0])
        unidad_header.fill = fill_encabezado
        unidad_header.font = font_encabezado
        unidad_header.border = border_tabla
        ws_detalle.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)

        for grupo_idx, periodo in enumerate(columnas_meses + ["Total"]):
            inicio = 2 + grupo_idx * 3
            fin = inicio + 2
            ws_detalle.merge_cells(
                start_row=1, start_column=inicio, end_row=1, end_column=fin
            )
            encabezado_grupo = ws_detalle.cell(row=1, column=inicio, value=periodo)
            encabezado_grupo.fill = fill_encabezado
            encabezado_grupo.font = font_encabezado
            encabezado_grupo.border = border_tabla

            for col_idx in range(inicio, fin + 1):
                col_name = headers_detalle[col_idx - 1]
                subencabezado = col_name[len(periodo) + 1 :]
                cell = ws_detalle.cell(row=2, column=col_idx, value=subencabezado)
                cell.fill = fill_encabezado
                cell.font = font_encabezado
                cell.border = border_tabla

        for fila_idx, row_values in enumerate(detalle.itertuples(index=False), start=3):
            is_total_row = row_values[0] == "Total"
            for col_idx, valor in enumerate(row_values, start=1):
                cell = ws_detalle.cell(row=fila_idx, column=col_idx, value=valor)
                cell.border = border_tabla
                if col_idx > 1 and (col_idx - 2) % 3 == 2:
                    cell.number_format = "0.0"
                if is_total_row:
                    cell.fill = fill_encabezado
                    cell.font = font_encabezado
                else:
                    cell.font = font_datos

        for col_idx in range(1, len(headers_detalle) + 1):
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            max_len = 0
            for row_idx in range(1, ws_detalle.max_row + 1):
                c_val = ws_detalle.cell(row=row_idx, column=col_idx).value
                if c_val is not None:
                    max_len = max(max_len, len(str(c_val)))
            ws_detalle.column_dimensions[col_letter].width = max(max_len + 5, 12)

        resultado = pd.concat(
            [resultado, pd.DataFrame([fila_total]), pd.DataFrame([fila_mediana])],
            ignore_index=True,
        )

        # Escribir en workbook
        if hoja_indicador in wb.sheetnames:
            wb.remove(wb[hoja_indicador])

        ws = wb.create_sheet(hoja_indicador)

        # Encabezados (Fila 1)
        headers = list(resultado.columns)
        for col_idx, col_name in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx, value=col_name)
            cell.fill = fill_encabezado
            cell.font = font_encabezado
            cell.border = border_tabla

        # Filas de datos (Fila 2 en adelante)
        for fila_idx, row_values in enumerate(
            resultado.itertuples(index=False), start=2
        ):
            is_total_row = row_values[0] == "Total"
            for col_idx, valor in enumerate(row_values, start=1):
                cell = ws.cell(row=fila_idx, column=col_idx, value=valor)
                cell.border = border_tabla
                if is_total_row:
                    cell.fill = fill_encabezado
                    cell.font = font_encabezado
                else:
                    cell.font = font_datos

        # Autoajuste de columnas
        for col_idx in range(1, len(headers) + 1):
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            max_len = 0
            for row_idx in range(1, ws.max_row + 1):
                c_val = ws.cell(row=row_idx, column=col_idx).value
                if c_val is not None:
                    max_len = max(max_len, len(str(c_val)))
            ws.column_dimensions[col_letter].width = max(max_len + 5, 12)

    if "Sheet" in wb.sheetnames and len(wb.sheetnames) > 1:
        wb.remove(wb["Sheet"])

    excel_indicadores.close()
    excel_denominadores.close()

    try:
        wb.save(archivo_salida)
        wb.close()
        print(f"Reporte de indicadores exportado correctamente: {archivo_salida}")
    except PermissionError:
        print(
            f"ERROR: No se pudo guardar '{archivo_salida}' porque el archivo está abierto en Excel. Por favor ciérralo y vuelve a ejecutar."
        )

    if "Sheet" in wb_detalle.sheetnames and len(wb_detalle.sheetnames) > 1:
        wb_detalle.remove(wb_detalle["Sheet"])

    try:
        wb_detalle.save(archivo_salida_detalle)
        wb_detalle.close()
        print(
            f"Detalle de indicadores exportado correctamente: {archivo_salida_detalle}"
        )
    except PermissionError:
        print(
            f"ERROR: No se pudo guardar '{archivo_salida_detalle}' porque el archivo está abierto en Excel. Por favor ciérralo y vuelve a ejecutar."
        )

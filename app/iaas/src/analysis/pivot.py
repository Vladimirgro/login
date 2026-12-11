import pandas as pd


def tabla_pivote(
    df,
    filas,
    columnas,
    valores=None,
    aggfunc="size",
    fill_value=0,
    nombre_filas=None,
    nombre_columnas=None,
    nombre_total="Total",
    incluir_total=True,
    incluir_porcentaje=True,
    nombre_porcentaje="%",
    ordenar=False,
    ascending=False,
    orden_personalizado=None,
    reemplazos_filas=None,
    reemplazos_columnas=None,
    orden_personalizado_columnas=None,
    catalogo_filas=None,
):
    """
    Genera tablas pivote dinámicas.

    Parámetros
    ----------
    df : DataFrame

    filas : str
        Campo para filas

    columnas : str
        Campo para columnas

    valores : str | None
        Campo valores para aggfunc.
        Si es None usa conteo automático.

    aggfunc : str
        size, sum, count, mean, etc.

    fill_value : int | float

    nombre_filas : str | None

    nombre_columnas : str | None

    nombre_total : str

    incluir_total : bool

    ordenar : bool

    ascending : bool

    orden_personalizado : list | None

    reemplazos_filas : dict | None

    reemplazos_columnas : dict | None
    """

    # ==========================
    # NOMBRES VISIBLES
    # ==========================
    if nombre_filas is None:
        nombre_filas = filas

    if nombre_columnas is None:
        nombre_columnas = columnas

    # ==========================
    # TABLA PIVOTE
    # ==========================
    if valores:
        tabla = pd.pivot_table(
            df,
            index=filas,
            columns=columnas,
            values=valores,
            aggfunc=aggfunc,
            fill_value=fill_value,
        )

    else:
        tabla = pd.pivot_table(
            df, index=filas, columns=columnas, aggfunc=aggfunc, fill_value=fill_value
        )

    # ==========================
    # COMPLETAR FILAS FALTANTES
    # ==========================
    if catalogo_filas:
        tabla = tabla.reindex(catalogo_filas, fill_value=0)

    # ==========================
    # RESET INDEX
    # ==========================
    tabla = tabla.reset_index()

    # ==========================
    # RENOMBRAR FILAS
    # ==========================
    tabla = tabla.rename(columns={filas: nombre_filas})

    # ==========================
    # REEMPLAZOS FILAS
    # ==========================
    if reemplazos_filas:
        tabla[nombre_filas] = tabla[nombre_filas].replace(reemplazos_filas)

    # ==========================
    # REEMPLAZOS COLUMNAS
    # ==========================
    if reemplazos_columnas:
        tabla = tabla.rename(columns=reemplazos_columnas)

    # ==========================
    # ORDEN PERSONALIZADO
    # ==========================
    if orden_personalizado:
        tabla[nombre_filas] = pd.Categorical(
            tabla[nombre_filas], categories=orden_personalizado, ordered=True
        )

        tabla = tabla.sort_values(nombre_filas).reset_index(drop=True)

    # ==========================
    # ORDEN COLUMNAS
    # ==========================
    if orden_personalizado_columnas:
        columnas_existentes = [
            col for col in orden_personalizado_columnas if col in tabla.columns
        ]

        columnas_finales = [nombre_filas] + columnas_existentes

        # Agregar columnas restantes
        columnas_restantes = [
            col for col in tabla.columns if col not in columnas_finales
        ]

        columnas_finales += columnas_restantes

        tabla = tabla[columnas_finales]

    # ==========================
    # TOTAL FILAS
    # ==========================
    columnas_numericas = [col for col in tabla.columns if col != nombre_filas]

    tabla[nombre_total] = tabla[columnas_numericas].sum(axis=1)

    # ==========================
    # TOTAL GENERAL
    # ==========================
    total_general = tabla[nombre_total].sum()

    # ==========================
    # PORCENTAJE
    # ==========================
    if incluir_porcentaje:
        if total_general != 0:
            tabla[nombre_porcentaje] = tabla[nombre_total] / total_general

        else:
            tabla[nombre_porcentaje] = 0

    # ==========================
    # ORDEN GENERAL
    # ==========================
    if ordenar and not orden_personalizado:
        col_orden = (
            nombre_total
            if nombre_total in tabla.columns
            else (columnas_numericas[0] if columnas_numericas else None)
        )

        if col_orden:
            tabla = tabla.sort_values(by=col_orden, ascending=ascending).reset_index(
                drop=True
            )

    # ==========================
    # FILA TOTAL
    # ==========================
    if incluir_total:
        fila_total = {nombre_filas: nombre_total}

        for col in columnas_numericas:
            fila_total[col] = tabla[col].sum()

        fila_total[nombre_total] = tabla[nombre_total].sum()

        # El total general representa el 100 %
        if incluir_porcentaje:
            fila_total[nombre_porcentaje] = 1

        tabla = pd.concat([tabla, pd.DataFrame([fila_total])], ignore_index=True)

        # ==========================
        # FORMATO PORCENTAJE
        # ==========================
        if incluir_porcentaje:
            tabla[nombre_porcentaje] = tabla[nombre_porcentaje].round(2)

    return tabla

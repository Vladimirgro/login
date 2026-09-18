import pandas as pd


def _validar_columna(df, nombre_columna):
    """Verifica que la columna exista en el DataFrame."""
    if nombre_columna not in df.columns:
        raise ValueError(
            f"La columna '{nombre_columna}' no existe en el DataFrame."
        )


def _parsear_fecha(fecha, nombre_parametro):
    """Convierte un valor a datetime o lanza ValueError si falla."""
    try:
        return pd.to_datetime(fecha)
    except Exception as e:
        raise ValueError(
            f"Error al convertir '{nombre_parametro}' a datetime: {e}"
        )


def filtrar_rango_fechas(
    df,
    fecha_inicio,
    fecha_fin,
    columna_fecha="FEC_INI_SINT_DT"
):
    """
    Filtra filas dentro de un rango de fechas en una columna.

    Args:
        df: DataFrame de entrada.
        fecha_inicio: Límite inferior del rango (acepta valores compatibles con pandas.to_datetime).
        fecha_fin: Límite superior del rango (acepta valores compatibles con pandas.to_datetime).
        columna_fecha: Nombre de la columna de fecha en el DataFrame.

    Returns:
        DataFrame filtrado con copia de los datos.
    """
    _validar_columna(df, columna_fecha)

    if fecha_inicio is None or fecha_fin is None:
        raise ValueError(
            "Ambos parámetros 'fecha_inicio' y 'fecha_fin' "
            "son requeridos para filtrar por rango."
        )

    fecha_inicio = _parsear_fecha(fecha_inicio, "fecha_inicio")
    fecha_fin = _parsear_fecha(fecha_fin, "fecha_fin")

    df = df.copy()
    df[columna_fecha] = pd.to_datetime(df[columna_fecha], errors="coerce")

    return df[
        (df[columna_fecha] >= fecha_inicio)
        &
        (df[columna_fecha] <= fecha_fin)
    ]


def filtrar_reporte_iaas(
    df,
    tipo_iaas=None,
    columna="TIPO_IAAS_AGRUPADO"
):
    """
    Filtra el DataFrame por el tipo de IAAS agrupado.

    Args:
        df: DataFrame de entrada.
        tipo_iaas: Valor del tipo IAAS a conservar. Si es None, retorna copia del DataFrame.
        columna: Nombre de la columna de tipo IAAS.

    Returns:
        DataFrame filtrado o copia del DataFrame original.
    """
    _validar_columna(df, columna)

    if tipo_iaas is None:
        return df.copy()

    return df[df[columna] == tipo_iaas].copy()

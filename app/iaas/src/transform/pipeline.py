import pandas as pd

try:
    from app.iaas.src.transform.iaas_grouping import agrupar_tipo_iaas
    from app.iaas.src.transform.age_grouping import transformar_grupo_edad
    from app.iaas.src.transform.date_transform import transformar_fechas
    from app.iaas.src.transform.institucion_transform import transformar_institucion
    from app.iaas.src.transform.date_filter import filtrar_rango_fechas
    from app.iaas.src.transform.microorganismo_transform import (
        transformar_microorganismo,
    )
except ImportError:
    from src.transform.iaas_grouping import agrupar_tipo_iaas
    from src.transform.age_grouping import transformar_grupo_edad
    from src.transform.date_transform import transformar_fechas
    from src.transform.institucion_transform import transformar_institucion
    from src.transform.date_filter import filtrar_rango_fechas
    from src.transform.microorganismo_transform import transformar_microorganismo

COLUMNAS_TRANSFORMACION = [
    "TIPO_IAAS",
    "EDAD_ANOS",
    "FEC_INI_SINT",
    "INSTITUCION",
    "MICROORGANISMO_1",
    "TOMA_CULT",
    "SER_ADQU",
]


def pipeline_transformaciones(df, catalogos, fecha_inicio=None, fecha_fin=None):

    df = df.copy()

    if df.empty:
        return df

    columnas_faltantes = [
        columna for columna in COLUMNAS_TRANSFORMACION if columna not in df.columns
    ]

    if columnas_faltantes:
        raise ValueError(
            f"El DataFrame no tiene las columnas requeridas para el procesamiento: {columnas_faltantes}"
        )

    df["SER_ADQU"] = df["SER_ADQU"].str.capitalize()

    # Validar y convertir fechas si se proporcionan
    if fecha_inicio is not None:
        try:
            fecha_inicio = pd.to_datetime(fecha_inicio)
        except Exception as e:
            raise ValueError(f"fecha_inicio inválida '{fecha_inicio}': {e}")

    if fecha_fin is not None:
        try:
            fecha_fin = pd.to_datetime(fecha_fin)
        except Exception as e:
            raise ValueError(f"fecha_fin inválida '{fecha_fin}': {e}")

    if fecha_inicio is not None and fecha_fin is not None:
        if fecha_inicio > fecha_fin:
            raise ValueError(
                f"La fecha de inicio ({fecha_inicio}) no puede ser posterior a la fecha de fin ({fecha_fin})."
            )

    df = transformar_microorganismo(df)

    # IAAS
    df = agrupar_tipo_iaas(
        df,
        "TIPO_IAAS",
        catalogos["AGRUPACION_IAAS"],
        "TIPO_IAAS_ORIGINAL",
        "TIPO_IAAS_AGRUPADO",
    )

    # Edad
    df = transformar_grupo_edad(df, "EDAD_ANOS", catalogos["GRUPO_EDAD_QUINQUENAL"])

    # Fechas
    df = transformar_fechas(df)

    # Institución
    df = transformar_institucion(df)

    # Filtrar fechas
    if fecha_inicio is not None and fecha_fin is not None:
        df = filtrar_rango_fechas(df, fecha_inicio, fecha_fin)

    return df

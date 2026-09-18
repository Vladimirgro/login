import pandas as pd

from .iaas_grouping import agrupar_tipo_iaas
from .age_grouping import transformar_grupo_edad
from .date_transform import transformar_fechas
from .institucion_transform import transformar_institucion
from .date_filter import filtrar_rango_fechas
from .microorganismo_transform import transformar_microorganismo

COLUMNAS_TRANSFORMACION = [
    "TIPO_IAAS",
    "EDAD_ANOS",
    "FEC_INI_SINT",
    "INSTITUCION",        
    "MICROORGANISMO_1",
    "TOMA_CULT"
]

def pipeline_transformaciones(df, catalogos, fecha_inicio=None, fecha_fin=None):
    df = df.copy()

    if df.empty:
        return df
    
    columnas_faltantes = [columna for columna in COLUMNAS_TRANSFORMACION if columna not in df.columns]

    if columnas_faltantes:
        raise ValueError(
            f"El DataFrame no contiene las columnas requeridas para el procesamiento: {columnas_faltantes}"
        )

    # Validar y convertir fechas si se proporcionan
    if fecha_inicio is not None and fecha_inicio != "":
        try:
            fecha_inicio = pd.to_datetime(fecha_inicio)
        except Exception as e:
            raise ValueError(f"fecha_inicio inválida '{fecha_inicio}': {e}")
    else:
        fecha_inicio = None

    if fecha_fin is not None and fecha_fin != "":
        try:
            fecha_fin = pd.to_datetime(fecha_fin)
        except Exception as e:
            raise ValueError(f"fecha_fin inválida '{fecha_fin}': {e}")
    else:
        fecha_fin = None

    if fecha_inicio is not None and fecha_fin is not None:
        if fecha_inicio > fecha_fin:
            raise ValueError(
                f"La fecha de inicio ({fecha_inicio.strftime('%Y-%m-%d')}) no puede ser posterior a la fecha fin ({fecha_fin.strftime('%Y-%m-%d')})."
            )

    df = transformar_microorganismo(df)   
    
    # IAAS Grouping
    df = agrupar_tipo_iaas(
        df,
        "TIPO_IAAS",
        catalogos["AGRUPACION_IAAS"],
        "TIPO_IAAS_ORIGINAL",
        "TIPO_IAAS_AGRUPADO"
    )

    # Edad
    df = transformar_grupo_edad(
        df,
        "EDAD_ANOS",
        catalogos["GRUPO_EDAD_QUINQUENAL"]
    )

    # Fechas
    df = transformar_fechas(df)

    # Institución
    df = transformar_institucion(df)    

    # Filtrar fechas
    if fecha_inicio is not None and fecha_fin is not None:
        df = filtrar_rango_fechas(
            df,
            fecha_inicio,
            fecha_fin
        )

    return df
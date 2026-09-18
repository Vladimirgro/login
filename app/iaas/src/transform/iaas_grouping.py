import pandas as pd


def agrupar_tipo_iaas(df, col_df, catalogos, col_cat, col_cat_agrupado):
    
    df = df.copy()

    if col_df not in df.columns:
        raise ValueError(
            f"La columna '{col_df}' no existe en el DataFrame."
        )        

    # Normalizar columna original
    df[col_df] = (
        df[col_df]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.upper()
    )
    
    # Leer catálogo
    try:
        cat_df = pd.read_csv(catalogos)
    except Exception as e:
        raise ValueError(f"Error al leer el catálogo: {e}")

    if col_cat not in cat_df.columns:
        raise ValueError(
            f"La columna '{col_cat}' no existe en el catálogo."
        )

    if col_cat_agrupado not in cat_df.columns:
        raise ValueError(
            f"La columna '{col_cat_agrupado}' no existe en el catálogo."
        )

    # Normalizar catálogo
    cat_df[col_cat] = (
        cat_df[col_cat]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.upper()
    )

    # Convertir catálogo a diccionario
    agrupaciones = dict(
        zip(
            cat_df[col_cat],
            cat_df[col_cat_agrupado]
        )
    )

    # Crear nueva columna agrupada
    df[col_cat_agrupado] = (
        df[col_df]
        .map(agrupaciones)
        .fillna(df[col_df])
    )

    return df
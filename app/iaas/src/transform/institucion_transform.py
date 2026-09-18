import pandas as pd


def transformar_institucion(df, columna="INSTITUCION"):
    
    df = df.copy()
    
    # Validar columna
    if columna not in df.columns: 
        raise ValueError(
            f"La columna '{columna}' no existe en el DataFrame."
        )

    # Limpiar texto
    df[columna] = (
        df[columna]
        .fillna("NO ESPECIFICADO")
        .astype(str)
        .str.strip()
        .str.upper()
    )

    # Crear columna limpia
    df[columna + "_LIMPIA"] = (
        df[columna]
        .str.replace("_", " ", regex=False)
    )
    
    return df
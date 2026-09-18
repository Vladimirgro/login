import pandas as pd


def clasificar_grupo_edad(e):
    """
    Clasifica una edad individual en un grupo etario.
    
    Args:
        e: Valor de edad (numérico o convertible a float)
        
    Returns:
        str: Categoría de grupo de edad o None si es inválido
    """
    try:

        # Validar nulos
        if pd.isna(e):
            return None

        # Convertir a float
        e = float(e)

        # Validar negativos
        if e < 0:
            return None

        elif e < 1:
            return "Menor 1 año"

        elif e <= 4:
            return "1-4 años"

        elif e <= 9:
            return "5-9 años"

        elif e <= 14:
            return "10-14 años"

        elif e <= 19:
            return "15-19 años"

        elif e <= 24:
            return "20-24 años"

        elif e <= 29:
            return "25-29 años"

        elif e <= 34:
            return "30-34 años"

        elif e <= 39:
            return "35-39 años"

        elif e <= 44:
            return "40-44 años"

        elif e <= 49:
            return "45-49 años"

        elif e <= 54:
            return "50-54 años"

        elif e <= 59:
            return "55-59 años"

        elif e <= 64:
            return "60-64 años"

        else:
            return "65 y más años"

    except (ValueError, TypeError):
        return None


def clasifica_edad_bins(df, column):
    """
    Clasifica edades en grupos usando cortes de bins (más eficiente).
    
    Args:
        df: DataFrame con la columna de edades
        column: Nombre de la columna con las edades
        
    Returns:
        DataFrame con nueva columna GRUPO_EDAD
    """
    if column is None:
        raise ValueError(
            "Debe especificar una columna."
        )

    if column not in df.columns:
        raise KeyError(
            f"La columna '{column}' no existe."
        )
    
    df = df.copy()
    
    # Convertir columna a numérica
    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )

    bins = [-1, 1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, float("inf")]

    labels = [
        "Menor 1 año",
        "1-4 años",
        "5-9 años",
        "10-14 años",
        "15-19 años",
        "20-24 años",
        "25-29 años",
        "30-34 años",
        "35-39 años",
        "40-44 años",
        "45-49 años",
        "50-54 años",
        "55-59 años",
        "60-64 años",
        "65 y más años"
    ]

    df["GRUPO_EDAD"] = pd.cut(
        df[column],
        bins=bins,
        labels=labels,
        right=False
    )
    
    return df


def clasificar_edad_catalogo(edad, catalogo):
    """
    Clasifica edad según un catálogo de rangos.
    
    Args:
        edad: Valor de edad numérica
        catalogo: DataFrame con columnas 'edad_min', 'edad_max', 'grupo_edad'
        
    Returns:
        str: Categoría de grupo de edad o None si no coincide
    """
    if pd.isna(edad):
        return None

    for _, fila in catalogo.iterrows():

        if fila["edad_min"] <= edad <= fila["edad_max"]:
            return fila["grupo_edad"]

    return None


def transformar_grupo_edad(df, column, catalogo_edad):
    """
    Transforma la columna de edad usando un catálogo.
    
    Args:
        df: DataFrame con los datos
        column: Nombre de la columna con las edades
        catalogo_edad: Ruta del archivo CSV con el catálogo de edades
        
    Returns:
        DataFrame con nueva columna GRUPO_EDAD
        
    Raises:
        ValueError: Si hay errores en validación o lectura del catálogo
        KeyError: Si la columna no existe en el DataFrame
    """
    df = df.copy()
    
    if column is None:
        raise ValueError(
            "Debe especificar una columna."
        )

    if column not in df.columns:
        raise KeyError(
            f"La columna '{column}' no existe."
        )
    
    
    # Convertir columna a numérica
    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )

    # Leer catálogo con validación defensiva
    try:
        catalogo = pd.read_csv(catalogo_edad)
    except Exception as e:
        raise ValueError(
            f"Error al leer el catálogo de edades desde '{catalogo_edad}': {e}"
        )

    # Validar columnas requeridas del catálogo
    columnas_requeridas = ["edad_min", "edad_max", "grupo_edad"]
    
    columnas_faltantes = [
        col for col in columnas_requeridas if col not in catalogo.columns
    ]
    if columnas_faltantes:
        raise ValueError(
            f"El catálogo de edades no contiene las columnas requeridas: {columnas_faltantes}"
        )

    # Crear nueva columna
    df["GRUPO_EDAD"] = df[column].apply(
        lambda x: clasificar_edad_catalogo(x, catalogo)
    )

    return df
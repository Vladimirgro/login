import pandas as pd


def tabla_frecuencia(
    df,
    columna,
    nombre_dimension=None,
    nombre_casos="CASOS",
    ordenar=False,
    ascending=False,
    reemplazos=None,
    orden_personalizado=None,
):
    """
    Genera tabla de frecuencia con:
    - casos
    - porcentaje
    - total
    """

    # Si no se especifica nombre visible
    if nombre_dimension is None:
        nombre_dimension = columna

    # Agrupar
    tabla = df.groupby(columna).size().reset_index(name=nombre_casos)

    # Renombrar dimensión
    tabla = tabla.rename(columns={columna: nombre_dimension})

    # Aplicar reemplazos
    if reemplazos:
        tabla[nombre_dimension] = tabla[nombre_dimension].replace(reemplazos)

    # Orden personalizado
    if orden_personalizado:
        tabla[nombre_dimension] = pd.Categorical(
            tabla[nombre_dimension], categories=orden_personalizado, ordered=True
        )

        tabla = tabla.sort_values(nombre_dimension).reset_index(drop=True)

    elif ordenar:
        tabla = tabla.sort_values(by=nombre_casos, ascending=ascending).reset_index(
            drop=True
        )

    # Total
    total = tabla[nombre_casos].sum()

    # Porcentaje
    tabla["%"] = (tabla[nombre_casos] / total).round(3)

    # Fila total
    fila_total = pd.DataFrame(
        {
            nombre_dimension: ["Total"],
            nombre_casos: [total],
            "%": [total / total if total > 0 else 0],
        }
    )

    # Concatenar
    tabla = pd.concat([tabla, fila_total], ignore_index=True)

    return tabla

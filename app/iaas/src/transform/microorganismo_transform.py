import numpy as np


def transformar_microorganismo(df):

    df = df.copy()

    if "TOMA_CULT" not in df.columns or "MICROORGANISMO_1" not in df.columns:
        raise ValueError(
            f"La columna 'TOMA_CULT' o 'MICROORGANISMO_1' no existe en el DataFrame."
        )

    condiciones = [
        (
            (df["TOMA_CULT"] == "SI")
            & (df["MICROORGANISMO_1"].notna())
            & (df["MICROORGANISMO_1"] != "")
        ),
        (df["TOMA_CULT"] == "NO"),
    ]

    valores = [df["MICROORGANISMO_1"], "Sin cultivo"]

    df["MICROORGANISMO"] = np.select(condiciones, valores, default="Sin resultado")

    df["MICROORGANISMO_CLASIFICA"] = np.where(
        df["MICROORGANISMO"].isin(["Sin cultivo", "Sin resultado"]),
        "Definidas clinicamente",
        "Con identificación de agente etiológico",
    )

    return df

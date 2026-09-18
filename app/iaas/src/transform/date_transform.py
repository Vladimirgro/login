import pandas as pd


MESES = {
    1: "ENERO",
    2: "FEBRERO",
    3: "MARZO",
    4: "ABRIL",
    5: "MAYO",
    6: "JUNIO",
    7: "JULIO",
    8: "AGOSTO",
    9: "SEPTIEMBRE",
    10: "OCTUBRE",
    11: "NOVIEMBRE",
    12: "DICIEMBRE"
}


def transformar_fechas(df, columna_fecha="FEC_INI_SINT"):

    if columna_fecha not in df.columns:
        raise ValueError(
            f"La columna '{columna_fecha}' no existe en el DataFrame."
        )

    df = df.copy()

    # Convertir a datetime
    df[columna_fecha + "_DT"] = pd.to_datetime(
        df[columna_fecha],
        errors="coerce",
        dayfirst=True
    )

    # Año
    df["ANIO"] = (
        df[columna_fecha + "_DT"]
        .dt.year
    )

    # Número de mes
    df["MES_NUM"] = (
        df[columna_fecha + "_DT"]
        .dt.month
    )

    # Nombre del mes
    df["MES"] = (
        df["MES_NUM"]
        .map(MESES)
    )

    return df
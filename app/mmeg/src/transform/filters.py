import pandas as pd


def filter_open_cases(df: pd.DataFrame) -> pd.DataFrame:
    """Retorna sub-DataFrame de registros con ESTATUS == 'ABIERTO'."""
    if "ESTATUS" not in df.columns:
        return df.head(0)

    mask_abierto = df["ESTATUS"].astype(str).str.strip().str.upper() == "ABIERTO"
    return df[mask_abierto].copy()


def filter_erroneous_dates(df: pd.DataFrame, current_year: int) -> pd.DataFrame:
    """Retorna sub-DataFrame de registros con fecha FEC_CAP errónea o vacía."""
    if "FEC_CAP" not in df.columns:
        return df.head(0)

    dt_cap = pd.to_datetime(df["FEC_CAP"], format="%d/%m/%Y", errors="coerce")
    mask_fec_erronea = (dt_cap.dt.year != current_year) | (dt_cap.isna())
    return df[mask_fec_erronea].copy()


def filter_inopportune_cases(df: pd.DataFrame) -> pd.DataFrame:
    """Retorna sub-DataFrame de casos inoportunos (NOTIFICA_24HR_DIAS != 0 y != 1 o nulo)."""
    if "NOTIFICA_24HR_DIAS" not in df.columns:
        return df.head(0)

    dias_num = pd.to_numeric(df["NOTIFICA_24HR_DIAS"], errors="coerce")
    mask_inoportunos = (~dias_num.isin([0, 1])) | (dias_num.isna())
    return df[mask_inoportunos].copy()

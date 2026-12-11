import pandas as pd


class DataTransformation:
    """Módulo de Transformación MMEG: Aplica transformaciones vectorizadas a los datos."""

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()

    def transform(self) -> pd.DataFrame:
        """Calcula la diferencia de fechas entre FEC_CAP y FEC_IDE_CASO para crear NOTIFICA_24HRS
        y genera la columna INST_NOT_MODIF reemplazando SSA por SERVICIOS DE SALUD IMSS BIENESTAR.
        """
        result_df = self.df.copy()

        invalid_dates = ["01/01/1000", "01/01/1900", "", "nan", "NaN", "NONE", "null"]

        fec_cap = (
            result_df["FEC_CAP"].replace(invalid_dates, None)
            if "FEC_CAP" in result_df.columns
            else pd.Series(dtype=object)
        )
        fec_ide = (
            result_df["FEC_IDE_CASO"].replace(invalid_dates, None)
            if "FEC_IDE_CASO" in result_df.columns
            else pd.Series(dtype=object)
        )

        # Parsear fechas en formato DD/MM/YYYY
        dt_cap = pd.to_datetime(fec_cap, format="%d/%m/%Y", errors="coerce")
        dt_ide = pd.to_datetime(fec_ide, format="%d/%m/%Y", errors="coerce")

        # Resta vectorizada (FEC_CAP - FEC_IDE_CASO) en días
        diff_days = (dt_cap - dt_ide).dt.days

        result_df["NOTIFICA_24HRS"] = diff_days

        if "INST_NOT" in result_df.columns:
            inst_series = result_df["INST_NOT"].copy()
            mask_ssa = inst_series.astype(str).str.strip() == "SSA"
            result_df["INST_NOT_MODIF"] = inst_series.where(
                ~mask_ssa, "SERVICIOS DE SALUD IMSS BIENESTAR"
            )

        return result_df

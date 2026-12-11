from typing import List, Dict, Any
import pandas as pd


class DataValidation:
    """Módulo de Validación: Verifica la estructura y calidad del DataFrame MMEG antes de transformar."""

    def __init__(self, df: pd.DataFrame, required_columns: List[str] = None):
        self.df = df
        self.required_columns = required_columns or ["ID", "FEC_CAP", "FEC_IDE_CASO"]

    def validate(self) -> Dict[str, Any]:
        """Ejecuta las reglas de validación básicas sobre el DataFrame."""
        report = {
            "is_valid": True,
            "total_rows": len(self.df),
            "missing_columns": [],
            "warnings": [],
        }

        # 1. Validar que el DataFrame no esté vacío
        if self.df.empty:
            report["is_valid"] = False
            report["warnings"].append("El DataFrame está completamente vacío.")

        # 2. Validar columnas obligatorias
        missing = [col for col in self.required_columns if col not in self.df.columns]
        if missing:
            report["is_valid"] = False
            report["missing_columns"] = missing
            report["warnings"].append(f"Faltan columnas requeridas: {missing}")

        return report

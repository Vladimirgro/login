import os
import glob
import logging
from typing import Optional
import pandas as pd

logger = logging.getLogger(__name__)


class CSVIngestion:
    """Módulo de Ingesta: Carga archivos CSV o Excel hacia DataFrames de Pandas."""

    def __init__(self, file_path: Optional[str] = None):
        self.file_path = file_path or self._find_raw_file()

    def _find_raw_file(self) -> str:
        """Busca automáticamente el primer archivo CSV/XLSX en data/raw/ si no se especifica ruta."""
        raw_dir = os.path.join("data", "raw")
        csv_files = glob.glob(os.path.join(raw_dir, "*.csv")) + glob.glob(
            os.path.join(raw_dir, "*.xlsx")
        )
        if not csv_files:
            raise FileNotFoundError(f"No se encontraron archivos en '{raw_dir}'.")
        return csv_files[0]

    def load_data(self) -> pd.DataFrame:
        """Lee el archivo probando diferentes codificaciones de texto o cargando Excel."""
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"El archivo '{self.file_path}' no existe.")

        ext = str(self.file_path).lower()
        if ext.endswith(".xlsx") or ext.endswith(".xls"):
            try:
                df = pd.read_excel(self.file_path, dtype=str)
                logger.info(f"Archivo Excel '{self.file_path}' cargado exitosamente.")
                return df
            except Exception as e:
                raise ValueError(
                    f"Error al leer el archivo Excel '{self.file_path}': {str(e)}"
                )

        encodings = ["utf-8-sig", "utf-8", "latin-1", "cp1252"]
        for enc in encodings:
            try:
                df = pd.read_csv(self.file_path, encoding=enc, dtype=str)
                logger.info(
                    f"Archivo CSV '{self.file_path}' cargado exitosamente con codificación '{enc}'."
                )
                return df
            except (UnicodeDecodeError, Exception):
                continue

        raise UnicodeDecodeError(
            f"No se pudo cargar '{self.file_path}' con las codificaciones estándar."
        )

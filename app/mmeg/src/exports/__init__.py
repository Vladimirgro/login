from .excel import generate_excel_report, generate_excel_by_institution
from .writer import display_sample, save_csv


class DataExport:
    """Módulo de Exportación MMEG: Guarda y genera los reportes transformados del pipeline."""

    def __init__(self, df):
        self.df = df

    def display_sample(self, num_rows: int = 15):
        """Muestra una muestra del resultado en la consola."""
        return display_sample(self.df, num_rows=num_rows)

    def save_csv(self, output_path: str) -> str:
        """Guarda el DataFrame procesado en la ruta destino en formato CSV."""
        return save_csv(self.df, output_path=output_path)

    def generate_excel_report(self, excel_path: str) -> str:
        """Genera el reporte en Excel Estatal."""
        return generate_excel_report(self.df, excel_path=excel_path)

    def generate_excel_by_institution(
        self, output_dir: str, base_file_name: str = "MorbilidadMaterna"
    ) -> list:
        """Crea archivos .xlsx por cada institución o grupo."""
        return generate_excel_by_institution(
            self.df, output_dir=output_dir, base_file_name=base_file_name
        )


__all__ = [
    "DataExport",
    "generate_excel_report",
    "generate_excel_by_institution",
    "display_sample",
    "save_csv",
]

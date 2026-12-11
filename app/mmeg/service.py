import os
import uuid
from pathlib import Path
import pandas as pd
from flask import current_app

from app.mmeg.src.extract.loader import CSVIngestion
from app.mmeg.src.validation.validator import DataValidation
from app.mmeg.src.transform.dates import DataTransformation
from app.mmeg.src.transform.filters import (
    filter_open_cases,
    filter_erroneous_dates,
    filter_inopportune_cases,
)
from app.mmeg.src.analysis.stats import build_institution_stats
from app.mmeg.src.exports.excel import (
    generate_excel_report,
    generate_excel_by_institution,
)
from app.mmeg.src.exports.writer import save_csv


class MmegService:
    @staticmethod
    def get_base_dir():
        return Path(__file__).resolve().parent

    @staticmethod
    def process_mmeg_data(file_path: str):
        """
        Ejecuta la ingesta, validación, transformación, cálculo estadístico y exportación
        para los datos de Morbilidad Materna Extremadamente Grave (MMEG).
        """
        if not file_path or not os.path.exists(file_path):
            raise FileNotFoundError(
                f"No se encontró el archivo de datos MMEG en: {file_path}"
            )

        # 1. Ingesta
        ingestion = CSVIngestion(file_path)
        df_raw = ingestion.load_data()

        if df_raw is None or df_raw.empty:
            raise ValueError("El archivo de datos MMEG está vacío o no pudo ser leído.")

        total_filas_originales = len(df_raw)

        # 2. Validación
        validator = DataValidation(df_raw)
        val_report = validator.validate()
        if not val_report["is_valid"]:
            warnings_str = ", ".join(val_report.get("warnings", []))
            raise ValueError(f"Validación fallida: {warnings_str}")

        # 3. Transformación
        transformer = DataTransformation(df_raw)
        df_transformed = transformer.transform()

        # 4. Directorio de Salida para Exportaciones por petición
        export_run_id = str(uuid.uuid4())[:8]
        instance_dir = (
            Path(current_app.root_path).parent
            / "instance"
            / "exports_mmeg"
            / export_run_id
        )
        instance_dir.mkdir(parents=True, exist_ok=True)

        # Guardar CSV procesado
        csv_out_path = instance_dir / "base_procesada_mmeg.csv"
        save_csv(df_transformed, str(csv_out_path))

        # Guardar Reporte Estatal Excel
        excel_estatal_path = instance_dir / "Reporte_MorbilidadMaterna_ESTATAL.xlsx"
        generate_excel_report(df_transformed, str(excel_estatal_path))

        # Guardar Reportes por Institución
        base_name = os.path.basename(file_path)
        inst_files = generate_excel_by_institution(
            df_transformed, str(instance_dir), base_file_name=base_name
        )

        # Construir lista de archivos descargables
        archivos_generados = []

        if os.path.exists(excel_estatal_path):
            archivos_generados.append(
                {
                    "nombre": "Reporte_MorbilidadMaterna_ESTATAL.xlsx",
                    "descripcion": "Reporte consolidado Estatal en Excel con resúmenes estadísticos y hojas de detalle.",
                    "tamano": f"{os.path.getsize(excel_estatal_path) / 1024:.1f} KB",
                    "run_id": export_run_id,
                }
            )

        for f_path in inst_files:
            if os.path.exists(f_path):
                f_name = os.path.basename(f_path)
                archivos_generados.append(
                    {
                        "nombre": f_name,
                        "descripcion": f"Reporte específico por institución/grupo ({f_name}).",
                        "tamano": f"{os.path.getsize(f_path) / 1024:.1f} KB",
                        "run_id": export_run_id,
                    }
                )

        if os.path.exists(csv_out_path):
            archivos_generados.append(
                {
                    "nombre": "base_procesada_mmeg.csv",
                    "descripcion": "Base de datos procesada con columnas calculadas NOTIFICA_24HRS e INST_NOT_MODIF.",
                    "tamano": f"{os.path.getsize(csv_out_path) / 1024:.1f} KB",
                    "run_id": export_run_id,
                }
            )

        # Estadísticas resumidas para el dashboard web
        df_abiertos = filter_open_cases(df_transformed)
        df_fec_erronea = filter_erroneous_dates(df_transformed, pd.Timestamp.now().year)
        df_inoportunos = filter_inopportune_cases(df_transformed)
        stats = build_institution_stats(df_transformed, df_abiertos)

        return {
            "run_id": export_run_id,
            "total_original": total_filas_originales,
            "total_procesado": len(df_transformed),
            "total_abiertos": len(df_abiertos),
            "total_fec_erronea": len(df_fec_erronea),
            "total_inoportunos": len(df_inoportunos),
            "stats": stats,
            "archivos": archivos_generados,
        }

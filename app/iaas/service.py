import os
import shutil
import uuid
import pandas as pd
from pathlib import Path
from flask import current_app

from app.iaas.src.extract.loader import load_csv, load_excel
from app.iaas.src.transform.pipeline import pipeline_transformaciones
from app.iaas.src.exports.excel_export import exportar_tablas_excel
from app.iaas.src.exports.excel_unidades_mes import exportar_unidades_mes

class IaasService:

    @staticmethod
    def get_base_dir():
        return Path(__file__).resolve().parent

    @staticmethod
    def get_default_csv_path():
        return IaasService.get_base_dir() / "data" / "raw" / "base_iaas.csv"

    @staticmethod
    def get_catalogs():
        base_cat = IaasService.get_base_dir() / "catalogs"
        return {
            "GRUPO_EDAD_QUINQUENAL": str(base_cat / "cat_grupo_edad_quinquenal.csv"),
            "GRUPO_EDAD_SINAVE": str(base_cat / "cat_grupo_edad_sinave.csv"),
            "AGRUPACION_IAAS": str(base_cat / "cat_agrupaciones_iaas.csv")
        }

    @staticmethod
    def process_iaas_data(file_path=None, fecha_inicio=None, fecha_fin=None):
        """
        Procesa el archivo base_iaas.csv (o un archivo subido), aplica el filtro por fecha_inicio y fecha_fin,
        ejecuta el pipeline de transformaciones y genera los archivos de exportación.
        """
        if file_path is None or not os.path.exists(file_path):
            file_path = str(IaasService.get_default_csv_path())

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"No se encontró el archivo base de datos IAAS en: {file_path}")

        columnas_requeridas = [
            "INSTITUCION",
            "FEC_DETEC_IAAS",
            "IAAS_OTRA_UNI",
            "TOMA_CULT",
            "EDAD_ANOS",
            "SEXO",
            "TIPO_IAAS",
            "SER_ADQU",
            "MICROORGANISMO_1",
            "UNI_NOTIF",
            "FEC_INI_SINT"
        ]

        # 1. Cargar datos
        if str(file_path).lower().endswith(".csv"):
            df = load_csv(file_path, parse_dates=["FEC_INI_SINT"], usecols=columnas_requeridas)
        else:
            df = load_excel(file_path, usecols=columnas_requeridas)

        if df is None or df.empty:
            raise ValueError("El archivo de datos proporcionado está vacío o no pudo ser leído.")

        total_filas_originales = len(df)

        # 2. Transformaciones y Filtrado por Rango de Fechas (fecha_inicio - fecha_fin)
        catalogos = IaasService.get_catalogs()
        df_transformed = pipeline_transformaciones(
            df,
            catalogos,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin
        )

        total_filas_filtradas = len(df_transformed)

        # 3. Directorio de Salida para Exportaciones
        export_run_id = str(uuid.uuid4())[:8]
        instance_dir = Path(current_app.root_path).parent / 'instance' / 'exports_iaas' / export_run_id
        instance_dir.mkdir(parents=True, exist_ok=True)

        # 4. Guardar archivo transformado principal
        processed_path = instance_dir / "base_iaas_transformado.xlsx"
        df_transformed.to_excel(processed_path, index=False)

        # 5. Definición de Reportes y Tablas
        orden_edades = [
            "Menor 1 año", "1-4 años", "5-9 años", "10-14 años", "15-19 años",
            "20-24 años", "25-29 años", "30-34 años", "35-39 años", "40-44 años",
            "45-49 años", "50-54 años", "55-59 años", "60-64 años", "65 y más años"
        ]

        orden_meses = [
            "ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO",
            "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"
        ]

        tablas_config = [
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA INSTITUCION",
                "hoja": "Institucion",
                "columna": "INSTITUCION_LIMPIA",
                "nombre_dimension": "INSTITUCION",
                "grafica": "barras",
                "mostrar": "porcentaje",
                "ordenar": True,
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA MES",
                "hoja": "Mes",
                "columna": "MES_NUM",
                "grafica": "linea",            
                "ascending": True
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA PROCEDENCIA",
                "hoja": "Procedencia",
                "columna": "IAAS_OTRA_UNI",
                "nombre_dimension": "PROCEDENCIA",
                "grafica": "pastel",
                "reemplazos": {"NO": "ADQUIRIDAS EN UCR", "SI": "IMPORTADAS"}
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA NIVEL DIAGNOSTICO",
                "hoja": "Nivel diagnostico",
                "columna": "TOMA_CULT",
                "nombre_dimension": "NIVEL DIAGNOSTICO",
                "grafica": "pastel",
                "reemplazos": {
                    "NO": "DEFINIDAD CLINICAMENTE",
                    "SI": "CONFIRMADAS POR LABORATORIO DE MICROBIOLOGIA"
                }
            },
            {
                "tipo_tabla": "pivote",
                "titulo": "TABLA GRUPO EDAD Y SEXO",
                "hoja": "Edad_Sexo",
                "filas": "GRUPO_EDAD",
                "columnas": "SEXO",
                "nombre_filas": "GRUPO EDAD",
                "grafica": "piramide_poblacional",
                "orden_personalizado": orden_edades            
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA SEXO",
                "hoja": "Sexo",
                "columna": "SEXO",
                "grafica": "pastel"
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA TIPO IAAS",
                "hoja": "Tipo iaas",
                "columna": "TIPO_IAAS_AGRUPADO",
                "nombre_dimension": "TIPO DE IAAS",
                "grafica": "barras_horizontal",
                "mostrar": "porcentaje",
                "ordenar": True,
                "ascending": False
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA SERVICIO ADQUIRIDO",
                "hoja": "Servicio adquirido",
                "columna": "SER_ADQU",
                "nombre_dimension": "SERVICIO ADQUIRIDO",
                "grafica": "barras_horizontal",
                "mostrar": "porcentaje",
                "ordenar": True,
                "ascending": False
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA MICROORGANISMO",
                "hoja": "Microorganismos",
                "columna": "MICROORGANISMO",
                "grafica": "barras_horizontal",
                "mostrar": "porcentaje",
                "ordenar": True,
                "ascending": False
            }
        ]

        reportes_config = [
            {"nombre": "IAAS_Acum", "filtro": None, "desc": "Reporte acumulado general de casos IAAS"},
            {"nombre": "Tasa_IAAS", "filtro": None, "desc": "Resumen de tasas de infección IAAS"},
            {"nombre": "NAV", "filtro": "NEUMONÍAS ASOCIADAS A LA ATENCIÓN DE LA SALUD NAAS", "desc": "Neumonías asociadas a la atención de la salud"},
            {"nombre": "ITS", "filtro": "INFECCION DEL TORRENTE SANGUINEO ASOCIADA A LA ATENCIÓN DE LA SALUD (ITS-AAS)", "desc": "Infecciones del torrente sanguíneo"},
            {"nombre": "IVU", "filtro": "INFECCION DE VIAS URINARIAS ASOCIADA A CATETER URINARIO IVU-CU", "desc": "Infecciones de vías urinarias por catéter"},
            {"nombre": "ISQ", "filtro": "INFECCIÓN DE SITIO QUIRÚRGICO (ISQ)", "desc": "Infecciones de sitio quirúrgico"},
            {"nombre": "ICD", "filtro": "INFECCION POR CLOSTRIDIODES DIFFICILE (ICD)", "desc": "Infecciones por Clostridioides Difficile"}
        ]

        archivos_generados = []

        # 6. Generar reportes Excel por cada filtro
        for rep in reportes_config:
            if rep["filtro"]:
                df_rep = df_transformed[df_transformed["TIPO_IAAS_AGRUPADO"] == rep["filtro"]].copy()
            else:
                df_rep = df_transformed.copy()

            out_file = instance_dir / f"{rep['nombre']}.xlsx"
            exportar_tablas_excel(df_rep, tablas_config, str(out_file))

            if out_file.exists():
                archivos_generados.append({
                    "nombre": f"{rep['nombre']}.xlsx",
                    "descripcion": rep["desc"],
                    "tamano": f"{os.path.getsize(out_file) / 1024:.1f} KB",
                    "run_id": export_run_id
                })

        # 7. Generar reporte de unidades por mes
        ind_file = instance_dir / "INDICADORES_IAAS.xlsx"
        exportar_unidades_mes(df_transformed, reportes_config, str(ind_file), orden_meses)
        if ind_file.exists():
            archivos_generados.append({
                "nombre": "INDICADORES_IAAS.xlsx",
                "descripcion": "Concentrado de indicadores por unidad notificante y mes",
                "tamano": f"{os.path.getsize(ind_file) / 1024:.1f} KB",
                "run_id": export_run_id
            })

        # Incluir archivo transformado base
        archivos_generados.insert(0, {
            "nombre": "base_iaas_transformado.xlsx",
            "descripcion": "Base de datos procesada y filtrada completa",
            "tamano": f"{os.path.getsize(processed_path) / 1024:.1f} KB",
            "run_id": export_run_id
        })

        return {
            "run_id": export_run_id,
            "total_original": total_filas_originales,
            "total_filtrado": total_filas_filtradas,
            "fecha_inicio": str(fecha_inicio) if fecha_inicio else 'No especificada',
            "fecha_fin": str(fecha_fin) if fecha_fin else 'No especificada',
            "archivos": archivos_generados
        }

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
from app.iaas.src.analysis.indicators import calcular_indicadores_excel


class IaasService:
    @staticmethod
    def get_base_dir():
        return Path(__file__).resolve().parent

    @staticmethod
    def get_default_csv_path():
        return IaasService.get_base_dir() / "data" / "raw" / "base_iaas.csv"

    @staticmethod
    def get_default_denominadores_path():
        cat_path = IaasService.get_base_dir() / "catalogs" / "Denominadores.xlsx"
        if cat_path.exists():
            return cat_path
        raw_path = IaasService.get_base_dir() / "data" / "raw" / "Denominadores.xlsx"
        return raw_path

    @staticmethod
    def get_catalogs():
        base_cat = IaasService.get_base_dir() / "catalogs"
        return {
            "GRUPO_EDAD_QUINQUENAL": str(base_cat / "cat_grupo_edad_quinquenal.csv"),
            "GRUPO_EDAD_SINAVE": str(base_cat / "cat_grupo_edad_sinave.csv"),
            "AGRUPACION_IAAS": str(base_cat / "cat_agrupaciones_iaas.csv"),
        }

    @staticmethod
    def process_iaas_data(
        file_path=None, denominadores_path=None, fecha_inicio=None, fecha_fin=None
    ):
        """
        Procesa el archivo base_iaas.csv (o un archivo subido), aplica el filtro por fecha_inicio y fecha_fin,
        ejecuta el pipeline de transformaciones, genera los reportes de frecuencia/pivote en Excel,
        el concentrado de unidades por mes y el cálculo de indicadores con denominadores.
        """
        if file_path is None or not os.path.exists(file_path):
            file_path = str(IaasService.get_default_csv_path())

        if not os.path.exists(file_path):
            raise FileNotFoundError(
                f"No se encontró el archivo base de datos IAAS en: {file_path}"
            )

        if denominadores_path is None or not os.path.exists(denominadores_path):
            default_den = IaasService.get_default_denominadores_path()
            if default_den.exists():
                denominadores_path = str(default_den)
            else:
                denominadores_path = None

        columnas_requeridas = [
            "INSTITUCION",
            "FEC_DETEC_IAAS",
            "MOT_EGRESO",
            "CAU_MUERT",
            "IAAS_OTRA_UNI",
            "TOMA_CULT",
            "EDAD_ANOS",
            "SEXO",
            "TIPO_IAAS",
            "SER_ADQU",
            "MICROORGANISMO_1",
            "UNI_NOTIF",
            "FEC_INI_SINT",
        ]

        # 1. Cargar datos
        if str(file_path).lower().endswith(".csv"):
            df = load_csv(
                file_path,
                parse_dates=["FEC_INI_SINT"],
                dayfirst=True,
                usecols=lambda c: c in columnas_requeridas,
            )
        else:
            df = load_excel(file_path, usecols=lambda c: c in columnas_requeridas)

        if df is None or df.empty:
            raise ValueError(
                "El archivo de datos proporcionado está vacío o no pudo ser leído."
            )

        total_filas_originales = len(df)

        # Asegurar columnas opcionales
        if "MOT_EGRESO" not in df.columns:
            df["MOT_EGRESO"] = None
        if "CAU_MUERT" not in df.columns:
            df["CAU_MUERT"] = None

        # 2. Transformaciones y Filtrado por Rango de Fechas (fecha_inicio - fecha_fin)
        catalogos = IaasService.get_catalogs()
        df_transformed = pipeline_transformaciones(
            df,
            catalogos,
            fecha_inicio=fecha_inicio if fecha_inicio else None,
            fecha_fin=fecha_fin if fecha_fin else None,
        )

        total_filas_filtradas = len(df_transformed)

        # 3. Directorio de Salida para Exportaciones
        export_run_id = str(uuid.uuid4())[:8]
        instance_dir = (
            Path(current_app.root_path).parent
            / "instance"
            / "exports_iaas"
            / export_run_id
        )
        instance_dir.mkdir(parents=True, exist_ok=True)

        # 4. Guardar archivo transformado principal
        processed_path = instance_dir / "base_iaas_transformado.xlsx"
        df_transformed.to_excel(processed_path, index=False)

        # 5. Definición de Catálogos y Tablas de Configuración
        orden_edades = [
            "Menores de 1 año",
            "1 a 4 años",
            "5 a 9 años",
            "10 a 14 años",
            "15 a 19 años",
            "20 a 24 años",
            "25 a 29 años",
            "30 a 34 años",
            "35 a 39 años",
            "40 a 44 años",
            "45 a 49 años",
            "50 a 54 años",
            "55 a 59 años",
            "60 a 64 años",
            "65 años o más",
        ]

        orden_meses = [
            "ENERO",
            "FEBRERO",
            "MARZO",
            "ABRIL",
            "MAYO",
            "JUNIO",
            "JULIO",
            "AGOSTO",
            "SEPTIEMBRE",
            "OCTUBRE",
            "NOVIEMBRE",
            "DICIEMBRE",
        ]

        tablas_config = [
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA INSTITUCIÓN",
                "hoja": "Institucion",
                "columna": "INSTITUCION_LIMPIA",
                "nombre_dimension": "INSTITUCIÓN",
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
                "ascending": True,
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA PROCEDENCIA",
                "hoja": "Procedencia",
                "columna": "IAAS_OTRA_UNI",
                "nombre_dimension": "PROCEDENCIA",
                "grafica": "pastel",
                "reemplazos": {"NO": "Adquiridas en UCR", "SI": "Importadas"},
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA NIVEL DIAGNÓSTICO",
                "hoja": "Nivel diagnóstico",
                "columna": "TOMA_CULT",
                "nombre_dimension": "NIVEL DIAGNÓSTICO",
                "grafica": "pastel",
                "reemplazos": {
                    "NO": "DEFINIDAD CLÍNICAMENTE",
                    "SI": "CONFIRMADAS POR LABORATORIO DE MICROBIOLOGÍA",
                },
            },
            {
                "tipo_tabla": "pivote",
                "titulo": "TABLA GRUPO EDAD Y SEXO",
                "hoja": "Edad_Sexo",
                "filas": "GRUPO_EDAD",
                "columnas": "SEXO",
                "nombre_filas": "Grupo etario",
                "grafica": "piramide_poblacional",
                "orden_personalizado": orden_edades,
                "max_col_limpieza": 4,
                "max_row_limpieza": 18,
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA SEXO",
                "hoja": "Sexo",
                "columna": "SEXO",
                "grafica": "pastel",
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
                "ascending": False,
            },
            {
                "tipo_tabla": "pivote",
                "titulo": "TABLA TIPO IAAS CLASIFICACION",
                "hoja": "Tipo iaas clasifica",
                "filas": "TIPO_IAAS_AGRUPADO",
                "nombre_filas": "Tipo IAAS",
                "columnas": "MICROORGANISMO_CLASIFICA",
                "mostrar": "porcentaje",
                "ordenar": True,
                "ascending": False,
                "orden_personalizado_columnas": [
                    "Definidas clinicamente",
                    "Con identificación de agente etiológico",
                ],
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA SERVICIO ADQUIRIDO",
                "hoja": "Servicio adquirido",
                "columna": "SER_ADQU",
                "nombre_dimension": "Servicio",
                "grafica": "barras_horizontal",
                "mostrar": "porcentaje",
                "ordenar": True,
                "ascending": False,
            },
            {
                "tipo_tabla": "frecuencia",
                "titulo": "TABLA MICROORGANISMO",
                "hoja": "Microorganismos",
                "columna": "MICROORGANISMO",
                "grafica": "barras_horizontal",
                "mostrar": "porcentaje",
                "ordenar": True,
                "ascending": False,
            },
        ]

        reportes_config = [
            {
                "nombre": "IAAS_Acum",
                "filtro": None,
                "incluir_graficas": False,
                "desc": "Reporte acumulado general de casos IAAS",
            },
            {
                "nombre": "Tasa_IAAS",
                "filtro": None,
                "desc": "Resumen de tasas de infección IAAS",
            },
            {
                "nombre": "NAV",
                "filtro": "Neumonías asociadas a la atención de la salud (NAAS)",
                "incluir_graficas": False,
                "desc": "Neumonías asociadas a la atención de la salud (NAAS)",
            },
            {
                "nombre": "ITS",
                "filtro": "Infección del torrente sanguíneo asociada a la atención de la salud (ITS-AAS)",
                "desc": "Infección del torrente sanguíneo (ITS-AAS)",
            },
            {
                "nombre": "IVU",
                "filtro": "Infeccion de vias urinarias asociada a cateter urinario IVU-CU",
                "desc": "Infección de vías urinarias (IVU-CU)",
            },
            {
                "nombre": "ISQ",
                "filtro": "Infección de sitio quirúrgico (ISQ)",
                "desc": "Infección de sitio quirúrgico (ISQ)",
            },
            {
                "nombre": "ICD",
                "filtro": "Infeccion por clostridiodes difficile (ICD)",
                "desc": "Infección por Clostridioides difficile (ICD)",
            },
            {
                "nombre": "Mortalidad",
                "tipo": "mortalidad",
                "desc": "Mortalidad asociada a casos IAAS",
            },
        ]

        archivos_generados = []

        # 6. Generar reportes Excel por cada filtro
        for rep in reportes_config:
            if rep.get("tipo") == "mortalidad":
                df_rep = df_transformed[
                    (df_transformed["MOT_EGRESO"] == 5)
                    & (df_transformed["CAU_MUERT"] == 1)
                ].copy()
            elif rep.get("filtro"):
                df_rep = df_transformed[
                    df_transformed["TIPO_IAAS_AGRUPADO"] == rep["filtro"]
                ].copy()
            else:
                df_rep = df_transformed.copy()

            out_file = instance_dir / f"{rep['nombre']}.xlsx"
            exportar_tablas_excel(
                df_rep,
                tablas_config,
                str(out_file),
                incluir_graficas=rep.get("incluir_graficas", True),
            )

            if out_file.exists():
                archivos_generados.append(
                    {
                        "nombre": f"{rep['nombre']}.xlsx",
                        "descripcion": rep["desc"],
                        "tamano": f"{os.path.getsize(out_file) / 1024:.1f} KB",
                        "run_id": export_run_id,
                    }
                )

        # 7. Generar reporte de unidades por mes
        ind_file = instance_dir / "INDICADORES_IAAS.xlsx"
        exportar_unidades_mes(
            df_transformed, reportes_config, str(ind_file), orden_meses
        )
        if ind_file.exists():
            archivos_generados.append(
                {
                    "nombre": "INDICADORES_IAAS.xlsx",
                    "descripcion": "Concentrado de casos por unidad notificante y mes",
                    "tamano": f"{os.path.getsize(ind_file) / 1024:.1f} KB",
                    "run_id": export_run_id,
                }
            )

        # 8. Calcular indicadores epidemiológicos con denominadores
        if (
            denominadores_path
            and os.path.exists(denominadores_path)
            and ind_file.exists()
        ):
            relacion_hojas = {
                "IAAS_Acum": "Egresos",
                "Tasa_IAAS": "Dias_Estancia",
                "NAV": "Dias_Ventilacion_Mecanica",
                "ITS": "Dias_Cateter_Central",
                "IVU": "Dias_Cateter_Urinario",
                "ISQ": ["Cirugias_Totales", "Cirugias_Limpias y con Implante"],
                "ICD": "Dias_Estancia",
                "Mortalidad": "IAAS_Acum",
            }

            archivo_indicadores_salida = instance_dir / "Indicadores.xlsx"
            archivo_detalle_salida = instance_dir / "Indicadores_detallados.xlsx"

            try:
                calcular_indicadores_excel(
                    str(ind_file),
                    denominadores_path,
                    relacion_hojas,
                    str(archivo_indicadores_salida),
                    str(archivo_detalle_salida),
                )

                if archivo_indicadores_salida.exists():
                    archivos_generados.append(
                        {
                            "nombre": "Indicadores.xlsx",
                            "descripcion": "Tasas e indicadores epidemiológicos finales calculados",
                            "tamano": f"{os.path.getsize(archivo_indicadores_salida) / 1024:.1f} KB",
                            "run_id": export_run_id,
                        }
                    )

                if archivo_detalle_salida.exists():
                    archivos_generados.append(
                        {
                            "nombre": "Indicadores_detallados.xlsx",
                            "descripcion": "Detalle analítico: numerador, denominador y factor por indicador",
                            "tamano": f"{os.path.getsize(archivo_detalle_salida) / 1024:.1f} KB",
                            "run_id": export_run_id,
                        }
                    )
            except Exception as e:
                print(f"Advertencia al calcular indicadores epidemiológicos: {e}")

        # Incluir archivo transformado base al inicio
        archivos_generados.insert(
            0,
            {
                "nombre": "base_iaas_transformado.xlsx",
                "descripcion": "Base de datos procesada y filtrada completa",
                "tamano": f"{os.path.getsize(processed_path) / 1024:.1f} KB",
                "run_id": export_run_id,
            },
        )

        return {
            "run_id": export_run_id,
            "total_original": total_filas_originales,
            "total_filtrado": total_filas_filtradas,
            "fecha_inicio": str(fecha_inicio) if fecha_inicio else "No especificada",
            "fecha_fin": str(fecha_fin) if fecha_fin else "No especificada",
            "archivos": archivos_generados,
        }

import os
import logging
from typing import Union, Optional
import pandas as pd
# Configuración básica de logs (puede ser heredada del script principal)
logger = logging.getLogger(__name__)


def load_csv(
    path: Union[str, os.PathLike],
    **kwargs
) -> Optional[pd.DataFrame]:
    """
    Carga un archivo CSV y retorna un DataFrame de Pandas de manera segura.

    Los argumentos adicionales se pasan directamente a ``pd.read_csv``
    (por ejemplo: ``usecols``, ``parse_dates``, ``sep``, ``encoding`` o
    ``dtype``).
    """
    if not os.path.exists(path):
        logger.error(f"El archivo especificado no existe en la ruta: {path}")
        return None

    if not str(path).lower().endswith(".csv"):
        logger.warning(
            f"El archivo '{path}' no parece tener una extensión CSV estándar."
        )

    try:
        try:
            df = pd.read_csv(path, **kwargs)
        except UnicodeDecodeError:
            if "encoding" in kwargs:
                raise

            df = pd.read_csv(path, encoding="latin-1", **kwargs)
            logger.info(
                f"El archivo CSV '{os.path.basename(path)}' se leyó con "
                "codificación latin-1."
            )

        logger.info(
            f"Archivo CSV '{os.path.basename(path)}' cargado exitosamente. "
            f"Dimensiones: {df.shape[0]} filas x {df.shape[1]} columnas."
        )
        return df
    except Exception as e:
        logger.error(f"Error inesperado al leer el archivo CSV '{path}': {e}")
        return None


def load_excel(
    path: Union[str, os.PathLike], 
    sheet_name: Union[str, int, list, None] = 0,
    **kwargs
) -> Optional[pd.DataFrame]:
    """
    Carga un archivo Excel y retorna un DataFrame de Pandas de manera segura.
    Parámetros:
    -----------
    path : str o PathLike
        Ruta física del archivo Excel a cargar.
    sheet_name : str, int, list o None, por defecto 0
        Nombre o índice de la(s) hoja(s) que se desean cargar.
    **kwargs : dict
        Argumentos adicionales de configuración que serán pasados directamente 
        a la función `pd.read_excel` (ej. usecols, skiprows, parse_dates, dtype).
    Retorna:
    --------
    pd.DataFrame o None:
        El DataFrame cargado con los datos o None si ocurrió algún error de lectura.
    """
    # 1. Validación de existencia del archivo
    if not os.path.exists(path):
        logger.error(f"El archivo especificado no existe en la ruta: {path}")
        return None
    # 2. Validación de extensión del archivo
    extensiones_soportadas = ('.xlsx', '.xls', '.xlsm', '.xlsb', '.odf', '.ods', '.odt')
    if not str(path).lower().endswith(extensiones_soportadas):
        logger.warning(f"El archivo '{path}' no parece tener una extensión de Excel estándar.")
    try:
        # 3. Carga genérica usando parámetros dinámicos
        # Aseguramos el motor openpyxl por defecto para archivos modernos si no se especifica otro
        engine = kwargs.pop("engine", "openpyxl")
        
        df = pd.read_excel(
            path,
            sheet_name=sheet_name,
            engine=engine,
            **kwargs
        )
        logger.info(
            f"Archivo Excel '{os.path.basename(path)}' cargado exitosamente. "
            f"Dimensiones: {df.shape[0]} filas x {df.shape[1]} columnas."
        )
        return df
    except Exception as e:
        logger.error(f"Error inesperado al leer el archivo Excel '{path}': {e}")
        return None

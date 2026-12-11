from __future__ import annotations

import gc
import re
from typing import Any

import pandas as pd

from app.edas.config import EdasConfig


class OlapConnectionError(RuntimeError):
    """Error al conectar o ejecutar consultas MDX contra el servidor OLAP."""


class OlapClient:
    """Cliente OLE DB (MSOLAP) sobre ADODB via pywin32 para ejecutar consultas MDX."""

    def __init__(self, connection_string: str | None = None, timeout: int | None = None):
        self.connection_string = connection_string or EdasConfig.build_olap_connection_string()
        self.timeout = timeout if timeout is not None else EdasConfig.OLAP_TIMEOUT

    @staticmethod
    def _import_com():
        try:
            import pythoncom
            import win32com.client
            return pythoncom, win32com.client
        except ImportError as exc:
            raise OlapConnectionError(
                "No se encontró pywin32. Instala pywin32 en el entorno virtual."
            ) from exc

    def _open_adodb_connection(self, win32_client):
        if not EdasConfig.OLAP_SERVER and "Data Source=;" in self.connection_string:
            raise OlapConnectionError(
                "Falta configurar OLAP_SERVER en el archivo .env."
            )

        try:
            conn = win32_client.Dispatch("ADODB.Connection")
            conn.ConnectionTimeout = self.timeout
            conn.CommandTimeout = self.timeout
            conn.Open(self.connection_string)
            return conn
        except Exception as exc:
            error_text = str(exc)
            if "-2146824582" in error_text or "No se encontró el proveedor especificado" in error_text:
                raise OlapConnectionError(
                    f"No se encontró el proveedor OLE DB '{EdasConfig.OLAP_PROVIDER}' para Python 64 bits. "
                    "Instala 'Microsoft Analysis Services OLE DB Provider (MSOLAP amd64)' o verifica "
                    "el valor de OLAP_PROVIDER en .env."
                ) from exc
            raise OlapConnectionError(f"Error de conexión OLAP: {exc}") from exc

    @staticmethod
    def _close_com_object(obj) -> None:
        if obj is not None:
            try:
                if obj.State != 0:
                    obj.Close()
            except Exception:
                pass

    @staticmethod
    def clean_column_name(raw_name: str) -> str:
        """Limpia nombres MDX como [Dim].[Jerarquia].[Nivel].[MEMBER_CAPTION]."""
        cleaned = raw_name.replace(".[MEMBER_CAPTION]", "")
        bracket_parts = re.findall(r"\[([^\]]+)\]", cleaned)
        if bracket_parts:
            return bracket_parts[-1]
        return raw_name.strip()

    def test_connection(self) -> tuple[bool, str]:
        """Prueba la conexión con el servidor OLAP configurado."""
        pythoncom, win32_client = self._import_com()
        pythoncom.CoInitialize()
        conn = None
        try:
            conn = self._open_adodb_connection(win32_client)
            return True, f"Conexión exitosa ({EdasConfig.OLAP_PROVIDER} -> {EdasConfig.OLAP_SERVER})"
        except OlapConnectionError as exc:
            return False, str(exc)
        finally:
            self._close_com_object(conn)
            conn = None
            gc.collect()
            pythoncom.CoUninitialize()

    def execute_mdx(self, mdx_query: str, clean_columns: bool = True) -> pd.DataFrame:
        """Ejecuta una consulta MDX y devuelve los resultados como DataFrame."""
        if not mdx_query or not mdx_query.strip():
            raise ValueError("La consulta MDX no puede estar vacía.")

        pythoncom, win32_client = self._import_com()
        pythoncom.CoInitialize()
        conn = None
        rs = None
        fields_coll = None
        try:
            conn = self._open_adodb_connection(win32_client)
            rs = win32_client.Dispatch("ADODB.Recordset")
            rs.Open(mdx_query, conn)

            fields_coll = rs.Fields
            fields = [fields_coll.Item(i).Name for i in range(fields_coll.Count)]
            if clean_columns:
                fields = self._deduplicate_columns(
                    [self.clean_column_name(col) for col in fields]
                )

            if rs.EOF:
                return pd.DataFrame(columns=fields)

            raw_cols = rs.GetRows()
            rows = list(zip(*raw_cols)) if raw_cols else []
            return pd.DataFrame(rows, columns=fields)
        except OlapConnectionError:
            raise
        except Exception as exc:
            raise OlapConnectionError(f"Error al ejecutar consulta MDX: {exc}") from exc
        finally:
            fields_coll = None
            self._close_com_object(rs)
            rs = None
            self._close_com_object(conn)
            conn = None
            gc.collect()
            pythoncom.CoUninitialize()

    @staticmethod
    def _deduplicate_columns(columns: list[str]) -> list[str]:
        seen: dict[str, int] = {}
        result: list[str] = []
        for col in columns:
            count = seen.get(col, 0)
            if count == 0:
                result.append(col)
            else:
                result.append(f"{col}_{count + 1}")
            seen[col] = count + 1
        return result

    def execute_mdx_as_dicts(self, mdx_query: str, clean_columns: bool = True) -> list[dict[str, Any]]:
        """Ejecuta una consulta MDX y devuelve una lista de diccionarios."""
        df = self.execute_mdx(mdx_query, clean_columns=clean_columns)
        return df.to_dict(orient="records")

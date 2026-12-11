from __future__ import annotations

import re
import time
from typing import Any

from app.edas.services.olap_client import OlapClient, OlapConnectionError

DEFAULT_HIDALGO_JURISDICTIONS: list[str] = [
    "01 Tula",
    "02 Tulancingo de Bravo",
    "03 Pachuca",
    "04 Huejutla",
    "05 Mineral de la Reforma",
    "06 Tizayuca",
    "07 Actopan",
    "08 Ixmiquilpan",
    "09 Zacualtipan",
    "10 Apan",
    "11 Huichapan",
    "12 Jacala",
]

DEFAULT_YEARS: list[int] = list(range(2003, 2027))

_CACHE_TTL_SECONDS = 3600
_cache: dict[str, tuple[float, Any]] = {}


def format_jurisdiccion_display(jurisdiccion: str) -> str:
    """Quita el prefijo numérico inicial ('01 Tula' -> 'Tula') para encabezados."""
    cleaned = re.sub(r"^\s*\d+\s+", "", str(jurisdiccion or "")).strip()
    return cleaned or str(jurisdiccion or "").strip()


INSTITUCION_DISPLAY_MAP: dict[str, str] = {
    "SSA": "IMSS Bienestar OPD",
    "IMSS_RO": "IMSS RO",
    "IMSS_ORD": "IMSS RO",
    "IMSS_BN": "IMSS Coplamar",
}


def format_institucion_display(institucion: str) -> str:
    """Formatea el nombre de institución para reportes HTML y PDF conservando el prefijo numérico si existe."""
    raw = str(institucion or "").strip()
    if not raw:
        return raw

    match = re.match(r"^(\d+\s+)(.+)$", raw)
    prefix = match.group(1) if match else ""
    body = (match.group(2) if match else raw).strip()
    replacement = INSTITUCION_DISPLAY_MAP.get(body.upper())
    if replacement:
        return f"{prefix}{replacement}"
    return raw


def _get_cached(key: str):
    entry = _cache.get(key)
    if entry and (time.time() - entry[0]) < _CACHE_TTL_SECONDS:
        return entry[1]
    return None


def _set_cached(key: str, value: Any) -> Any:
    _cache[key] = (time.time(), value)
    return value


def get_hidalgo_jurisdictions(entidad: str = "13 Hidalgo", force_refresh: bool = False) -> list[str]:
    """Obtiene dinámicamente las jurisdicciones de la entidad desde el cubo OLAP (con caché y respaldo)."""
    cache_key = f"jurisdicciones:{entidad}"
    if not force_refresh:
        cached = _get_cached(cache_key)
        if cached is not None:
            return cached

    ent = str(entidad).replace("]", "]]")
    mdx = f"""SELECT
  {{ [Measures].[Casos] }} ON COLUMNS,
  NON EMPTY {{
    [Jurisdicciones].[Jurisdicción].[Jurisdicción].ALLMEMBERS
  }} ON ROWS
FROM [Cubo_2003_Actual]
WHERE (
  [Entidades].[Entidad].&[{ent}]
)"""
    try:
        client = OlapClient()
        df = client.execute_mdx(mdx)
        if not df.empty and "Jurisdicción" in df.columns:
            values = [str(v).strip() for v in df["Jurisdicción"].dropna().tolist() if str(v).strip()]
            if values:
                return _set_cached(cache_key, values)
    except OlapConnectionError:
        pass

    return list(DEFAULT_HIDALGO_JURISDICTIONS)


def get_available_years(force_refresh: bool = False) -> list[int]:
    """Obtiene dinámicamente los años disponibles en el cubo OLAP (con caché y respaldo)."""
    cache_key = "anios_disponibles"
    if not force_refresh:
        cached = _get_cached(cache_key)
        if cached is not None:
            return cached

    dmv = (
        "SELECT [MEMBER_CAPTION] "
        "FROM $SYSTEM.MDSCHEMA_MEMBERS "
        "WHERE [CUBE_NAME] = 'Cubo_2003_Actual' "
        "AND [HIERARCHY_UNIQUE_NAME] = '[Años].[Año]' "
        "AND [LEVEL_NUMBER] = 1"
    )
    try:
        client = OlapClient()
        df = client.execute_mdx(dmv, clean_columns=False)
        if not df.empty and "MEMBER_CAPTION" in df.columns:
            years: list[int] = []
            for val in df["MEMBER_CAPTION"].dropna().tolist():
                try:
                    years.append(int(str(val).strip()))
                except ValueError:
                    continue
            if years:
                return _set_cached(cache_key, sorted(set(years)))
    except OlapConnectionError:
        pass

    return list(DEFAULT_YEARS)

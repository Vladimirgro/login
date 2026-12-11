from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
EDAS_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")


class EdasConfig:
    """Configuración aislada de conexión OLAP y exportación para el módulo EDAS."""

    OLAP_PROVIDER = os.getenv("OLAP_PROVIDER", "MSOLAP")
    OLAP_SERVER = os.getenv("OLAP_SERVER", "cubo.sinave.gob.mx")
    OLAP_CATALOG = os.getenv("OLAP_CATALOG", "Cubo_2003_Actual")
    OLAP_USER = os.getenv("OLAP_USER", r"PWIDGE10\cubos2015")
    OLAP_PASSWORD = os.getenv("OLAP_PASSWORD", "Cubos$2015")
    OLAP_INTEGRATED_SECURITY = os.getenv("OLAP_INTEGRATED_SECURITY", "false").lower() == "true"
    OLAP_TIMEOUT = int(os.getenv("OLAP_TIMEOUT", "60"))
    OLAP_EXTRA_PARAMS = os.getenv("OLAP_EXTRA_PARAMS", "")

    # Logo institucional opcional para Excel, PDF y HTML
    EXCEL_LOGO_PATH = os.getenv("EXCEL_LOGO_PATH", "")

    @classmethod
    def resolve_logo_path(cls) -> Path | None:
        """Devuelve la ruta al logo institucional si existe en disco."""
        if cls.EXCEL_LOGO_PATH:
            configured = Path(cls.EXCEL_LOGO_PATH)
            if not configured.is_absolute():
                configured = PROJECT_ROOT / configured
            if configured.is_file():
                return configured

        for img_dir in (EDAS_DIR / "static" / "img", PROJECT_ROOT / "app" / "static" / "img"):
            for filename in ("logo.png", "logo.jpg", "logo.jpeg"):
                candidate = img_dir / filename
                if candidate.is_file():
                    return candidate
        return None

    @classmethod
    def build_olap_connection_string(cls) -> str:
        """Construye la cadena de conexión OLE DB para MSOLAP."""
        parts = [
            f"Provider={cls.OLAP_PROVIDER}",
            f"Data Source={cls.OLAP_SERVER}",
        ]
        if cls.OLAP_CATALOG:
            parts.append(f"Initial Catalog={cls.OLAP_CATALOG}")

        if cls.OLAP_USER:
            parts.append(f"User ID={cls.OLAP_USER}")
            if cls.OLAP_PASSWORD:
                parts.append(f"Password={cls.OLAP_PASSWORD}")
        elif cls.OLAP_INTEGRATED_SECURITY:
            parts.append("Integrated Security=SSPI")

        if cls.OLAP_EXTRA_PARAMS:
            parts.append(cls.OLAP_EXTRA_PARAMS.strip(";"))

        return ";".join(parts) + ";"

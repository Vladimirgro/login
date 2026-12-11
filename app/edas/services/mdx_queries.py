from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MdxReportQuery:
    """Definición de una consulta MDX preconfigurada."""

    key: str
    title: str
    description: str
    default_mdx: str
    excel_sheet_name: str = "Reporte"
    custom_view_endpoint: str | None = None
    custom_excel_endpoint: str | None = None


def _escape_mdx_key(value: str) -> str:
    """Escapa corchetes de cierre dentro de una clave MDX &[...]."""
    return str(value).replace("]", "]]")


def build_comparative_variation_mdx(
    grupo_diagnostico: str = "Enfermedades diarreicas agudas",
    entidad: str = "13 Hidalgo",
    jurisdiccion: str = "01 Tula",
    semana_inicio: int = 1,
    semana_fin: int = 45,
    anio_base: int = 2025,
    anio_comparado: int = 2026,
) -> str:
    """Construye la consulta MDX comparativa entre dos años con variación porcentual."""
    sem_ini = f"{int(semana_inicio):02d}"
    sem_fin = f"{int(semana_fin):02d}"
    grupo = _escape_mdx_key(grupo_diagnostico)
    ent = _escape_mdx_key(entidad)
    jur = _escape_mdx_key(jurisdiccion)

    return f"""WITH
  MEMBER [Años].[Año].[Variación % vs {anio_base}] AS
    IIF(
      ISEMPTY([Años].[Año].&[{anio_base}]) OR [Años].[Año].&[{anio_base}] = 0,
      IIF([Años].[Año].&[{anio_comparado}] > 0, 1, NULL),
      ([Años].[Año].&[{anio_comparado}] - [Años].[Año].&[{anio_base}]) / [Años].[Año].&[{anio_base}]
    ),
    FORMAT_STRING = "0.00%"
SELECT
  {{
    [Años].[Año].&[{anio_base}],
    [Años].[Año].&[{anio_comparado}],
    [Años].[Año].[Variación % vs {anio_base}]
  }} ON COLUMNS,
  NONEMPTY(
    [Instituciones].[Institución].[Institución].ALLMEMBERS *
    [Municipios].[Municipio].[Municipio].ALLMEMBERS *
    [Unidades médicas].[Unidad médica].[Unidad médica].ALLMEMBERS,
    {{ [Años].[Año].&[{anio_base}], [Años].[Año].&[{anio_comparado}] }}
  ) ON ROWS
FROM (
  SELECT (
    {{ [Semanas epidemiológicas].[Semana].&[{sem_ini}] : [Semanas epidemiológicas].[Semana].&[{sem_fin}] }}
  ) ON COLUMNS
  FROM [Cubo_2003_Actual]
)
WHERE (
  [Measures].[Casos],
  [Grupos de diagnósticos].[Grupo de diagnósticos].&[{grupo}],
  [Entidades].[Entidad].&[{ent}],
  [Jurisdicciones].[Jurisdicción].&[{jur}]
)"""


def build_comparative_variation_all_jurisdictions_mdx(
    grupo_diagnostico: str = "Enfermedades diarreicas agudas",
    entidad: str = "13 Hidalgo",
    semana_inicio: int = 1,
    semana_fin: int = 45,
    anio_base: int = 2025,
    anio_comparado: int = 2026,
) -> str:
    """Construye la consulta MDX comparativa para TODAS las jurisdicciones de la entidad en una sola llamada."""
    sem_ini = f"{int(semana_inicio):02d}"
    sem_fin = f"{int(semana_fin):02d}"
    grupo = _escape_mdx_key(grupo_diagnostico)
    ent = _escape_mdx_key(entidad)

    return f"""WITH
  MEMBER [Años].[Año].[Variación % vs {anio_base}] AS
    IIF(
      ISEMPTY([Años].[Año].&[{anio_base}]) OR [Años].[Año].&[{anio_base}] = 0,
      IIF([Años].[Año].&[{anio_comparado}] > 0, 1, NULL),
      ([Años].[Año].&[{anio_comparado}] - [Años].[Año].&[{anio_base}]) / [Años].[Año].&[{anio_base}]
    ),
    FORMAT_STRING = "0.00%"
SELECT
  {{
    [Años].[Año].&[{anio_base}],
    [Años].[Año].&[{anio_comparado}],
    [Años].[Año].[Variación % vs {anio_base}]
  }} ON COLUMNS,
  NONEMPTY(
    [Jurisdicciones].[Jurisdicción].[Jurisdicción].ALLMEMBERS *
    [Instituciones].[Institución].[Institución].ALLMEMBERS *
    [Municipios].[Municipio].[Municipio].ALLMEMBERS *
    [Unidades médicas].[Unidad médica].[Unidad médica].ALLMEMBERS,
    {{ [Años].[Año].&[{anio_base}], [Años].[Año].&[{anio_comparado}] }}
  ) ON ROWS
FROM (
  SELECT (
    {{ [Semanas epidemiológicas].[Semana].&[{sem_ini}] : [Semanas epidemiológicas].[Semana].&[{sem_fin}] }}
  ) ON COLUMNS
  FROM [Cubo_2003_Actual]
)
WHERE (
  [Measures].[Casos],
  [Grupos de diagnósticos].[Grupo de diagnósticos].&[{grupo}],
  [Entidades].[Entidad].&[{ent}]
)"""


EDAS_TULA_FILTERS = {
    "grupo_diagnostico": "Enfermedades diarreicas agudas",
    "entidad": "13 Hidalgo",
    "jurisdiccion": "01 Tula",
    "semana_inicio": 1,
    "semana_fin": 45,
    "anio_base": 2025,
    "anio_comparado": 2026,
}


# Catálogo de consultas MDX sobre el cubo real Cubo_2003_Actual
PREDEFINED_QUERIES: dict[str, MdxReportQuery] = {
    "edas_tula_2025_2026": MdxReportQuery(
        key="edas_tula_2025_2026",
        title="EDAS por Institución (Dinámico)",
        description=(
            "Enfermedades diarreicas agudas por Institución, Municipio y Unidad médica "
            "con selección de Jurisdicción, Semana acumulada y Años comparados."
        ),
        excel_sheet_name="EDAS por Institucion",
        default_mdx=build_comparative_variation_mdx(**EDAS_TULA_FILTERS),
        custom_view_endpoint="edas.edas_tula_html",
        custom_excel_endpoint="edas.edas_tula_excel",
    ),
    "casos_nuevas_enfermedades": MdxReportQuery(
        key="casos_nuevas_enfermedades",
        title="Casos por Padecimiento (Hidalgo 2026)",
        description="Total de casos nuevos por padecimiento en Hidalgo para el año 2026.",
        excel_sheet_name="Casos Hidalgo 2026",
        default_mdx="""SELECT
  NON EMPTY {
    [Measures].[Casos]
  } ON COLUMNS,
  NON EMPTY {
    [Padecimientos].[Padecimiento].[Padecimiento].ALLMEMBERS
  } ON ROWS
FROM [Cubo_2003_Actual]
WHERE (
  [Entidades].[Entidad].&[13 Hidalgo],
  [Años].[Año].&[2026]
)""",
    ),
    "resumen_por_jurisdiccion": MdxReportQuery(
        key="resumen_por_jurisdiccion",
        title="Resumen por Jurisdicción (Hidalgo 2026)",
        description="Casos nuevos desglosados por jurisdicción y padecimiento en Hidalgo 2026.",
        excel_sheet_name="Por Jurisdiccion",
        default_mdx="""SELECT
  NON EMPTY {
    [Measures].[Casos]
  } ON COLUMNS,
  NON EMPTY {
    [Jurisdicciones].[Jurisdicción].[Jurisdicción].ALLMEMBERS *
    [Padecimientos].[Padecimiento].[Padecimiento].ALLMEMBERS
  } ON ROWS
FROM [Cubo_2003_Actual]
WHERE (
  [Entidades].[Entidad].&[13 Hidalgo],
  [Años].[Año].&[2026]
)""",
    ),
}


def get_query_definition(key: str) -> MdxReportQuery | None:
    return PREDEFINED_QUERIES.get(key)


def list_query_definitions() -> list[MdxReportQuery]:
    return list(PREDEFINED_QUERIES.values())

from __future__ import annotations

import re
from dataclasses import dataclass
from io import BytesIO
from typing import Any

import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

from app.edas.services.olap_catalog import format_institucion_display


WEEKS_52: list[str] = [f"{w:02d}" for w in range(1, 53)]


@dataclass
class EndemicChannelData:
    """Datos calculados de un canal endémico semanal (metodología de cuartiles Q1, Q2, Q3)."""

    key: str
    title: str
    scope_label: str
    is_general: bool
    anio_objetivo: int
    hist_years: list[int]
    weeks: list[str]
    semana_corte: int
    yearly_rows: dict[int, list[int]]
    q1: list[float]
    q2: list[float]
    q3: list[float]
    current_cases: list[int | None]
    current_week_zone: str
    current_week_zone_key: str
    current_week_stats: dict[str, Any]


def _escape_mdx_key(value: str) -> str:
    return str(value).replace("]", "]]")


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_") or "canal"


def build_endemic_channel_mdx(
    grupo_diagnostico: str = "Enfermedades diarreicas agudas",
    entidad: str = "13 Hidalgo",
    jurisdiccion: str = "01 Tula",
    anio_objetivo: int = 2026,
    history_years: int = 7,
    min_cube_year: int = 2003,
) -> str:
    """Consulta MDX semanal (semanas 01 a 52) por Institución y Años históricos + año objetivo."""
    hist_start = max(int(anio_objetivo) - int(history_years), int(min_cube_year))
    anio_end = int(anio_objetivo)
    grupo = _escape_mdx_key(grupo_diagnostico)
    ent = _escape_mdx_key(entidad)
    jur = _escape_mdx_key(jurisdiccion)

    return f"""SELECT
  {{
    [Semanas epidemiológicas].[Semana].&[01] : [Semanas epidemiológicas].[Semana].&[52]
  }} ON COLUMNS,
  NONEMPTY(
    [Instituciones].[Institución].[Institución].ALLMEMBERS *
    {{ [Años].[Año].&[{hist_start}] : [Años].[Año].&[{anio_end}] }},
    {{ [Semanas epidemiológicas].[Semana].&[01] : [Semanas epidemiológicas].[Semana].&[52] }}
  ) ON ROWS
FROM [Cubo_2003_Actual]
WHERE (
  [Measures].[Casos],
  [Grupos de diagnósticos].[Grupo de diagnósticos].&[{grupo}],
  [Entidades].[Entidad].&[{ent}],
  [Jurisdicciones].[Jurisdicción].&[{jur}]
)"""


def build_endemic_channel_all_jurisdictions_mdx(
    grupo_diagnostico: str = "Enfermedades diarreicas agudas",
    entidad: str = "13 Hidalgo",
    anio_objetivo: int = 2026,
    history_years: int = 7,
    min_cube_year: int = 2003,
) -> str:
    """Consulta MDX semanal (01..52) para TODAS las jurisdicciones de la entidad en una sola llamada."""
    hist_start = max(int(anio_objetivo) - int(history_years), int(min_cube_year))
    anio_end = int(anio_objetivo)
    grupo = _escape_mdx_key(grupo_diagnostico)
    ent = _escape_mdx_key(entidad)

    return f"""SELECT
  {{
    [Semanas epidemiológicas].[Semana].&[01] : [Semanas epidemiológicas].[Semana].&[52]
  }} ON COLUMNS,
  NONEMPTY(
    [Jurisdicciones].[Jurisdicción].[Jurisdicción].ALLMEMBERS *
    [Instituciones].[Institución].[Institución].ALLMEMBERS *
    {{ [Años].[Año].&[{hist_start}] : [Años].[Año].&[{anio_end}] }},
    {{ [Semanas epidemiológicas].[Semana].&[01] : [Semanas epidemiológicas].[Semana].&[52] }}
  ) ON ROWS
FROM [Cubo_2003_Actual]
WHERE (
  [Measures].[Casos],
  [Grupos de diagnósticos].[Grupo de diagnósticos].&[{grupo}],
  [Entidades].[Entidad].&[{ent}]
)"""


def _classify_zone(cases: int, q1: float, q2: float, q3: float) -> tuple[str, str]:
    """Clasifica el nivel de casos respecto a los límites Q1, Q2 y Q3 del corredor endémico."""
    if cases > q3:
        return "Zona de Epidemia", "epidemia"
    if cases > q2:
        return "Zona de Alarma", "alarma"
    if cases > q1:
        return "Zona de Seguridad", "seguridad"
    return "Zona de Éxito", "exito"


def _compute_quartiles_for_matrix(hist_matrix: np.ndarray) -> tuple[list[float], list[float], list[float]]:
    """
    Calcula Q1, Q2 y Q3 por semana siguiendo la metodología del archivo de referencia:
    - Para 7 años históricos (estándar):
        Q3 = LARGE(vals, 2)     -> 2.º mayor valor
        Q2 = QUARTILE(vals, 2)  -> mediana
        Q1 = SMALL(vals, 2)     -> 2.º menor valor
    - Si hay menos de 7 años disponibles (ej. años muy antiguos), usa cuartiles estándar P25/P50/P75.
    """
    n_years, n_weeks = hist_matrix.shape
    if n_years == 0:
        zeros = [0.0] * n_weeks
        return zeros, list(zeros), list(zeros)

    q1_list: list[float] = []
    q2_list: list[float] = []
    q3_list: list[float] = []

    for w_idx in range(n_weeks):
        col = np.sort(hist_matrix[:, w_idx].astype(float))
        if n_years == 7:
            q1_val = float(col[1])          # SMALL(..., 2)
            q2_val = float(np.median(col))  # QUARTILE(..., 2)
            q3_val = float(col[-2])         # LARGE(..., 2)
        else:
            q1_val = float(np.percentile(col, 25))
            q2_val = float(np.percentile(col, 50))
            q3_val = float(np.percentile(col, 75))
        q1_list.append(q1_val)
        q2_list.append(q2_val)
        q3_list.append(q3_val)

    return q1_list, q2_list, q3_list


def _build_channel_from_year_table(
    key: str,
    title: str,
    scope_label: str,
    is_general: bool,
    yearly_rows: dict[int, list[int]],
    hist_years: list[int],
    anio_objetivo: int,
    semana_corte: int,
) -> EndemicChannelData:
    if hist_years:
        hist_matrix = np.array([yearly_rows[y] for y in hist_years], dtype=float)
    else:
        hist_matrix = np.zeros((0, 52), dtype=float)

    q1, q2, q3 = _compute_quartiles_for_matrix(hist_matrix)
    target_series = yearly_rows.get(anio_objetivo, [0] * 52)
    current_cases: list[int | None] = [
        int(target_series[i]) if (i + 1) <= semana_corte else None
        for i in range(52)
    ]

    idx_corte = max(0, min(semana_corte - 1, 51))
    casos_corte = int(target_series[idx_corte])
    zone_label, zone_key = _classify_zone(casos_corte, q1[idx_corte], q2[idx_corte], q3[idx_corte])

    return EndemicChannelData(
        key=key,
        title=title,
        scope_label=scope_label,
        is_general=is_general,
        anio_objetivo=anio_objetivo,
        hist_years=list(hist_years),
        weeks=list(WEEKS_52),
        semana_corte=semana_corte,
        yearly_rows=yearly_rows,
        q1=q1,
        q2=q2,
        q3=q3,
        current_cases=current_cases,
        current_week_zone=zone_label,
        current_week_zone_key=zone_key,
        current_week_stats={
            "week": f"{semana_corte:02d}",
            "cases": casos_corte,
            "q1": round(q1[idx_corte], 1),
            "q2": round(q2[idx_corte], 1),
            "q3": round(q3[idx_corte], 1),
        },
    )


def compute_endemic_channels(
    raw_df: pd.DataFrame,
    jurisdiccion_display: str,
    anio_objetivo: int = 2026,
    semana_fin: int = 45,
    history_years: int = 7,
    min_cube_year: int = 2003,
    institution_order: list[str] | None = None,
    format_institutions: bool = False,
) -> list[EndemicChannelData]:
    """
    Construye el Canal Endémico General de la Jurisdicción + 1 Canal Endémico por cada Institución.
    """
    anio_objetivo = int(anio_objetivo)
    semana_corte = max(1, min(int(semana_fin), 52))
    hist_start = max(anio_objetivo - int(history_years), int(min_cube_year))
    hist_years = list(range(hist_start, anio_objetivo))
    all_years = hist_years + [anio_objetivo]

    if raw_df is None or raw_df.empty:
        return []

    df = raw_df.copy()
    if "Institución" not in df.columns or "Año" not in df.columns:
        return []

    df["Institución"] = df["Institución"].fillna("").astype(str).str.strip()
    df["Año"] = pd.to_numeric(df["Año"], errors="coerce")
    df = df.dropna(subset=["Año"])
    df["Año"] = df["Año"].astype(int)

    for w in WEEKS_52:
        if w not in df.columns:
            df[w] = 0
        df[w] = pd.to_numeric(df[w], errors="coerce").fillna(0).astype(int)

    channels: list[EndemicChannelData] = []

    # 1. Canal Endémico General de la Jurisdicción (suma de todas las instituciones por año y semana)
    gen_grouped = df.groupby("Año")[WEEKS_52].sum()
    gen_yearly: dict[int, list[int]] = {}
    for y in all_years:
        if y in gen_grouped.index:
            gen_yearly[y] = [int(v) for v in gen_grouped.loc[y, WEEKS_52].tolist()]
        else:
            gen_yearly[y] = [0] * 52

    channels.append(
        _build_channel_from_year_table(
            key="general",
            title=f"Canal Endémico General · Jurisdicción {jurisdiccion_display}",
            scope_label=f"General (Jurisdicción {jurisdiccion_display})",
            is_general=True,
            yearly_rows=gen_yearly,
            hist_years=hist_years,
            anio_objetivo=anio_objetivo,
            semana_corte=semana_corte,
        )
    )

    # 2. Canal Endémico por cada Institución
    available_insts = sorted(i for i in df["Institución"].unique().tolist() if i)
    if institution_order:
        ordered = [i for i in institution_order if i in available_insts]
        for i in available_insts:
            if i not in ordered:
                ordered.append(i)
    else:
        ordered = available_insts

    for inst_name in ordered:
        inst_df = df[df["Institución"] == inst_name]
        inst_grouped = inst_df.groupby("Año")[WEEKS_52].sum()
        inst_yearly: dict[int, list[int]] = {}
        for y in all_years:
            if y in inst_grouped.index:
                inst_yearly[y] = [int(v) for v in inst_grouped.loc[y, WEEKS_52].tolist()]
            else:
                inst_yearly[y] = [0] * 52

        inst_label = format_institucion_display(inst_name) if format_institutions else inst_name
        channels.append(
            _build_channel_from_year_table(
                key=f"inst_{_slugify(inst_name)}",
                title=f"Canal Endémico · {inst_label}",
                scope_label=inst_label,
                is_general=False,
                yearly_rows=inst_yearly,
                hist_years=hist_years,
                anio_objetivo=anio_objetivo,
                semana_corte=semana_corte,
            )
        )

    return channels


def render_endemic_channel_png(
    channel: EndemicChannelData,
    width_in: float = 8.4,
    height_in: float = 3.35,
    dpi: int = 180,
) -> BytesIO:
    """
    Renderiza la gráfica del canal endémico en PNG (sin usar pyplot global, seguro para hilos Flask)
    con los colores exactos del corredor de referencia:
    - Zona de Éxito (0 -> Q1): Verde #008000 / borde #339933
    - Zona de Seguridad (Q1 -> Q2): Amarillo #FFFF99
    - Zona de Alarma (Q2 -> Q3): Rojo #FF0000
    - Zona de Epidemia (> Q3): Blanco #FFFFFF
    - Casos incidentes (año objetivo): Línea azul #0000FF
    """
    fig = Figure(figsize=(width_in, height_in), dpi=dpi, facecolor="white")
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.set_facecolor("white")

    x = np.arange(1, 53)
    q1 = np.array(channel.q1, dtype=float)
    q2 = np.array(channel.q2, dtype=float)
    q3 = np.array(channel.q3, dtype=float)

    ax.fill_between(x, 0, q1, color="#008000", alpha=0.88, linewidth=0)
    ax.plot(x, q1, color="#339933", linewidth=0.9)

    ax.fill_between(x, q1, q2, color="#FFFF99", alpha=0.95, linewidth=0)
    ax.plot(x, q2, color="#D4B800", linewidth=0.6)

    ax.fill_between(x, q2, q3, color="#FF0000", alpha=0.85, linewidth=0)
    ax.plot(x, q3, color="#CC0000", linewidth=0.9)

    valid_x = [i + 1 for i, v in enumerate(channel.current_cases) if v is not None]
    valid_y = [v for v in channel.current_cases if v is not None]
    if valid_x:
        ax.plot(valid_x, valid_y, color="#0000FF", linewidth=2.0, zorder=5)
        ax.scatter([valid_x[-1]], [valid_y[-1]], color="#0000FF", s=26, zorder=6)

    max_y = max(
        float(np.max(q3)) if len(q3) else 0.0,
        float(max(valid_y)) if valid_y else 0.0,
        5.0,
    )
    ax.set_ylim(0, max_y * 1.15)
    ax.set_xlim(1, 52)
    ax.set_xticks([1, 4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52])
    ax.tick_params(axis="both", labelsize=8, colors="#334155")
    ax.grid(axis="y", linestyle="--", linewidth=0.45, color="#CBD5E1", alpha=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")

    ax.set_xlabel("Semana epidemiológica", fontsize=8.5, color="#334155", fontweight="bold")
    ax.set_ylabel("Casos", fontsize=8.5, color="#334155", fontweight="bold")

    legend_handles = [
        Patch(facecolor="#008000", edgecolor="#339933", alpha=0.88, label="Éxito"),
        Patch(facecolor="#FFFF99", edgecolor="#D4B800", label="Seguridad"),
        Patch(facecolor="#FF0000", edgecolor="#CC0000", alpha=0.85, label="Alarma"),
        Patch(facecolor="#FFFFFF", edgecolor="#94A3B8", label="Epidemia"),
        Line2D([0], [0], color="#0000FF", lw=2.0, label=f"Casos {channel.anio_objetivo}"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.22),
        ncol=5,
        frameon=False,
        fontsize=7.5,
        handlelength=1.4,
        columnspacing=1.1,
    )

    fig.tight_layout(rect=[0, 0.04, 1, 1])

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
    buf.seek(0)
    return buf


def build_plotly_chart_spec(channel: EndemicChannelData) -> dict[str, Any]:
    """Construye la especificación JSON de Plotly.js con los colores exactos del corredor endémico."""
    weeks = list(range(1, 53))
    hist_label = (
        f"{channel.hist_years[0]}-{channel.hist_years[-1]}"
        if channel.hist_years
        else "histórico"
    )

    traces = [
        {
            "name": "Zona de Éxito (Q1)",
            "type": "scatter",
            "mode": "lines",
            "x": weeks,
            "y": channel.q1,
            "fill": "tozeroy",
            "fillcolor": "rgba(0, 128, 0, 0.85)",
            "line": {"color": "#339933", "width": 1},
            "hovertemplate": "Sem %{x}<br>Q1 (Éxito): %{y:.1f}<extra></extra>",
        },
        {
            "name": "Zona de Seguridad (Q2)",
            "type": "scatter",
            "mode": "lines",
            "x": weeks,
            "y": channel.q2,
            "fill": "tonexty",
            "fillcolor": "rgba(255, 255, 153, 0.95)",
            "line": {"color": "#D4B800", "width": 0.8},
            "hovertemplate": "Sem %{x}<br>Q2 (Mediana): %{y:.1f}<extra></extra>",
        },
        {
            "name": "Zona de Alarma (Q3)",
            "type": "scatter",
            "mode": "lines",
            "x": weeks,
            "y": channel.q3,
            "fill": "tonexty",
            "fillcolor": "rgba(255, 0, 0, 0.85)",
            "line": {"color": "#CC0000", "width": 1},
            "hovertemplate": "Sem %{x}<br>Q3 (Alarma): %{y:.1f}<extra></extra>",
        },
        {
            "name": f"Casos {channel.anio_objetivo}",
            "type": "scatter",
            "mode": "lines+markers",
            "x": weeks,
            "y": channel.current_cases,
            "connectgaps": False,
            "line": {"color": "#0000FF", "width": 2.5},
            "marker": {"color": "#0000FF", "size": 4},
            "hovertemplate": f"Sem %{{x}}<br>Casos {channel.anio_objetivo}: %{{y:,}}<extra></extra>",
        },
    ]

    max_y = max(
        max(channel.q3) if channel.q3 else 0.0,
        max((v for v in channel.current_cases if v is not None), default=0),
        5,
    )

    layout = {
        "title": {
            "text": f"{channel.title}<br><sup>Serie histórica {hist_label} · Zona de Epidemia en fondo blanco (> Q3)</sup>",
            "font": {"size": 14, "color": "#691B31"},
            "x": 0.5,
        },
        "paper_bgcolor": "#FFFFFF",
        "plot_bgcolor": "#FFFFFF",
        "margin": {"l": 52, "r": 20, "t": 58, "b": 62},
        "height": 340,
        "hovermode": "x unified",
        "xaxis": {
            "title": "Semana epidemiológica",
            "range": [1, 52],
            "dtick": 4,
            "tick0": 1,
            "gridcolor": "#F1F5F9",
        },
        "yaxis": {
            "title": "Casos",
            "range": [0, round(max_y * 1.15, 1)],
            "gridcolor": "#E2E8F0",
            "rangemode": "tozero",
        },
        "legend": {
            "orientation": "h",
            "x": 0.5,
            "xanchor": "center",
            "y": -0.24,
        },
    }

    return {"data": traces, "layout": layout}

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path
import re
import zipfile

import pandas as pd
import plotly
from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, send_file, url_for
from flask_login import login_required

from app.decorators.rbac_decorators import requiere_permiso
from app.edas.config import EdasConfig
from app.edas.services.endemic_channel import (
    EndemicChannelData,
    build_endemic_channel_all_jurisdictions_mdx,
    build_endemic_channel_mdx,
    build_plotly_chart_spec,
    compute_endemic_channels,
)
from app.edas.services.excel_exporter import ExcelReportExporter
from app.edas.services.mdx_queries import (
    EDAS_TULA_FILTERS,
    build_comparative_variation_all_jurisdictions_mdx,
    build_comparative_variation_mdx,
    get_query_definition,
    list_query_definitions,
)
from app.edas.services.olap_catalog import (
    format_institucion_display,
    format_jurisdiccion_display,
    get_available_years,
    get_hidalgo_jurisdictions,
)
from app.edas.services.olap_client import OlapClient, OlapConnectionError
from app.edas.services.pdf_exporter import PdfReportExporter

edas_bp = Blueprint("edas", __name__, template_folder="../templates/edas")


def _parse_int(value: str | None, default: int, min_val: int | None = None, max_val: int | None = None) -> int:
    try:
        parsed = int(str(value).strip())
    except (TypeError, ValueError):
        return default
    if min_val is not None:
        parsed = max(parsed, min_val)
    if max_val is not None:
        parsed = min(parsed, max_val)
    return parsed


def _resolve_edas_filters() -> tuple[dict, list[str], list[int]]:
    """Lee y valida los filtros dinámicos desde query params junto con los catálogos OLAP."""
    entidad = EDAS_TULA_FILTERS["entidad"]
    jurisdictions = get_hidalgo_jurisdictions(entidad=entidad)
    years = get_available_years()

    req_jur = (request.args.get("jurisdiccion") or "").strip()
    jurisdiccion = req_jur if req_jur in jurisdictions else (
        EDAS_TULA_FILTERS["jurisdiccion"] if EDAS_TULA_FILTERS["jurisdiccion"] in jurisdictions else jurisdictions[0]
    )

    semana_fin = _parse_int(request.args.get("semana"), EDAS_TULA_FILTERS["semana_fin"], 1, 53)

    default_comp = max(years) if years else EDAS_TULA_FILTERS["anio_comparado"]
    default_base = (default_comp - 1) if (default_comp - 1) in years else (years[0] if years else EDAS_TULA_FILTERS["anio_base"])

    anio_base = _parse_int(request.args.get("anio_base"), default_base)
    anio_comparado = _parse_int(request.args.get("anio_comparado"), default_comp)

    if years and anio_base not in years:
        anio_base = default_base
    if years and anio_comparado not in years:
        anio_comparado = default_comp

    filters = {
        "grupo_diagnostico": EDAS_TULA_FILTERS["grupo_diagnostico"],
        "entidad": entidad,
        "jurisdiccion": jurisdiccion,
        "jurisdiccion_display": format_jurisdiccion_display(jurisdiccion),
        "semana_inicio": 1,
        "semana_fin": semana_fin,
        "anio_base": anio_base,
        "anio_comparado": anio_comparado,
    }
    return filters, jurisdictions, years


def _prepare_comparative_dataframe(
    df: pd.DataFrame,
    anio_base: int = 2025,
    anio_comparado: int = 2026,
) -> tuple[pd.DataFrame, list[dict], dict]:
    """Normaliza tipos, agrupa por Institución con subtotales y calcula Total General solo por columna."""
    col_base = str(anio_base)
    col_comp = str(anio_comparado)
    col_var = f"Variación % vs {anio_base}"

    clean_df = df.copy()
    for col in ("Institución", "Municipio", "Unidad médica"):
        if col not in clean_df.columns:
            clean_df[col] = ""
        clean_df[col] = clean_df[col].fillna("").astype(str)

    for col in (col_base, col_comp):
        if col not in clean_df.columns:
            clean_df[col] = 0
        clean_df[col] = pd.to_numeric(clean_df[col], errors="coerce").fillna(0).astype(int)

    def _calc_var(base: int, comp: int) -> float | None:
        if base == 0:
            return 1.0 if comp > 0 else None
        return (comp - base) / base

    clean_df[col_var] = [
        _calc_var(b, c) for b, c in zip(clean_df[col_base].tolist(), clean_df[col_comp].tolist())
    ]

    institution_groups: list[dict] = []
    if not clean_df.empty:
        for inst_name, group_df in clean_df.groupby("Institución", sort=True):
            municipalities: list[dict] = []
            for muni_name, muni_df in group_df.groupby("Municipio", sort=True):
                m_base = int(muni_df[col_base].sum())
                m_comp = int(muni_df[col_comp].sum())
                municipalities.append(
                    {
                        "name": muni_name,
                        "rows": muni_df.to_dict(orient="records"),
                        "row_count": len(muni_df),
                        "total_base": m_base,
                        "total_comp": m_comp,
                        "total_var": _calc_var(m_base, m_comp),
                    }
                )

            sub_base = int(group_df[col_base].sum())
            sub_comp = int(group_df[col_comp].sum())
            institution_groups.append(
                {
                    "name": inst_name,
                    "display_name": format_institucion_display(inst_name),
                    "municipalities": municipalities,
                    "rows": group_df.to_dict(orient="records"),
                    "row_count": len(group_df),
                    "total_base": sub_base,
                    "total_comp": sub_comp,
                    "total_var": _calc_var(sub_base, sub_comp),
                }
            )

    total_base = int(clean_df[col_base].sum()) if not clean_df.empty else 0
    total_comp = int(clean_df[col_comp].sum()) if not clean_df.empty else 0

    summary = {
        "row_count": len(clean_df),
        "institution_count": len(institution_groups),
        "total_base": total_base,
        "total_comp": total_comp,
        "total_var": _calc_var(total_base, total_comp),
        "col_base": col_base,
        "col_comp": col_comp,
        "col_var": col_var,
    }
    return clean_df, institution_groups, summary


def _fetch_endemic_channels(
    client: OlapClient,
    filters: dict,
    institution_order: list[str] | None = None,
    format_institutions: bool = False,
) -> tuple[list[EndemicChannelData], str]:
    """Ejecuta la consulta semanal histórica y calcula los canales endémicos (General + por Institución)."""
    canal_mdx = build_endemic_channel_mdx(
        grupo_diagnostico=filters["grupo_diagnostico"],
        entidad=filters["entidad"],
        jurisdiccion=filters["jurisdiccion"],
        anio_objetivo=filters["anio_comparado"],
    )
    raw_canal_df = client.execute_mdx(canal_mdx)
    channels = compute_endemic_channels(
        raw_df=raw_canal_df,
        jurisdiccion_display=filters["jurisdiccion_display"],
        anio_objetivo=filters["anio_comparado"],
        semana_fin=filters["semana_fin"],
        institution_order=institution_order,
        format_institutions=format_institutions,
    )
    return channels, canal_mdx


def build_all_jurisdictions_pdfs_zip(
    all_comp_df: pd.DataFrame,
    all_canal_df: pd.DataFrame,
    jurisdictions: list[str],
    base_filters: dict,
    logo_path: Path | str | None = None,
) -> BytesIO:
    """Genera un archivo ZIP en memoria con 1 informe PDF individual por cada jurisdicción."""
    zip_buffer = BytesIO()
    exporter = PdfReportExporter()

    comp_df = all_comp_df.copy() if all_comp_df is not None else pd.DataFrame()
    if not comp_df.empty and "Jurisdicción" in comp_df.columns:
        comp_df["Jurisdicción"] = comp_df["Jurisdicción"].fillna("").astype(str).str.strip()

    canal_df = all_canal_df.copy() if all_canal_df is not None else pd.DataFrame()
    if not canal_df.empty and "Jurisdicción" in canal_df.columns:
        canal_df["Jurisdicción"] = canal_df["Jurisdicción"].fillna("").astype(str).str.strip()

    with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for jur in jurisdictions:
            jur_clean = str(jur).strip()
            jur_display = format_jurisdiccion_display(jur_clean)
            jur_filters = {
                **base_filters,
                "jurisdiccion": jur_clean,
                "jurisdiccion_display": jur_display,
            }

            if not comp_df.empty and "Jurisdicción" in comp_df.columns:
                jur_comp_df = comp_df[comp_df["Jurisdicción"] == jur_clean]
            else:
                jur_comp_df = pd.DataFrame()

            _, institution_groups, summary = _prepare_comparative_dataframe(
                jur_comp_df,
                anio_base=jur_filters["anio_base"],
                anio_comparado=jur_filters["anio_comparado"],
            )
            inst_order = [g["name"] for g in institution_groups]

            if not canal_df.empty and "Jurisdicción" in canal_df.columns:
                jur_canal_df = canal_df[canal_df["Jurisdicción"] == jur_clean]
            else:
                jur_canal_df = pd.DataFrame()

            endemic_channels = compute_endemic_channels(
                raw_df=jur_canal_df,
                jurisdiccion_display=jur_display,
                anio_objetivo=jur_filters["anio_comparado"],
                semana_fin=jur_filters["semana_fin"],
                institution_order=inst_order,
                format_institutions=True,
            )

            pdf_stream = exporter.build_comparative_variation_pdf(
                institution_groups=institution_groups,
                summary=summary,
                filters=jur_filters,
                logo_path=logo_path,
                endemic_channels=endemic_channels,
            )

            slug_jur = re.sub(r"[^A-Za-z0-9]+", "_", jur_clean).strip("_")
            pdf_filename = (
                f"EDAS_{slug_jur}_Sem{jur_filters['semana_fin']:02d}_"
                f"{jur_filters['anio_base']}_vs_{jur_filters['anio_comparado']}.pdf"
            )
            zf.writestr(pdf_filename, pdf_stream.getvalue())

    zip_buffer.seek(0)
    return zip_buffer


@edas_bp.route("/", methods=["GET"])
@login_required
@requiere_permiso("edas.ver")
def index():
    """Portada del Módulo EDAS con acceso directo mediante el botón 'Informe EDAS'."""
    return render_template("edas/index.html")


@edas_bp.route("/panel", methods=["GET"])
@login_required
@requiere_permiso("edas.ver")
def panel():
    """Panel principal OLAP de EDAS con prueba de conexión y accesos rápidos a todas las funcionalidades."""
    olap_config = {
        "provider": EdasConfig.OLAP_PROVIDER,
        "server": EdasConfig.OLAP_SERVER or "(Sin configurar)",
        "catalog": EdasConfig.OLAP_CATALOG or "(Opcional / por defecto)",
        "configured": bool(EdasConfig.OLAP_SERVER),
    }
    return render_template(
        "edas/panel.html",
        olap_config=olap_config,
        predefined_queries=list_query_definitions(),
    )


@edas_bp.route("/olap/test", methods=["POST"])
@login_required
@requiere_permiso("edas.ver")
def test_olap_connection():
    """Endpoint para probar la conexión MSOLAP desde el panel."""
    client = OlapClient()
    ok, message = client.test_connection()
    return jsonify({"ok": ok, "message": message}), (200 if ok else 502)


@edas_bp.route("/consultas", methods=["GET", "POST"])
@login_required
@requiere_permiso("edas.ver")
def query_explorer():
    """Vista HTML para ejecutar consultas MDX y visualizar los resultados."""
    queries = list_query_definitions()
    selected_key = request.values.get("preset", "")
    preset = get_query_definition(selected_key) if selected_key else None

    mdx_query = request.form.get("mdx_query") if request.method == "POST" else None
    if mdx_query is None:
        mdx_query = preset.default_mdx if preset else (queries[0].default_mdx if queries else "")

    columns: list[str] = []
    rows: list[dict] = []
    error: str | None = None
    row_count: int | None = None

    if request.method == "POST" and mdx_query.strip():
        try:
            client = OlapClient()
            df = client.execute_mdx(mdx_query)
            columns = list(df.columns)
            rows = df.fillna("").to_dict(orient="records")
            row_count = len(rows)
        except (OlapConnectionError, ValueError) as exc:
            error = str(exc)

    return render_template(
        "edas/query.html",
        queries=queries,
        selected_key=selected_key,
        mdx_query=mdx_query,
        columns=columns,
        rows=rows,
        row_count=row_count,
        error=error,
    )


@edas_bp.route("/reportes/", methods=["GET"])
@login_required
@requiere_permiso("edas.ver")
def reports_catalog():
    """Catálogo de reportes con formato predefinido para vista HTML y descarga en Excel/PDF."""
    return render_template("edas/reports.html", reports=list_query_definitions())


@edas_bp.route("/assets/plotly.min.js", methods=["GET"])
@login_required
@requiere_permiso("edas.ver")
def serve_plotly_js():
    """Sirve plotly.min.js desde el paquete local para gráficos interactivos sin depender de CDN."""
    plotly_js = Path(plotly.__file__).resolve().parent / "package_data" / "plotly.min.js"
    if not plotly_js.is_file():
        abort(404)
    return send_file(plotly_js, mimetype="application/javascript", max_age=86400)


@edas_bp.route("/assets/logo", methods=["GET"])
@login_required
@requiere_permiso("edas.ver")
def serve_logo():
    """Sirve el logo institucional configurado para EDAS si existe."""
    logo_path = EdasConfig.resolve_logo_path()
    if not logo_path or not logo_path.is_file():
        abort(404)
    return send_file(logo_path, max_age=86400)


@edas_bp.route("/reportes/edas-institucion", methods=["GET"])
@edas_bp.route("/reportes/edas-tula-2025-2026", methods=["GET"])
@login_required
@requiere_permiso("edas.ver")
def edas_tula_html():
    """Vista HTML dinámica del informe EDAS por Institución con filtros seleccionables y canales endémicos."""
    filters, jurisdictions, years = _resolve_edas_filters()
    mdx_query = build_comparative_variation_mdx(
        grupo_diagnostico=filters["grupo_diagnostico"],
        entidad=filters["entidad"],
        jurisdiccion=filters["jurisdiccion"],
        semana_inicio=1,
        semana_fin=filters["semana_fin"],
        anio_base=filters["anio_base"],
        anio_comparado=filters["anio_comparado"],
    )

    institution_groups: list[dict] = []
    endemic_channels: list[EndemicChannelData] = []
    endemic_charts: list[dict] = []
    canal_mdx = ""
    summary = {
        "row_count": 0,
        "institution_count": 0,
        "total_base": 0,
        "total_comp": 0,
        "total_var": None,
        "col_base": str(filters["anio_base"]),
        "col_comp": str(filters["anio_comparado"]),
        "col_var": f"Variación % vs {filters['anio_base']}",
    }
    error: str | None = None

    try:
        client = OlapClient()
        raw_df = client.execute_mdx(mdx_query)
        _, institution_groups, summary = _prepare_comparative_dataframe(
            raw_df,
            anio_base=filters["anio_base"],
            anio_comparado=filters["anio_comparado"],
        )
        inst_order = [g["name"] for g in institution_groups]
        endemic_channels, canal_mdx = _fetch_endemic_channels(
            client, filters, institution_order=inst_order, format_institutions=True
        )
        endemic_charts = [
            {
                "channel": ch,
                "spec": build_plotly_chart_spec(ch),
            }
            for ch in endemic_channels
        ]
    except (OlapConnectionError, ValueError) as exc:
        error = str(exc)

    logo_path = EdasConfig.resolve_logo_path()
    logo_url = url_for("edas.serve_logo") if logo_path else None

    excel_url = url_for(
        "edas.edas_tula_excel",
        jurisdiccion=filters["jurisdiccion"],
        semana=filters["semana_fin"],
        anio_base=filters["anio_base"],
        anio_comparado=filters["anio_comparado"],
    )
    pdf_url = url_for(
        "edas.edas_tula_pdf",
        jurisdiccion=filters["jurisdiccion"],
        semana=filters["semana_fin"],
        anio_base=filters["anio_base"],
        anio_comparado=filters["anio_comparado"],
    )
    pdf_all_url = url_for(
        "edas.edas_all_jurisdictions_pdf",
        semana=filters["semana_fin"],
        anio_base=filters["anio_base"],
        anio_comparado=filters["anio_comparado"],
    )

    return render_template(
        "edas/report_comparative.html",
        filters=filters,
        jurisdictions=jurisdictions,
        years=sorted(years, reverse=True),
        weeks=list(range(1, 54)),
        institution_groups=institution_groups,
        endemic_charts=endemic_charts,
        summary=summary,
        mdx_query=mdx_query,
        canal_mdx=canal_mdx,
        error=error,
        excel_url=excel_url,
        pdf_url=pdf_url,
        pdf_all_url=pdf_all_url,
        logo_url=logo_url,
        has_logo=logo_path is not None,
    )


@edas_bp.route("/reportes/edas-institucion/excel", methods=["GET"])
@edas_bp.route("/reportes/edas-tula-2025-2026/excel", methods=["GET"])
@login_required
@requiere_permiso("edas.exportar")
def edas_tula_excel():
    """Exporta a Excel (.xlsx) el informe dinámico de EDAS separado por institución."""
    filters, _, _ = _resolve_edas_filters()
    mdx_query = build_comparative_variation_mdx(
        grupo_diagnostico=filters["grupo_diagnostico"],
        entidad=filters["entidad"],
        jurisdiccion=filters["jurisdiccion"],
        semana_inicio=1,
        semana_fin=filters["semana_fin"],
        anio_base=filters["anio_base"],
        anio_comparado=filters["anio_comparado"],
    )

    try:
        client = OlapClient()
        raw_df = client.execute_mdx(mdx_query)
        clean_df, institution_groups, _ = _prepare_comparative_dataframe(
            raw_df,
            anio_base=filters["anio_base"],
            anio_comparado=filters["anio_comparado"],
        )
        inst_order = [g["name"] for g in institution_groups]
        endemic_channels, _ = _fetch_endemic_channels(client, filters, institution_order=inst_order)

        exporter = ExcelReportExporter()
        excel_stream = exporter.build_comparative_variation_report(
            df=clean_df,
            filters=filters,
            anio_base=filters["anio_base"],
            anio_comparado=filters["anio_comparado"],
            sheet_name=f"EDAS {filters['jurisdiccion_display']}",
            logo_path=EdasConfig.resolve_logo_path(),
            endemic_channels=endemic_channels,
        )
        slug_jur = re.sub(r"[^A-Za-z0-9]+", "_", filters["jurisdiccion_display"]).strip("_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = (
            f"EDAS_{slug_jur}_Sem{filters['semana_fin']:02d}_"
            f"{filters['anio_base']}_vs_{filters['anio_comparado']}_{timestamp}.xlsx"
        )
        return send_file(
            excel_stream,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name=filename,
        )
    except (OlapConnectionError, ValueError) as exc:
        flash(str(exc), "danger")
        return redirect(
            url_for(
                "edas.edas_tula_html",
                jurisdiccion=filters["jurisdiccion"],
                semana=filters["semana_fin"],
                anio_base=filters["anio_base"],
                anio_comparado=filters["anio_comparado"],
            )
        )


@edas_bp.route("/reportes/edas-institucion/pdf", methods=["GET"])
@edas_bp.route("/reportes/edas-tula-2025-2026/pdf", methods=["GET"])
@login_required
@requiere_permiso("edas.exportar")
def edas_tula_pdf():
    """Exporta a PDF (.pdf) el informe dinámico de EDAS separado por institución con subtotales por municipio."""
    filters, _, _ = _resolve_edas_filters()
    mdx_query = build_comparative_variation_mdx(
        grupo_diagnostico=filters["grupo_diagnostico"],
        entidad=filters["entidad"],
        jurisdiccion=filters["jurisdiccion"],
        semana_inicio=1,
        semana_fin=filters["semana_fin"],
        anio_base=filters["anio_base"],
        anio_comparado=filters["anio_comparado"],
    )

    try:
        client = OlapClient()
        raw_df = client.execute_mdx(mdx_query)
        _, institution_groups, summary = _prepare_comparative_dataframe(
            raw_df,
            anio_base=filters["anio_base"],
            anio_comparado=filters["anio_comparado"],
        )
        inst_order = [g["name"] for g in institution_groups]
        endemic_channels, _ = _fetch_endemic_channels(
            client, filters, institution_order=inst_order, format_institutions=True
        )

        exporter = PdfReportExporter()
        pdf_stream = exporter.build_comparative_variation_pdf(
            institution_groups=institution_groups,
            summary=summary,
            filters=filters,
            logo_path=EdasConfig.resolve_logo_path(),
            endemic_channels=endemic_channels,
        )
        slug_jur = re.sub(r"[^A-Za-z0-9]+", "_", filters["jurisdiccion_display"]).strip("_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = (
            f"EDAS_{slug_jur}_Sem{filters['semana_fin']:02d}_"
            f"{filters['anio_base']}_vs_{filters['anio_comparado']}_{timestamp}.pdf"
        )
        return send_file(
            pdf_stream,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename,
        )
    except (OlapConnectionError, ValueError) as exc:
        flash(str(exc), "danger")
        return redirect(
            url_for(
                "edas.edas_tula_html",
                jurisdiccion=filters["jurisdiccion"],
                semana=filters["semana_fin"],
                anio_base=filters["anio_base"],
                anio_comparado=filters["anio_comparado"],
            )
        )


@edas_bp.route("/reportes/edas-institucion/pdf-todas", methods=["GET"])
@edas_bp.route("/reportes/edas-tula-2025-2026/pdf-todas", methods=["GET"])
@login_required
@requiere_permiso("edas.exportar")
def edas_all_jurisdictions_pdf():
    """Genera un archivo ZIP con todos los informes individuales en PDF (uno por cada jurisdicción)."""
    filters, jurisdictions, _ = _resolve_edas_filters()
    comp_mdx = build_comparative_variation_all_jurisdictions_mdx(
        grupo_diagnostico=filters["grupo_diagnostico"],
        entidad=filters["entidad"],
        semana_inicio=1,
        semana_fin=filters["semana_fin"],
        anio_base=filters["anio_base"],
        anio_comparado=filters["anio_comparado"],
    )
    canal_mdx = build_endemic_channel_all_jurisdictions_mdx(
        grupo_diagnostico=filters["grupo_diagnostico"],
        entidad=filters["entidad"],
        anio_objetivo=filters["anio_comparado"],
    )

    try:
        client = OlapClient()
        all_comp_df = client.execute_mdx(comp_mdx)
        all_canal_df = client.execute_mdx(canal_mdx)

        zip_stream = build_all_jurisdictions_pdfs_zip(
            all_comp_df=all_comp_df,
            all_canal_df=all_canal_df,
            jurisdictions=jurisdictions,
            base_filters=filters,
            logo_path=EdasConfig.resolve_logo_path(),
        )
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        zip_name = (
            f"EDAS_Todas_Jurisdicciones_Sem{filters['semana_fin']:02d}_"
            f"{filters['anio_base']}_vs_{filters['anio_comparado']}_{timestamp}.zip"
        )
        return send_file(
            zip_stream,
            mimetype="application/zip",
            as_attachment=True,
            download_name=zip_name,
        )
    except (OlapConnectionError, ValueError) as exc:
        flash(str(exc), "danger")
        return redirect(
            url_for(
                "edas.edas_tula_html",
                jurisdiccion=filters["jurisdiccion"],
                semana=filters["semana_fin"],
                anio_base=filters["anio_base"],
                anio_comparado=filters["anio_comparado"],
            )
        )


@edas_bp.route("/reportes/exportar-mdx", methods=["POST"])
@login_required
@requiere_permiso("edas.exportar")
def export_mdx_to_excel():
    """Exporta a Excel (.xlsx) el resultado de una consulta MDX arbitraria."""
    mdx_query = (request.form.get("mdx_query") or "").strip()
    report_title = (request.form.get("title") or "Consulta de Nuevas Enfermedades").strip()

    if not mdx_query:
        flash("Escribe una consulta MDX antes de exportar a Excel.", "warning")
        return redirect(url_for("edas.query_explorer"))

    try:
        client = OlapClient()
        df = client.execute_mdx(mdx_query)
        exporter = ExcelReportExporter()
        excel_stream = exporter.build_formatted_report(
            df=df,
            title=report_title,
            sheet_name="Consulta MDX",
            metadata={"Fuente": "OLAP / MDX"},
            logo_path=EdasConfig.resolve_logo_path(),
        )
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return send_file(
            excel_stream,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name=f"consulta_enfermedades_{timestamp}.xlsx",
        )
    except (OlapConnectionError, ValueError) as exc:
        flash(str(exc), "danger")
        return redirect(url_for("edas.query_explorer"))


@edas_bp.route("/reportes/<report_key>/excel", methods=["GET"])
@login_required
@requiere_permiso("edas.exportar")
def download_predefined_report(report_key: str):
    """Ejecuta un reporte predefinido contra OLAP y lo descarga con formato Excel."""
    report = get_query_definition(report_key)
    if report is None:
        flash("El reporte solicitado no existe.", "danger")
        return redirect(url_for("edas.reports_catalog"))

    if report.custom_excel_endpoint:
        return redirect(url_for(report.custom_excel_endpoint))

    try:
        client = OlapClient()
        df = client.execute_mdx(report.default_mdx)
        exporter = ExcelReportExporter()
        excel_stream = exporter.build_formatted_report(
            df=df,
            title=report.title,
            subtitle=report.description,
            sheet_name=report.excel_sheet_name,
            metadata={"Reporte": report.key},
            logo_path=EdasConfig.resolve_logo_path(),
        )
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return send_file(
            excel_stream,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name=f"{report.key}_{timestamp}.xlsx",
        )
    except (OlapConnectionError, ValueError) as exc:
        flash(str(exc), "danger")
        return redirect(url_for("edas.reports_catalog"))

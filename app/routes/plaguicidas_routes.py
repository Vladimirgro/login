from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request,
    send_file,
)
from flask_login import login_required, current_user
from app.decorators.rbac_decorators import requiere_permiso
from app.services.plaguicidas_service import PlaguicidasService
from app.forms.plaguicidas_forms import PlaguicidaNotificacionForm

plaguicidas_bp = Blueprint("plaguicidas", __name__, url_prefix="/plaguicidas")


@plaguicidas_bp.route("/")
@login_required
@requiere_permiso("plaguicidas.ver")
def index():
    """Listado paginado de notificaciones de plaguicidas con filtros."""
    page = request.args.get("page", 1, type=int)
    q = request.args.get("q", "").strip()
    jurisdiccion_id = request.args.get("jurisdiccion_id", "")
    institucion_id = request.args.get("institucion_id", "")
    municipio_id = request.args.get("municipio_id", "")
    fecha_inicio = request.args.get("fecha_inicio", "")
    fecha_fin = request.args.get("fecha_fin", "")

    filters = {
        "q": q,
        "jurisdiccion_id": jurisdiccion_id,
        "institucion_id": institucion_id,
        "municipio_id": municipio_id,
        "fecha_inicio": fecha_inicio,
        "fecha_fin": fecha_fin,
    }

    pagination = PlaguicidasService.get_all_paginated(
        page=page, per_page=10, filters=filters
    )
    catalogs = PlaguicidasService.get_filter_catalogs()

    return render_template(
        "plaguicidas/index.html",
        pagination=pagination,
        notificaciones=pagination.items,
        jurisdicciones=catalogs["jurisdicciones"],
        instituciones=catalogs["instituciones"],
        municipios=catalogs["municipios"],
        filters=filters,
    )


@plaguicidas_bp.route("/create", methods=["GET", "POST"])
@login_required
@requiere_permiso("plaguicidas.crear")
def create():
    """Registrar nueva notificación de intoxicación por plaguicidas."""
    form = PlaguicidaNotificacionForm()
    catalogs = PlaguicidasService.get_form_catalogs()
    form.load_catalog_choices(catalogs)

    if form.validate_on_submit():
        try:
            notif = PlaguicidasService.create_notificacion(form.data)
            flash(f"Notificación {notif.folio} registrada exitosamente.", "success")
            return redirect(url_for("plaguicidas.index"))
        except Exception as e:
            flash(f"Ocurrió un error al registrar la notificación: {str(e)}", "danger")

    return render_template("plaguicidas/create.html", form=form)


@plaguicidas_bp.route("/detail/<int:id>")
@login_required
@requiere_permiso("plaguicidas.ver")
def detail(id):
    """Ver detalle completo de una notificación."""
    notif = PlaguicidasService.get_by_id(id)
    if not notif:
        flash("Notificación no encontrada o inactiva.", "warning")
        return redirect(url_for("plaguicidas.index"))

    return render_template("plaguicidas/detail.html", notificacion=notif)


@plaguicidas_bp.route("/edit/<int:id>", methods=["GET", "POST"])
@login_required
@requiere_permiso("plaguicidas.editar")
def edit(id):
    """Modificar notificación existente."""
    notif = PlaguicidasService.get_by_id(id)
    if not notif:
        flash("Notificación no encontrada o inactiva.", "warning")
        return redirect(url_for("plaguicidas.index"))

    form = PlaguicidaNotificacionForm(obj=notif)
    catalogs = PlaguicidasService.get_form_catalogs()
    form.load_catalog_choices(catalogs)

    if request.method == "GET":
        initial_data = PlaguicidasService.get_notification_form_initial_data(notif)
        form.manifestaciones.data = initial_data["manifestaciones"]
        form.tratamientos.data = initial_data["tratamientos"]

    if form.validate_on_submit():
        try:
            PlaguicidasService.update_notificacion(notif, form.data)
            flash(f"Notificación {notif.folio} actualizada con éxito.", "success")
            return redirect(url_for("plaguicidas.detail", id=notif.id))
        except Exception as e:
            flash(f"Ocurrió un error al actualizar la notificación: {str(e)}", "danger")

    return render_template("plaguicidas/edit.html", form=form, notificacion=notif)


@plaguicidas_bp.route("/delete/<int:id>", methods=["POST"])
@login_required
@requiere_permiso("plaguicidas.eliminar")
def delete(id):
    """Soft Delete de una notificación."""
    success = PlaguicidasService.soft_delete_notificacion(id)
    if success:
        flash("Notificación eliminada exitosamente.", "success")
    else:
        flash("No se pudo eliminar la notificación indicada.", "danger")

    return redirect(url_for("plaguicidas.index"))


@plaguicidas_bp.route("/export/excel")
@login_required
@requiere_permiso("plaguicidas.exportar")
def export_excel():
    """Descarga de reporte Excel de notificaciones de plaguicidas."""
    filters = {
        "jurisdiccion_id": request.args.get("jurisdiccion_id"),
        "institucion_id": request.args.get("institucion_id"),
        "fecha_inicio": request.args.get("fecha_inicio"),
        "fecha_fin": request.args.get("fecha_fin"),
    }

    excel_stream = PlaguicidasService.export_excel(filters)
    return send_file(
        excel_stream,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"Reporte_Plaguicidas_{current_user.username}.xlsx",
    )

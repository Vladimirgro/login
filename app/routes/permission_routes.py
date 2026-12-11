from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required
from app.forms.permission_forms import PermissionForm
from app.services.permission_service import PermissionService
from app.decorators.rbac_decorators import requiere_permiso

permissions_bp = Blueprint(
    "permissions", __name__, template_folder="../templates/permissions"
)


@permissions_bp.route("/", methods=["GET"])
@login_required
@requiere_permiso("permisos.ver")
def index():
    permissions_grouped = PermissionService.get_permissions_grouped_by_category()
    total_permissions = sum(len(perms) for perms in permissions_grouped.values())
    return render_template(
        "permissions/index.html",
        permissions_grouped=permissions_grouped,
        total_permissions=total_permissions,
    )


@permissions_bp.route("/create", methods=["GET", "POST"])
@login_required
@requiere_permiso("permisos.gestionar")
def create():
    form = PermissionForm()
    if form.validate_on_submit():
        permiso = PermissionService.create_permission(
            nombre=form.nombre.data,
            descripcion=form.descripcion.data,
            categoria=form.categoria.data,
        )
        flash(
            f'Permiso "{permiso.nombre}" registrado correctamente en el catálogo.',
            "success",
        )
        return redirect(url_for("permissions.index"))

    return render_template(
        "permissions/form.html", form=form, title="Registrar Permiso"
    )

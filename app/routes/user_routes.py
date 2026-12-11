from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.forms.user_forms import UserCreateForm, UserEditForm
from app.services.user_service import UserService
from app.services.role_service import RoleService
from app.decorators.rbac_decorators import requiere_permiso, requiere_rol

from app.services.permission_service import PermissionService

users_bp = Blueprint("users", __name__, template_folder="../templates/users")


@users_bp.route("/", methods=["GET"])
@login_required
@requiere_permiso("usuarios.ver")
def index():
    users = UserService.get_all_users()
    return render_template("users/index.html", users=users)


@users_bp.route("/<int:user_id>", methods=["GET"])
@login_required
@requiere_permiso("usuarios.ver")
def detail(user_id):
    user = UserService.get_user_by_id(user_id)
    if not user:
        flash("El usuario solicitado no existe.", "danger")
        return redirect(url_for("users.index"))
    return render_template("users/detail.html", user=user)


@users_bp.route("/create", methods=["GET", "POST"])
@login_required
@requiere_permiso("usuarios.crear")
def create():
    form = UserCreateForm()
    roles = RoleService.get_all_roles()
    form.roles.choices = [
        (r.id, f"{r.nombre.capitalize()} - {r.descripcion or 'Sin descripción'}")
        for r in roles
    ]

    permissions_grouped = PermissionService.get_permissions_grouped_by_category()
    selected_perm_ids = (
        request.form.getlist("permisos_ids", type=int)
        if request.method == "POST"
        else []
    )

    if form.validate_on_submit():
        user = UserService.create_user(
            username=form.username.data,
            nombre=form.nombre.data,
            apellidos=form.apellidos.data,
            email=form.email.data,
            password=form.password.data,
            activo=form.activo.data,
            role_ids=form.roles.data,
            permission_ids=selected_perm_ids,
        )
        flash(f'Usuario "{user.username}" creado exitosamente.', "success")
        return redirect(url_for("users.index"))

    return render_template(
        "users/form.html",
        form=form,
        permissions_grouped=permissions_grouped,
        assigned_perm_ids=selected_perm_ids,
        title="Crear Usuario",
        is_edit=False,
    )


@users_bp.route("/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
@requiere_permiso("usuarios.editar")
def edit(user_id):
    user = UserService.get_user_by_id(user_id)
    if not user:
        flash("El usuario solicitado no existe.", "danger")
        return redirect(url_for("users.index"))

    form = UserEditForm(original_email=user.email, obj=user)
    roles = RoleService.get_all_roles()
    form.roles.choices = [
        (r.id, f"{r.nombre.capitalize()} - {r.descripcion or 'Sin descripción'}")
        for r in roles
    ]

    permissions_grouped = PermissionService.get_permissions_grouped_by_category()

    if request.method == "GET":
        form.roles.data = [r.id for r in user.roles]
        assigned_perm_ids = [p.id for p in user.permisos]
    else:
        assigned_perm_ids = request.form.getlist("permisos_ids", type=int)

    if form.validate_on_submit():
        UserService.update_user(
            user=user,
            nombre=form.nombre.data,
            apellidos=form.apellidos.data,
            email=form.email.data,
            activo=form.activo.data,
            role_ids=form.roles.data,
            permission_ids=assigned_perm_ids,
            new_password=form.new_password.data if form.new_password.data else None,
        )
        flash(f'Usuario "{user.username}" actualizado correctamente.', "success")
        return redirect(url_for("users.index"))

    return render_template(
        "users/form.html",
        form=form,
        permissions_grouped=permissions_grouped,
        assigned_perm_ids=assigned_perm_ids,
        title=f"Editar Usuario: {user.username}",
        is_edit=True,
        user=user,
    )


@users_bp.route("/<int:user_id>/toggle-status", methods=["POST"])
@login_required
@requiere_permiso("usuarios.editar")
def toggle_status(user_id):
    user = UserService.get_user_by_id(user_id)
    if not user:
        flash("Usuario no encontrado.", "danger")
        return redirect(url_for("users.index"))

    if user.id == current_user.id:
        flash("No puedes desactivar tu propia cuenta activa.", "warning")
        return redirect(url_for("users.index"))

    nuevo_estado = UserService.toggle_user_status(user)
    estado_str = "activado" if nuevo_estado else "desactivado"
    flash(f'El usuario "{user.username}" ha sido {estado_str}.', "info")
    return redirect(url_for("users.index"))


@users_bp.route("/<int:user_id>/delete", methods=["POST"])
@login_required
@requiere_permiso("usuarios.eliminar")
def delete(user_id):
    user = UserService.get_user_by_id(user_id)
    if not user:
        flash("El usuario solicitado no existe.", "danger")
        return redirect(url_for("users.index"))

    if user.id == current_user.id:
        flash(
            "No puedes eliminar tu propia cuenta mientras estés en sesión.", "warning"
        )
        return redirect(url_for("users.index"))

    username = user.username
    UserService.delete_user(user)
    flash(f'El usuario "{username}" ha sido eliminado.', "success")
    return redirect(url_for("users.index"))

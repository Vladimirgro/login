from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from app.forms.role_forms import RoleForm
from app.services.role_service import RoleService
from app.services.permission_service import PermissionService
from app.decorators.rbac_decorators import requiere_permiso

from app.services.user_service import UserService

roles_bp = Blueprint("roles", __name__, template_folder="../templates/roles")


@roles_bp.route("/", methods=["GET"])
@login_required
@requiere_permiso("roles.ver")
def index():
    roles = RoleService.get_all_roles()
    return render_template("roles/index.html", roles=roles)


@roles_bp.route("/asignar-usuario-permisos", methods=["GET", "POST"])
@login_required
@requiere_permiso("roles.editar")
def asignar_usuario_permisos():
    users = UserService.get_all_users()
    roles = RoleService.get_all_roles()
    permissions_grouped = PermissionService.get_permissions_grouped_by_category()

    selected_user_id = request.args.get("user_id", type=int)
    if not selected_user_id and users:
        selected_user_id = users[0].id

    selected_user = (
        UserService.get_user_by_id(selected_user_id) if selected_user_id else None
    )

    if request.method == "POST":
        user_id_post = request.form.get("user_id", type=int)
        user_to_update = UserService.get_user_by_id(user_id_post)
        if user_to_update:
            role_ids = request.form.getlist("role_ids", type=int)
            permission_ids = request.form.getlist("permisos_ids", type=int)

            UserService.update_user(
                user=user_to_update,
                nombre=user_to_update.nombre,
                apellidos=user_to_update.apellidos,
                email=user_to_update.email,
                activo=user_to_update.activo,
                role_ids=role_ids,
                permission_ids=permission_ids,
            )
            flash(
                f'¡Permisos por módulo actualizados exitosamente para el usuario "{user_to_update.username}"!',
                "success",
            )
            return redirect(
                url_for("roles.asignar_usuario_permisos", user_id=user_to_update.id)
            )

    assigned_role_ids = [r.id for r in selected_user.roles] if selected_user else []
    assigned_perm_ids = [p.id for p in selected_user.permisos] if selected_user else []

    return render_template(
        "roles/user_permissions.html",
        users=users,
        roles=roles,
        selected_user=selected_user,
        permissions_grouped=permissions_grouped,
        assigned_role_ids=assigned_role_ids,
        assigned_perm_ids=assigned_perm_ids,
    )


@roles_bp.route("/create", methods=["GET", "POST"])
@login_required
@requiere_permiso("roles.crear")
def create():
    form = RoleForm()
    permissions_grouped = PermissionService.get_permissions_grouped_by_category()

    all_perms = PermissionService.get_all_permissions()
    form.permisos.choices = [(p.id, f"{p.nombre} - ({p.categoria})") for p in all_perms]

    if request.method == "POST":
        selected_perm_ids = request.form.getlist("permisos_ids", type=int)
        if not selected_perm_ids:
            selected_perm_ids = form.permisos.data

        if form.validate():
            rol = RoleService.create_role(
                nombre=form.nombre.data,
                descripcion=form.descripcion.data,
                permission_ids=selected_perm_ids,
            )
            flash(f'Rol "{rol.nombre}" creado exitosamente.', "success")
            return redirect(url_for("roles.index"))

    return render_template(
        "roles/form.html",
        form=form,
        permissions_grouped=permissions_grouped,
        title="Crear Rol",
        is_edit=False,
    )


@roles_bp.route("/<int:role_id>/edit", methods=["GET", "POST"])
@login_required
@requiere_permiso("roles.editar")
def edit(role_id):
    rol = RoleService.get_role_by_id(role_id)
    if not rol:
        flash("El rol solicitado no existe.", "danger")
        return redirect(url_for("roles.index"))

    form = RoleForm(original_nombre=rol.nombre, obj=rol)
    permissions_grouped = PermissionService.get_permissions_grouped_by_category()

    all_perms = PermissionService.get_all_permissions()
    form.permisos.choices = [(p.id, f"{p.nombre} - ({p.categoria})") for p in all_perms]

    assigned_perm_ids = [p.id for p in rol.permisos]

    if request.method == "POST":
        selected_perm_ids = request.form.getlist("permisos_ids", type=int)

        if form.validate():
            RoleService.update_role(
                rol=rol,
                nombre=form.nombre.data,
                descripcion=form.descripcion.data,
                permission_ids=selected_perm_ids,
            )
            flash(f'Rol "{rol.nombre}" actualizado correctamente.', "success")
            return redirect(url_for("roles.index"))

    return render_template(
        "roles/form.html",
        form=form,
        permissions_grouped=permissions_grouped,
        assigned_perm_ids=assigned_perm_ids,
        title=f"Editar Rol: {rol.nombre}",
        is_edit=True,
        rol=rol,
    )


@roles_bp.route("/<int:role_id>/delete", methods=["POST"])
@login_required
@requiere_permiso("roles.eliminar")
def delete(role_id):
    rol = RoleService.get_role_by_id(role_id)
    if not rol:
        flash("El rol solicitado no existe.", "danger")
        return redirect(url_for("roles.index"))

    try:
        nombre = rol.nombre
        RoleService.delete_role(rol)
        flash(f'El rol "{nombre}" ha sido eliminado.', "success")
    except ValueError as e:
        flash(str(e), "danger")

    return redirect(url_for("roles.index"))

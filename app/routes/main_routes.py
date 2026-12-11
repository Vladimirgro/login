from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from app.services.user_service import UserService
from app.services.role_service import RoleService
from app.services.permission_service import PermissionService

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    total_users = UserService.count_users()
    active_users = UserService.count_active_users()
    total_roles = RoleService.count_roles()
    total_permissions = PermissionService.count_permissions()
    recent_users = UserService.get_recent_users(limit=5)

    stats = {
        "total_users": total_users,
        "active_users": active_users,
        "total_roles": total_roles,
        "total_permissions": total_permissions,
    }

    return render_template(
        "dashboard/index.html",
        user=current_user,
        stats=stats,
        recent_users=recent_users,
    )

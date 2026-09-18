from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.permiso import Permiso

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    total_users = Usuario.query.count()
    active_users = Usuario.query.filter_by(activo=True).count()
    total_roles = Rol.query.count()
    total_permissions = Permiso.query.count()
    recent_users = Usuario.query.order_by(Usuario.fecha_creacion.desc()).limit(5).all()

    stats = {
        'total_users': total_users,
        'active_users': active_users,
        'total_roles': total_roles,
        'total_permissions': total_permissions
    }

    return render_template(
        'dashboard/index.html', 
        user=current_user, 
        stats=stats, 
        recent_users=recent_users
    )

from functools import wraps
from flask import abort, redirect, url_for, flash
from flask_login import current_user


def requiere_permiso(permiso_nombre):
    """
    Decorador para proteger rutas del backend requiriendo un permiso específico.
    Si el usuario no ha iniciado sesión, redirige a la pantalla de login.
    Si no posee el permiso concedido, aborta la petición con HTTP 403 Forbidden.
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash("Por favor inicie sesión para acceder a este recurso.", "warning")
                return redirect(url_for("auth.login"))
            if not current_user.has_permission(permiso_nombre):
                abort(403)
            return f(*args, **kwargs)

        return decorated_function

    return decorator


def requiere_rol(rol_nombre):
    """
    Decorador para proteger rutas requiriendo un rol específico.
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash("Por favor inicie sesión para acceder a este recurso.", "warning")
                return redirect(url_for("auth.login"))
            if not current_user.has_role(rol_nombre):
                abort(403)
            return f(*args, **kwargs)

        return decorated_function

    return decorator

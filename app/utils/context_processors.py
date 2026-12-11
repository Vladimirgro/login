from flask_login import current_user


def register_context_processors(app):
    """Registra funciones helper de permisos y roles globales para Jinja2."""

    @app.context_processor
    def utility_processor():
        def puedes(permiso_nombre):
            """Verifica si el usuario autenticado tiene el permiso especificado."""
            if not current_user or not current_user.is_authenticated:
                return False
            return current_user.has_permission(permiso_nombre)

        def tiene_rol(rol_nombre):
            """Verifica si el usuario autenticado posee el rol especificado."""
            if not current_user or not current_user.is_authenticated:
                return False
            return current_user.has_role(rol_nombre)

        return dict(puedes=puedes, tiene_rol=tiene_rol)

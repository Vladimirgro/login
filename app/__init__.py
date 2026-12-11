import os
import sys
import logging
import traceback
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import current_user
from flask_wtf.csrf import CSRFError
from app.config import config_by_name
from app.extensions import db, migrate, login_manager, csrf
from app.utils.context_processors import register_context_processors


def create_app(config_name=None):
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name["default"]))

    # Configuración de logging en consola para diagnóstico empírico de peticiones y errores
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
    )
    handler.setFormatter(formatter)
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)

    # Asegurar la existencia del directorio instance/
    instance_path = os.path.join(app.root_path, "..", "instance")
    os.makedirs(instance_path, exist_ok=True)

    # Inicializar extensiones
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Registrar context processors de RBAC para plantillas Jinja2 (puedes, tiene_rol)
    register_context_processors(app)

    # Logging Middleware para cada petición entrante y saliente
    @app.before_request
    def log_request_info():
        user_str = (
            current_user.username
            if (current_user and current_user.is_authenticated)
            else "Anónimo"
        )
        app.logger.info(
            f"--> HTTP {request.method} {request.path} | User: {user_str} | Query: {dict(request.args)}"
        )

    @app.after_request
    def log_response_info(response):
        app.logger.info(
            f"<-- HTTP {request.method} {request.path} | Status: {response.status_code}"
        )
        return response

    # Importar modelos SQLAlchemy
    from app import models

    # Registrar Blueprints
    from app.routes import (
        auth_bp,
        main_bp,
        users_bp,
        roles_bp,
        permissions_bp,
        iaas_bp,
        mmeg_bp,
        plaguicidas_bp,
        edas_bp,
    )

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(main_bp)
    app.register_blueprint(users_bp, url_prefix="/users")
    app.register_blueprint(roles_bp, url_prefix="/roles")
    app.register_blueprint(permissions_bp, url_prefix="/permissions")
    app.register_blueprint(iaas_bp, url_prefix="/iaas")
    app.register_blueprint(mmeg_bp, url_prefix="/mmeg")
    app.register_blueprint(plaguicidas_bp, url_prefix="/plaguicidas")
    app.register_blueprint(edas_bp, url_prefix="/edas")

    # Manejadores de errores personalizados (403, 404, CSRF y Excepciones Globales)
    @app.errorhandler(403)
    def forbidden_error(error):
        app.logger.warning(
            f"403 Forbidden en {request.path} por usuario {current_user}"
        )
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found_error(error):
        app.logger.warning(f"404 Not Found en {request.path}")
        return render_template("errors/404.html"), 404

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        app.logger.warning(f"CSRF Error en {request.path}: {str(error)}")
        flash(
            "La sesión del formulario expiró o el token es inválido. Por favor intente nuevamente.",
            "warning",
        )
        return redirect(request.referrer or url_for("auth.login"))

    @app.errorhandler(500)
    def internal_server_error(error):
        app.logger.error(f"❌ HTTP 500 en {request.path}: {str(error)}")
        traceback.print_exc()
        return render_template("errors/500.html"), 500

    @app.errorhandler(Exception)
    def handle_unhandled_exception(e):
        app.logger.error(
            f"❌ EXCEPCIÓN NO CAPTURADA en {request.method} {request.path}: {str(e)}",
            exc_info=True,
        )
        traceback.print_exc()
        if isinstance(e, CSRFError):
            flash(
                "La sesión del formulario expiró o el token es inválido. Por favor intente nuevamente.",
                "warning",
            )
            return redirect(request.referrer or url_for("auth.login"))
        return render_template("errors/500.html"), 500

    @app.route("/health")
    def health_check():
        return {
            "status": "ok",
            "message": "Sistema Flask RBAC en funcionamiento",
            "environment": config_name,
        }, 200

    return app

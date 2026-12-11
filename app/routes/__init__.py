from app.routes.auth_routes import auth_bp
from app.routes.main_routes import main_bp
from app.routes.user_routes import users_bp
from app.routes.role_routes import roles_bp
from app.routes.permission_routes import permissions_bp
from app.routes.iaas_routes import iaas_bp
from app.routes.mmeg_routes import mmeg_bp
from app.routes.plaguicidas_routes import plaguicidas_bp
from app.routes.edas_routes import edas_bp

__all__ = [
    "auth_bp",
    "main_bp",
    "users_bp",
    "roles_bp",
    "permissions_bp",
    "iaas_bp",
    "mmeg_bp",
    "plaguicidas_bp",
    "edas_bp",
]

from app.extensions import db
from app.models.usuario import Usuario
from app.models.rol import Rol


class UserService:
    @staticmethod
    def get_all_users():
        return Usuario.query.order_by(Usuario.fecha_creacion.desc()).all()

    @staticmethod
    def get_user_by_id(user_id):
        return db.session.get(Usuario, user_id)

    @staticmethod
    def create_user(
        username,
        nombre,
        apellidos,
        email,
        password,
        activo=True,
        role_ids=None,
        permission_ids=None,
    ):
        user = Usuario(
            username=username.strip(),
            nombre=nombre.strip(),
            apellidos=apellidos.strip(),
            email=email.strip().lower(),
            activo=activo,
        )
        user.set_password(password)
        db.session.add(user)

        if role_ids:
            roles = Rol.query.filter(Rol.id.in_(role_ids)).all()
            user.roles = roles

        if permission_ids:
            from app.models.permiso import Permiso

            permisos = Permiso.query.filter(Permiso.id.in_(permission_ids)).all()
            user.permisos = permisos

        db.session.commit()
        return user

    @staticmethod
    def update_user(
        user,
        nombre,
        apellidos,
        email,
        activo,
        role_ids=None,
        permission_ids=None,
        new_password=None,
    ):
        db.session.add(user)
        user.nombre = nombre.strip()
        user.apellidos = apellidos.strip()
        user.email = email.strip().lower()
        user.activo = activo

        if new_password:
            user.set_password(new_password)

        if role_ids is not None:
            roles = Rol.query.filter(Rol.id.in_(role_ids)).all()
            user.roles = roles
        else:
            user.roles = []

        if permission_ids is not None:
            from app.models.permiso import Permiso

            permisos = Permiso.query.filter(Permiso.id.in_(permission_ids)).all()
            user.permisos = permisos
        else:
            user.permisos = []

        db.session.commit()
        return user

    @staticmethod
    def toggle_user_status(user):
        user.activo = not user.activo
        db.session.commit()
        return user.activo

    @staticmethod
    def delete_user(user):
        db.session.delete(user)
        db.session.commit()
        return True

    @staticmethod
    def count_users():
        return Usuario.query.count()

    @staticmethod
    def count_active_users():
        return Usuario.query.filter_by(activo=True).count()

    @staticmethod
    def get_recent_users(limit=5):
        return Usuario.query.order_by(Usuario.fecha_creacion.desc()).limit(limit).all()

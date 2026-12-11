from app.extensions import db
from app.models.rol import Rol
from app.models.permiso import Permiso


class RoleService:
    @staticmethod
    def get_all_roles():
        return Rol.query.order_by(Rol.id.asc()).all()

    @staticmethod
    def get_role_by_id(role_id):
        return db.session.get(Rol, role_id)

    @staticmethod
    def create_role(nombre, descripcion, permission_ids=None):
        rol = Rol(
            nombre=nombre.strip().lower(),
            descripcion=descripcion.strip() if descripcion else None,
        )
        if permission_ids:
            permisos = Permiso.query.filter(Permiso.id.in_(permission_ids)).all()
            rol.permisos = permisos

        db.session.add(rol)
        db.session.commit()
        return rol

    @staticmethod
    def update_role(rol, nombre, descripcion, permission_ids=None):
        rol.nombre = nombre.strip().lower()
        rol.descripcion = descripcion.strip() if descripcion else None

        if permission_ids is not None:
            permisos = Permiso.query.filter(Permiso.id.in_(permission_ids)).all()
            rol.permisos = permisos

        db.session.commit()
        return rol

    @staticmethod
    def delete_role(rol):
        if rol.nombre in ["superadministrador", "administrador", "usuario"]:
            raise ValueError(
                f"El rol del sistema '{rol.nombre}' es protegido y no puede eliminarse."
            )

        db.session.delete(rol)
        db.session.commit()
        return True

    @staticmethod
    def count_roles():
        return Rol.query.count()

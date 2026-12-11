from collections import defaultdict
from app.extensions import db
from app.models.permiso import Permiso


class PermissionService:
    @staticmethod
    def get_all_permissions():
        return Permiso.query.order_by(
            Permiso.categoria.asc(), Permiso.nombre.asc()
        ).all()

    @staticmethod
    def get_permissions_grouped_by_category():
        all_permissions = PermissionService.get_all_permissions()
        grouped = defaultdict(list)
        for p in all_permissions:
            grouped[p.categoria].append(p)
        return grouped

    @staticmethod
    def get_permission_by_id(permiso_id):
        return db.session.get(Permiso, permiso_id)

    @staticmethod
    def create_permission(nombre, descripcion, categoria):
        cat_clean = categoria.strip()
        if cat_clean.upper() in ["IAAS", "MMEG", "EDAS"]:
            cat_final = cat_clean.upper()
        else:
            cat_final = cat_clean.capitalize()

        permiso = Permiso(
            nombre=nombre.strip().lower(),
            descripcion=descripcion.strip() if descripcion else None,
            categoria=cat_final,
        )
        db.session.add(permiso)
        db.session.commit()
        return permiso

    @staticmethod
    def count_permissions():
        return Permiso.query.count()

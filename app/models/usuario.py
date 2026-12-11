from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db, login_manager

# Tabla asociativa M:N entre Usuario y Rol
usuario_roles = db.Table(
    "usuario_roles",
    db.Column(
        "usuario_id",
        db.Integer,
        db.ForeignKey("usuarios.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "rol_id",
        db.Integer,
        db.ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

# Tabla asociativa M:N para Permisos Directos por Usuario/Módulo
usuario_permisos = db.Table(
    "usuario_permisos",
    db.Column(
        "usuario_id",
        db.Integer,
        db.ForeignKey("usuarios.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "permiso_id",
        db.Integer,
        db.ForeignKey("permisos.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    nombre = db.Column(db.String(100), nullable=False)
    apellidos = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)
    fecha_creacion = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fecha_actualizacion = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    ultimo_acceso = db.Column(db.DateTime, nullable=True)

    # Relación M:N con Roles
    roles = db.relationship(
        "Rol",
        secondary=usuario_roles,
        backref=db.backref("usuarios", lazy="dynamic"),
        lazy="joined",
    )

    # Relación M:N con Permisos Directos por Módulo
    permisos = db.relationship(
        "Permiso",
        secondary=usuario_permisos,
        backref=db.backref("usuarios_directos", lazy="dynamic"),
        lazy="joined",
    )

    def __repr__(self):
        return f"<Usuario {self.username}>"

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_active(self):
        return self.activo

    def has_role(self, rol_nombre):
        return any(r.nombre == rol_nombre for r in self.roles)

    def has_permission(self, permiso_nombre):
        # Superadministrador tiene acceso total a todos los módulos y permisos
        if self.has_role("superadministrador"):
            return True
        # Verificar permisos del módulo asignados directamente al usuario
        if any(p.nombre == permiso_nombre for p in self.permisos):
            return True
        # Verificar permisos del módulo heredados vía roles
        for rol in self.roles:
            if rol.has_permission(permiso_nombre):
                return True
        return False

    def get_all_permissions(self):
        if self.has_role("superadministrador"):
            from app.models.permiso import Permiso

            return [
                p.nombre for p in Permiso.query.order_by(Permiso.nombre.asc()).all()
            ]
        permisos_set = set(p.nombre for p in self.permisos)
        for rol in self.roles:
            for p in rol.permisos:
                permisos_set.add(p.nombre)
        return sorted(list(permisos_set))

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellidos}"

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "nombre": self.nombre,
            "apellidos": self.apellidos,
            "email": self.email,
            "activo": self.activo,
            "fecha_creacion": self.fecha_creacion.isoformat()
            if self.fecha_creacion
            else None,
            "ultimo_acceso": self.ultimo_acceso.isoformat()
            if self.ultimo_acceso
            else None,
            "roles": [r.nombre for r in self.roles],
        }


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Usuario, int(user_id))

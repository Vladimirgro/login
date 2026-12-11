from datetime import datetime, timezone
from app.extensions import db

# Tabla asociativa M:N entre Rol y Permiso
rol_permisos = db.Table(
    "rol_permisos",
    db.Column(
        "rol_id",
        db.Integer,
        db.ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "permiso_id",
        db.Integer,
        db.ForeignKey("permisos.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Rol(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False, index=True)
    descripcion = db.Column(db.String(255), nullable=True)
    fecha_creacion = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # Relación M:N con Permisos
    permisos = db.relationship(
        "Permiso",
        secondary=rol_permisos,
        backref=db.backref("roles", lazy="dynamic"),
        lazy="joined",
    )

    def __repr__(self):
        return f"<Rol {self.nombre}>"

    def has_permission(self, permiso_nombre):
        return any(p.nombre == permiso_nombre for p in self.permisos)

    def add_permission(self, permiso):
        if permiso not in self.permisos:
            self.permisos.append(permiso)

    def remove_permission(self, permiso):
        if permiso in self.permisos:
            self.permisos.remove(permiso)

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "fecha_creacion": self.fecha_creacion.isoformat()
            if self.fecha_creacion
            else None,
            "permisos": [p.nombre for p in self.permisos],
        }

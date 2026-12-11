from app.extensions import db


class Municipio(db.Model):
    __tablename__ = "municipios"

    id = db.Column(db.Integer, primary_key=True)
    clave = db.Column(db.String(10), unique=True, nullable=False, index=True)
    nombre = db.Column(db.String(100), nullable=False)
    jurisdiccion_id = db.Column(
        db.Integer,
        db.ForeignKey("jurisdicciones.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    activo = db.Column(db.Boolean, default=True, nullable=False)

    def __repr__(self):
        return f"<Municipio {self.nombre}>"

    def to_dict(self):
        return {
            "id": self.id,
            "clave": self.clave,
            "nombre": self.nombre,
            "jurisdiccion_id": self.jurisdiccion_id,
            "activo": self.activo,
        }

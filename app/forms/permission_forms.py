from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, Length, ValidationError
from app.models.permiso import Permiso


class PermissionForm(FlaskForm):
    nombre = StringField(
        "Nombre del Permiso (ej. reportes.ver)",
        validators=[
            DataRequired(message="El nombre del permiso es obligatorio."),
            Length(
                min=3, max=100, message="El nombre debe tener entre 3 y 100 caracteres."
            ),
        ],
    )
    descripcion = StringField("Descripción", validators=[Length(max=255)])
    categoria = StringField(
        "Categoría (ej. Reportes, Usuarios)",
        validators=[
            DataRequired(message="La categoría es obligatoria."),
            Length(max=50),
        ],
    )
    submit = SubmitField("Guardar Permiso")

    def validate_nombre(self, nombre):
        val = nombre.data.strip().lower()
        existing = Permiso.query.filter_by(nombre=val).first()
        if existing:
            raise ValidationError(
                "Ya existe un permiso con este nombre en el catálogo."
            )

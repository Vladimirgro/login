from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectMultipleField, SubmitField
from wtforms.validators import DataRequired, Length, ValidationError
from app.models.rol import Rol


class RoleForm(FlaskForm):
    nombre = StringField(
        "Nombre del Rol",
        validators=[
            DataRequired(message="El nombre del rol es obligatorio."),
            Length(
                min=3, max=50, message="El nombre debe tener entre 3 y 50 caracteres."
            ),
        ],
    )
    descripcion = StringField(
        "Descripción", validators=[Length(max=255, message="Máximo 255 caracteres.")]
    )
    permisos = SelectMultipleField("Permisos Concedidos", coerce=int)
    submit = SubmitField("Guardar Rol")

    def __init__(self, original_nombre=None, *args, **kwargs):
        super(RoleForm, self).__init__(*args, **kwargs)
        self.original_nombre = original_nombre

    def validate_nombre(self, nombre):
        val = nombre.data.strip().lower()
        if self.original_nombre and val == self.original_nombre.lower():
            return
        existing = Rol.query.filter_by(nombre=val).first()
        if existing:
            raise ValidationError("Ya existe un rol registrado con este nombre.")

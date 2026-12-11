from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    BooleanField,
    SelectMultipleField,
    SubmitField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    Length,
    EqualTo,
    ValidationError,
    Optional,
)
from app.models.usuario import Usuario


class UserCreateForm(FlaskForm):
    username = StringField(
        "Nombre de Usuario",
        validators=[
            DataRequired(message="El usuario es obligatorio."),
            Length(
                min=3, max=50, message="El usuario debe tener entre 3 y 50 caracteres."
            ),
        ],
    )
    nombre = StringField(
        "Nombre(s)",
        validators=[DataRequired(message="El nombre es obligatorio."), Length(max=100)],
    )
    apellidos = StringField(
        "Apellidos",
        validators=[
            DataRequired(message="Los apellidos son obligatorios."),
            Length(max=100),
        ],
    )
    email = StringField(
        "Correo Electrónico",
        validators=[
            DataRequired(message="El correo electrónico es obligatorio."),
            Email(message="Ingrese un correo electrónico válido."),
            Length(max=120),
        ],
    )
    password = PasswordField(
        "Contraseña",
        validators=[
            DataRequired(message="La contraseña es obligatoria."),
            Length(min=6, message="Mínimo 6 caracteres."),
        ],
    )
    confirm_password = PasswordField(
        "Confirmar Contraseña",
        validators=[
            DataRequired(message="Confirme la contraseña."),
            EqualTo("password", message="Las contraseñas no coinciden."),
        ],
    )
    activo = BooleanField("Usuario Activo", default=True)
    roles = SelectMultipleField("Roles Asignados", coerce=int)
    submit = SubmitField("Guardar Usuario")

    def validate_username(self, username):
        user = Usuario.query.filter_by(username=username.data.strip()).first()
        if user:
            raise ValidationError("Este nombre de usuario ya está registrado.")

    def validate_email(self, email):
        user = Usuario.query.filter_by(email=email.data.strip().lower()).first()
        if user:
            raise ValidationError("Este correo electrónico ya está registrado.")


class UserEditForm(FlaskForm):
    nombre = StringField(
        "Nombre(s)",
        validators=[DataRequired(message="El nombre es obligatorio."), Length(max=100)],
    )
    apellidos = StringField(
        "Apellidos",
        validators=[
            DataRequired(message="Los apellidos son obligatorios."),
            Length(max=100),
        ],
    )
    email = StringField(
        "Correo Electrónico",
        validators=[
            DataRequired(message="El correo electrónico es obligatorio."),
            Email(message="Ingrese un correo electrónico válido."),
            Length(max=120),
        ],
    )
    new_password = PasswordField(
        "Nueva Contraseña (opcional)",
        validators=[
            Optional(),
            Length(
                min=6, message="La nueva contraseña debe tener al menos 6 caracteres."
            ),
        ],
    )
    confirm_new_password = PasswordField(
        "Confirmar Nueva Contraseña",
        validators=[EqualTo("new_password", message="Las contraseñas no coinciden.")],
    )
    activo = BooleanField("Usuario Activo")
    roles = SelectMultipleField("Roles Asignados", coerce=int)
    submit = SubmitField("Actualizar Usuario")

    def __init__(self, original_email, *args, **kwargs):
        super(UserEditForm, self).__init__(*args, **kwargs)
        self.original_email = original_email

    def validate_email(self, email):
        if email.data.strip().lower() != self.original_email.lower():
            user = Usuario.query.filter_by(email=email.data.strip().lower()).first()
            if user:
                raise ValidationError(
                    "Este correo electrónico ya está asignado a otro usuario."
                )

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError
from app.models.usuario import Usuario


class LoginForm(FlaskForm):
    login = StringField(
        "Usuario o Correo Electrónico",
        validators=[
            DataRequired(message="Por favor ingrese su usuario o correo electrónico.")
        ],
    )
    password = PasswordField(
        "Contraseña",
        validators=[DataRequired(message="Por favor ingrese su contraseña.")],
    )
    remember_me = BooleanField("Recordar mi sesión")
    submit = SubmitField("Iniciar Sesión")


class RegisterForm(FlaskForm):
    username = StringField(
        "Nombre de Usuario",
        validators=[
            DataRequired(message="El nombre de usuario es obligatorio."),
            Length(
                min=3, max=50, message="El usuario debe tener entre 3 y 50 caracteres."
            ),
        ],
    )
    nombre = StringField(
        "Nombre(s)",
        validators=[
            DataRequired(message="El nombre es obligatorio."),
            Length(max=100, message="Máximo 100 caracteres."),
        ],
    )
    apellidos = StringField(
        "Apellidos",
        validators=[
            DataRequired(message="Los apellidos son obligatorios."),
            Length(max=100, message="Máximo 100 caracteres."),
        ],
    )
    email = StringField(
        "Correo Electrónico",
        validators=[
            DataRequired(message="El correo electrónico es obligatorio."),
            Email(message="Ingrese un correo electrónico válido."),
            Length(max=120, message="Máximo 120 caracteres."),
        ],
    )
    password = PasswordField(
        "Contraseña",
        validators=[
            DataRequired(message="La contraseña es obligatoria."),
            Length(min=6, message="La contraseña debe tener al menos 6 caracteres."),
        ],
    )
    confirm_password = PasswordField(
        "Confirmar Contraseña",
        validators=[
            DataRequired(message="Confirme su contraseña."),
            EqualTo("password", message="Las contraseñas no coinciden."),
        ],
    )
    submit = SubmitField("Registrarse")

    def validate_username(self, username):
        user = Usuario.query.filter_by(username=username.data.strip()).first()
        if user:
            raise ValidationError("El nombre de usuario ya está registrado.")

    def validate_email(self, email):
        user = Usuario.query.filter_by(email=email.data.strip().lower()).first()
        if user:
            raise ValidationError("El correo electrónico ya está registrado.")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField(
        "Contraseña Actual",
        validators=[DataRequired(message="Ingrese su contraseña actual.")],
    )
    new_password = PasswordField(
        "Nueva Contraseña",
        validators=[
            DataRequired(message="Ingrese su nueva contraseña."),
            Length(
                min=6, message="La nueva contraseña debe tener al menos 6 caracteres."
            ),
        ],
    )
    confirm_new_password = PasswordField(
        "Confirmar Nueva Contraseña",
        validators=[
            DataRequired(message="Confirme la nueva contraseña."),
            EqualTo("new_password", message="Las contraseñas no coinciden."),
        ],
    )
    submit = SubmitField("Actualizar Contraseña")


class ForgotPasswordForm(FlaskForm):
    email = StringField(
        "Correo Electrónico",
        validators=[
            DataRequired(message="Ingrese su correo electrónico."),
            Email(message="Ingrese un correo electrónico válido."),
        ],
    )
    submit = SubmitField("Enviar Enlace de Recuperación")


class ResetPasswordForm(FlaskForm):
    password = PasswordField(
        "Nueva Contraseña",
        validators=[
            DataRequired(message="Ingrese su nueva contraseña."),
            Length(
                min=6, message="La nueva contraseña debe tener al menos 6 caracteres."
            ),
        ],
    )
    confirm_password = PasswordField(
        "Confirmar Nueva Contraseña",
        validators=[
            DataRequired(message="Confirme la nueva contraseña."),
            EqualTo("password", message="Las contraseñas no coinciden."),
        ],
    )
    submit = SubmitField("Restablecer Contraseña")

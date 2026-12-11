from datetime import datetime, timezone
from itsdangerous import URLSafeTimedSerializer
from flask import current_app
from app.extensions import db
from app.models.usuario import Usuario
from app.models.rol import Rol


class AuthService:
    @staticmethod
    def get_user_by_email(email):
        """Busca un usuario activo o inactivo por su correo electrónico normalizado."""
        if not email or not email.strip():
            return None
        return Usuario.query.filter_by(email=email.strip().lower()).first()

    @staticmethod
    def authenticate(login_input, password):
        """Busca un usuario por username o email y valida su clave y estado activo."""
        login_clean = login_input.strip()
        user = Usuario.query.filter(
            (Usuario.username == login_clean) | (Usuario.email == login_clean.lower())
        ).first()

        if not user:
            return None, "Credenciales de acceso incorrectas."

        if not user.activo:
            return (
                None,
                "Su cuenta de usuario se encuentra inactiva. Contacte al administrador.",
            )

        if not user.check_password(password):
            return None, "Credenciales de acceso incorrectas."

        # Actualizar fecha de último acceso
        user.ultimo_acceso = datetime.now(timezone.utc)
        db.session.commit()

        return user, None

    @staticmethod
    def register_user(username, nombre, apellidos, email, password):
        """Registra un nuevo usuario asignándole automáticamente el rol por defecto 'usuario'."""
        nuevo_usuario = Usuario(
            username=username.strip(),
            nombre=nombre.strip(),
            apellidos=apellidos.strip(),
            email=email.strip().lower(),
            activo=True,
        )
        nuevo_usuario.set_password(password)

        # Asignar rol estándar 'usuario'
        rol_usuario = Rol.query.filter_by(nombre="usuario").first()
        if rol_usuario:
            nuevo_usuario.roles.append(rol_usuario)

        db.session.add(nuevo_usuario)
        db.session.commit()
        return nuevo_usuario

    @staticmethod
    def generate_reset_token(user):
        """Genera un token seguro con expiración para restablecer contraseña."""
        serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
        return serializer.dumps(user.email, salt="password-reset-salt")

    @staticmethod
    def verify_reset_token(token, max_age=3600):
        """Verifica el token de recuperación y retorna el usuario correspondiente."""
        serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
        try:
            email = serializer.loads(token, salt="password-reset-salt", max_age=max_age)
        except Exception:
            return None
        return Usuario.query.filter_by(email=email).first()

    @staticmethod
    def reset_password(user, new_password):
        """Actualiza la contraseña del usuario."""
        user.set_password(new_password)
        db.session.commit()
        return True

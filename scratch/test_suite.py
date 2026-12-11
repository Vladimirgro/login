import unittest
from app import create_app, db
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.permiso import Permiso
from app.services.auth_service import AuthService
from app.services.user_service import UserService
from app.services.role_service import RoleService


class TestRBACSystem(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.client = self.app.test_client()

        # Seed catalog baseline
        self.p_ver = Permiso(
            nombre="usuarios.ver", descripcion="Ver usuarios", categoria="Usuarios"
        )
        self.p_crear = Permiso(
            nombre="usuarios.crear", descripcion="Crear usuarios", categoria="Usuarios"
        )
        self.p_eliminar = Permiso(
            nombre="roles.eliminar", descripcion="Eliminar roles", categoria="Roles"
        )
        db.session.add_all([self.p_ver, self.p_crear, self.p_eliminar])
        db.session.commit()

        self.r_admin = Rol(nombre="superadministrador", descripcion="SuperAdmin")
        self.r_admin.permisos.extend([self.p_ver, self.p_crear, self.p_eliminar])

        self.r_user = Rol(nombre="usuario", descripcion="Usuario estandar")
        self.r_user.permisos.append(self.p_ver)

        db.session.add_all([self.r_admin, self.r_user])
        db.session.commit()

        # Create admin user
        self.admin = Usuario(
            username="admin_test",
            nombre="Admin",
            apellidos="Test",
            email="admin@test.com",
            activo=True,
        )
        self.admin.set_password("AdminPass123!")
        self.admin.roles.append(self.r_admin)

        # Create standard user
        self.std_user = Usuario(
            username="std_test",
            nombre="Standard",
            apellidos="Test",
            email="std@test.com",
            activo=True,
        )
        self.std_user.set_password("UserPass123!")
        self.std_user.roles.append(self.r_user)

        # Create inactive user
        self.inact_user = Usuario(
            username="inact_test",
            nombre="Inactive",
            apellidos="Test",
            email="inact@test.com",
            activo=False,
        )
        self.inact_user.set_password("InactPass123!")
        self.inact_user.roles.append(self.r_user)

        db.session.add_all([self.admin, self.std_user, self.inact_user])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_01_password_hashing(self):
        """Verifica que las contraseñas se almacenen mediante hashes de Werkzeug."""
        self.assertTrue(self.admin.check_password("AdminPass123!"))
        self.assertFalse(self.admin.check_password("WrongPass"))
        self.assertNotEqual(self.admin.password_hash, "AdminPass123!")

    def test_02_authentication_service(self):
        """Verifica la autenticación por usuario/email, bloqueo de inactivos y ultimo_acceso."""
        user, err = AuthService.authenticate("admin_test", "AdminPass123!")
        self.assertIsNotNone(user)
        self.assertIsNone(err)
        self.assertIsNotNone(user.ultimo_acceso)

        user_inact, err_inact = AuthService.authenticate("inact_test", "InactPass123!")
        self.assertIsNone(user_inact)
        self.assertIn("inactiva", err_inact)

        user_fail, err_fail = AuthService.authenticate("admin_test", "WrongPass")
        self.assertIsNone(user_fail)
        self.assertIn("incorrectas", err_fail)

    def test_03_rbac_permissions(self):
        """Verifica la resolución de permisos por rol y jerarquía superadmin."""
        self.assertTrue(self.admin.has_permission("usuarios.ver"))
        self.assertTrue(self.admin.has_permission("roles.eliminar"))

        self.assertTrue(self.std_user.has_permission("usuarios.ver"))
        self.assertFalse(self.std_user.has_permission("roles.eliminar"))

    def test_04_system_role_protection(self):
        """Verifica que no se puedan eliminar los roles protegidos del sistema."""
        with self.assertRaises(ValueError):
            RoleService.delete_role(self.r_admin)

    def test_05_user_creation_restricted_to_superadmin(self):
        """Verifica que el registro público esté deshabilitado y que solo el superadministrador pueda crear cuentas."""
        # 1. Intento de acceso a /auth/register por usuario no autenticado -> Redirige a login con advertencia
        res_reg = self.client.get("/auth/register", follow_redirects=True)
        self.assertIn("deshabilitado", res_reg.get_data(as_text=True))

        # 2. Intento de creación por usuario estándar -> 403 Forbidden
        self.client.post(
            "/auth/login", data={"login": "std_test", "password": "UserPass123!"}
        )
        res_create_std = self.client.get("/users/create")
        self.assertEqual(res_create_std.status_code, 403)

        # 3. Creación por superadministrador -> 200 OK
        self.client.get("/auth/logout")
        self.client.post(
            "/auth/login", data={"login": "admin_test", "password": "AdminPass123!"}
        )
        res_create_admin = self.client.get("/users/create")
        self.assertEqual(res_create_admin.status_code, 200)


if __name__ == "__main__":
    unittest.main()

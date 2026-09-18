# Sistema Web de Autenticación y Autorización RBAC (Python + Flask + MySQL)

Base sólida, modular y escalable para un sistema administrativo desarrollado con **Python**, **Flask (Application Factory + Blueprints)**, **SQLAlchemy ORM**, **Flask-Migrate**, **Flask-Login**, **Flask-WTF** y control de acceso basado en roles y permisos (**RBAC**).

---

## 📋 Características Principales

### 1. Autenticación y Seguridad
- **Login / Logout**: Inicio de sesión dual (por `username` o `email`) con opción de recordar sesión.
- **Registro de Usuarios**: Alta de nuevos usuarios asignándoles automáticamente el rol por defecto `usuario`.
- **Gestión de Contraseñas**: Cambio de contraseña en perfil y sistema de restablecimiento/recuperación mediante tokens seguros expirables (`itsdangerous`).
- **Seguridad Passwords**: Almacenamiento exclusivo mediante hashing de contraseñas (`Werkzeug`).
- **Control de Estado y Auditoría**: Bloqueo de inicio de sesión para usuarios inactivos (`activo=False`) y seguimiento automático de `ultimo_acceso`.
- **Protección CSRF**: Formularios Flask-WTF protegidos globalmente con `CSRFProtect`.

### 2. Control de Acceso Basado en Roles (RBAC)
- **Modelo Relacional N:M**: `Usuario` → `usuario_roles` → `Rol` → `rol_permisos` → `Permiso`.
- **Decorador Backend `@requiere_permiso("permiso.nombre")`**: Intercepta y valida peticiones en el backend devolviendo un error HTTP 403 Forbidden si el usuario carece del permiso.
- **UI Adaptativa en Jinja2**: Funciones globales `puedes("permiso.nombre")` y `tiene_rol("rol.nombre")` para ocultar/mostrar secciones, botones y menús.
- **Protección de Roles del Sistema**: Los roles críticos (`superadministrador`, `administrador`, `usuario`) cuentan con protección contra borrado accidental.

### 3. Modulos de Gestión (CRUDs)
- **CRUD de Usuarios**: Creación, listado, vista detallada, edición con asignación de múltiples roles, restablecimiento de contraseña opcional, alternancia rápida de estado (Activo/Inactivo) y eliminación protegida (no permite auto-eliminación).
- **CRUD de Roles**: Definición de roles con asignación de permisos organizados visualmente por categorías.
- **Catálogo de Permisos**: Inventario de capacidades del sistema agrupadas por categoría funcional (*Usuarios*, *Roles*, *Permisos*, etc.).

### 4. Interfaz de Usuario y Dashboard
- **Diseño Prémium**: Modo oscuro refinado (*Dark Theme*), componentes estilo *Glassmorphism*, transiciones suaves y notificaciones flash con autocierre temporizado.
- **Menú Lateral Colapsable (Sidebar)**: Menú adaptable que recuerda su estado (expandido/colapsado) en `localStorage`.
- **Dashboard Informativo**: Muestra métricas reales del sistema (Total usuarios, usuarios activos, roles, catálogo) y accesos directos condicionados por permisos.
- **Páginas de Error Personalizadas**: Vistas diseñadas para HTTP 403 Forbidden y HTTP 404 Not Found.

---

## 📁 Estructura del Proyecto

```text
c:\projects\login\
├── app/
│   ├── __init__.py            # Application Factory (create_app)
│   ├── config.py              # Configuraciones Development / Production / Testing
│   ├── extensions.py          # Instancias de DB, Migrate, LoginManager, CSRFProtect
│   ├── models/                # Modelos ORM (Usuario, Rol, Permiso)
│   ├── routes/                # Blueprints (auth, main, users, roles, permissions)
│   ├── services/              # Lógica de negocio reusable
│   ├── decorators/            # Decoradores RBAC (@requiere_permiso)
│   ├── forms/                 # Formularios Flask-WTF
│   ├── templates/             # Plantillas Jinja2 (Base, Sidebar, Errors, Dashboard, CRUDs)
│   │   ├── components/        # Componentes reutilizables (sidebar.html, header.html)
│   │   ├── errors/            # Páginas de error (403.html, 404.html)
│   │   ├── auth/              # login, register, profile, change_password, reset_password
│   │   ├── dashboard/         # index.html
│   │   ├── users/             # index, form, detail
│   │   ├── roles/             # index, form
│   │   └── permissions/       # index, form
│   ├── static/                # Archivos estáticos (CSS tokens y JS vanilla)
│   │   ├── css/               # main.css, components.css, auth.css
│   │   └── js/                # main.js, rbac.js
│   └── utils/                 # Context processors Jinja2 y seeder
├── migrations/                # Control de versiones DB (Flask-Migrate / Alembic)
├── scratch/                   # Scripts auxiliares y pruebas unitarias
├── run.py                     # Entrypoint de la aplicación
├── requirements.txt           # Dependencias de Python
├── .env.example               # Plantilla de variables de entorno
├── .env                       # Configuración activa del entorno
└── README.md                  # Documentación del sistema
```

---

## 🛠️ Instalación y Configuración

### 1. Requisitos Previos
- Python 3.10 o superior.
- MySQL 8.0+ (o SQLite en entorno local).

### 2. Configurar Entorno Virtual
```powershell
cd c:\projects\login
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Instalar Dependencias
```powershell
pip install -r requirements.txt
```

### 4. Variables de Entorno (`.env`)
Copiar la plantilla `.env.example` a `.env`:
```env
FLASK_APP=run.py
FLASK_ENV=development
SECRET_KEY=clave_secreta_super_segura_2026
# Para MySQL:
# DATABASE_URL=mysql+pymysql://usuario:password@localhost:3306/nombre_bd
# Para SQLite Local:
DATABASE_URL=sqlite:///instance/dev_rbac.db
```

### 5. Ejecutar Migraciones y Poblado Inicial de la Base de Datos
```powershell
# Ejecutar las migraciones
flask db upgrade

# Sembrar permisos, roles y el usuario superadmin inicial:
flask seed-db
```

> **Credenciales del Usuario Inicial:**
> - **Usuario:** `admin`
> - **Contraseña:** `Admin123!`

### 6. Iniciar el Servidor de Desarrollo
```powershell
python run.py
```
Acceder en el navegador a: `http://127.0.0.1:5000`

---

## 🧪 Pruebas Automáticas

Ejecutar la suite de pruebas unitarias e integración:
```powershell
$env:PYTHONPATH="."; .\venv\Scripts\python.exe scratch/test_suite.py
```

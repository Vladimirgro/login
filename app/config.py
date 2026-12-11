import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-fallback-secret-key-change-me"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session & Cookie security settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True


class DevelopmentConfig(Config):
    DEBUG = True
    db_url = os.environ.get("DATABASE_URL")
    if not db_url or db_url.startswith("sqlite:///instance"):
        # Garantizar ruta absoluta para SQLite en desarrollo
        instance_dir = BASE_DIR / "instance"
        instance_dir.mkdir(exist_ok=True)
        db_path = instance_dir / "dev_rbac.db"
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_path.as_posix()}"
    else:
        SQLALCHEMY_DATABASE_URI = db_url


class ProductionConfig(Config):
    DEBUG = False
    db_url = os.environ.get("DATABASE_URL")
    if not db_url or db_url.startswith("sqlite:///instance"):
        instance_dir = BASE_DIR / "instance"
        instance_dir.mkdir(exist_ok=True)
        db_path = instance_dir / "dev_rbac.db"
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_path.as_posix()}"
    else:
        SQLALCHEMY_DATABASE_URI = db_url

    SESSION_COOKIE_SECURE = (
        os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    )
    REMEMBER_COOKIE_SECURE = (
        os.environ.get("REMEMBER_COOKIE_SECURE", "false").lower() == "true"
    )


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}

import os
import socket
from waitress import serve
from app import create_app, db
from app.utils.seeder import seed_database

env = os.getenv('FLASK_ENV', 'production')
app = create_app(env)

@app.cli.command('seed-db')
def seed_db_command():
    """Comando CLI para poblar la base de datos con roles, permisos y superadmin inicial."""
    seed_database()

def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

if __name__ == '__main__':
    # Inicializar tablas y siembra de catálogos una sola vez antes de servir peticiones
    with app.app_context():
        db.create_all()
        seed_database()

    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    threads = int(os.getenv('WAITRESS_THREADS', 4))
    
    use_dev = os.getenv('USE_DEV_SERVER', 'false').lower() == 'true'
    lan_ip = get_lan_ip()
    
    if use_dev:
        print(f"Iniciando servidor de desarrollo Flask en http://{host}:{port}...")
        print(f" Acceso local:    http://localhost:{port}")
        print(f" Acceso en RED:   http://{lan_ip}:{port}")
        app.run(host=host, port=port, debug=True)
    else:
        print(f"Servidor WSGI de producción Waitress iniciado ({threads} hilos)...")
        print(f" Acceso local:    http://localhost:{port}")
        print(f" Acceso en RED:   http://{lan_ip}:{port}")
        serve(app, host=host, port=port, threads=threads)

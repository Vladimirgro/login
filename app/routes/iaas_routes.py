import os
from pathlib import Path
from flask import Blueprint, render_template, redirect, url_for, flash, request, send_from_directory, current_app
from flask_login import login_required
from werkzeug.utils import secure_filename
from app.decorators.rbac_decorators import requiere_permiso
from app.iaas.service import IaasService

iaas_bp = Blueprint('iaas', __name__, template_folder='../templates/iaas')

@iaas_bp.route('/', methods=['GET'])
@login_required
@requiere_permiso('iaas.ver')
def index():
    default_csv_exists = os.path.exists(IaasService.get_default_csv_path())
    return render_template(
        'iaas/index.html',
        default_csv_exists=default_csv_exists,
        results=None
    )

@iaas_bp.route('/procesar', methods=['POST'])
@login_required
@requiere_permiso('iaas.ver')
def procesar():
    fecha_inicio = request.form.get('fecha_inicio', '').strip()
    fecha_fin = request.form.get('fecha_fin', '').strip()

    uploaded_file = request.files.get('archivo_csv')

    # Validar requerimiento de archivo obligatorio
    if not uploaded_file or uploaded_file.filename == '':
        flash('Es necesario adjuntar un archivo CSV o Excel (.csv, .xlsx) para realizar el procesamiento.', 'warning')
        return redirect(url_for('iaas.index'))

    temp_file_path = None

    try:
        filename = secure_filename(uploaded_file.filename)
        temp_dir = Path(current_app.root_path).parent / 'instance' / 'uploads_temp'
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_file_path = str(temp_dir / filename)
        uploaded_file.save(temp_file_path)

        results = IaasService.process_iaas_data(
            file_path=temp_file_path,
            fecha_inicio=fecha_inicio if fecha_inicio else None,
            fecha_fin=fecha_fin if fecha_fin else None
        )

        flash('¡Procesamiento de datos IAAS completado exitosamente! Los archivos Excel están listos para su descarga.', 'success')
        return render_template(
            'iaas/index.html',
            default_csv_exists=os.path.exists(IaasService.get_default_csv_path()),
            results=results,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin
        )

    except Exception as e:
        flash(f'Error al procesar los datos de IAAS: {str(e)}', 'danger')
        return redirect(url_for('iaas.index'))

    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
            except Exception:
                pass

@iaas_bp.route('/descargar/<run_id>/<filename>', methods=['GET'])
@login_required
@requiere_permiso('iaas.exportar')
def descargar(run_id, filename):
    safe_filename = secure_filename(filename)
    safe_run_id = secure_filename(run_id)
    export_dir = Path(current_app.root_path).parent / 'instance' / 'exports_iaas' / safe_run_id

    if not (export_dir / safe_filename).exists():
        flash('El archivo solicitado no existe o ha caducado.', 'danger')
        return redirect(url_for('iaas.index'))

    return send_from_directory(
        directory=str(export_dir),
        path=safe_filename,
        as_attachment=True
    )

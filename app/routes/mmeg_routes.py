import os
from pathlib import Path
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request,
    send_from_directory,
    current_app,
)
from flask_login import login_required
from werkzeug.utils import secure_filename

from app.decorators.rbac_decorators import requiere_permiso
from app.mmeg.service import MmegService

mmeg_bp = Blueprint("mmeg", __name__, template_folder="../templates/mmeg")


@mmeg_bp.route("/", methods=["GET"])
@login_required
@requiere_permiso("mmeg.ver")
def index():
    return render_template("mmeg/index.html", results=None)


@mmeg_bp.route("/procesar", methods=["POST"])
@login_required
@requiere_permiso("mmeg.ver")
def procesar():
    uploaded_file = request.files.get("archivo_csv")

    if not uploaded_file or uploaded_file.filename == "":
        flash(
            "Es necesario adjuntar un archivo CSV o Excel (.csv, .xlsx) de Morbilidad Materna para realizar el procesamiento.",
            "warning",
        )
        return redirect(url_for("mmeg.index"))

    temp_file_path = None

    try:
        filename = secure_filename(uploaded_file.filename)
        temp_dir = Path(current_app.root_path).parent / "instance" / "uploads_temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_file_path = str(temp_dir / filename)
        uploaded_file.save(temp_file_path)

        results = MmegService.process_mmeg_data(file_path=temp_file_path)

        flash(
            "¡Procesamiento de Morbilidad Materna MMEG completado exitosamente! Los reportes Excel y CSV están listos.",
            "success",
        )
        return render_template("mmeg/index.html", results=results)

    except Exception as e:
        flash(
            f"Error al procesar los datos de Morbilidad Materna (MMEG): {str(e)}",
            "danger",
        )
        return redirect(url_for("mmeg.index"))

    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
            except Exception:
                pass


@mmeg_bp.route("/descargar/<run_id>/<filename>", methods=["GET"])
@login_required
@requiere_permiso("mmeg.exportar")
def descargar(run_id, filename):
    safe_filename = secure_filename(filename)
    safe_run_id = secure_filename(run_id)
    export_dir = (
        Path(current_app.root_path).parent / "instance" / "exports_mmeg" / safe_run_id
    )

    target_filename = safe_filename
    if not (export_dir / target_filename).exists():
        if (export_dir / filename).exists():
            target_filename = filename
        else:
            flash("El archivo solicitado no existe o ha caducado.", "danger")
            return redirect(url_for("mmeg.index"))

    return send_from_directory(
        directory=str(export_dir), path=target_filename, as_attachment=True
    )

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from datetime import date, timedelta
from app import create_app, db
from app.utils.seeder import seed_database
from app.models.plaguicidas_models import (
    NotificacionPlaguicida,
    Manifestacion,
    Tratamiento,
)
from app.models.municipio import Municipio
from app.models.jurisdiccion import Jurisdiccion
from app.models.institucion import Institucion
from app.models.usuario import Usuario
from app.services.plaguicidas_service import PlaguicidasService

app = create_app("testing")
with app.app_context():
    db.create_all()
    seed_database()

    print("\n--- INICIANDO TEST DE INTEGRACIÓN MÓDULO PLAGUICIDAS ---")

    # Fetch seed records
    admin = Usuario.query.filter_by(username="admin").first()
    pachuca = Municipio.query.filter_by(nombre="Pachuca de Soto").first()
    j_pachuca = Jurisdiccion.query.filter_by(clave="J01").first()
    ssh = Institucion.query.filter_by(clave="SSH").first()

    cefalea = Manifestacion.query.filter_by(clave="CEFALEA").first()
    nauseas = Manifestacion.query.filter_by(clave="NAUSEAS").first()
    otro_mc = Manifestacion.query.filter_by(clave="OTRO").first()

    atropina = Tratamiento.query.filter_by(clave="ATROPINA").first()

    print(
        f" [+] Municipio encontrado: {pachuca.nombre} (ID: {pachuca.id}, Jurisdicción: {pachuca.jurisdiccion.nombre})"
    )
    print(f" [+] Institución encontrada: {ssh.nombre}")

    # 1. Crear Notificación de Prueba
    form_data = {
        "fecha_jurisdiccion": date.today() - timedelta(days=5),
        "fecha_estado": date.today() - timedelta(days=2),
        "municipio_id": pachuca.id,
        "jurisdiccion_id": j_pachuca.id,
        "institucion_id": ssh.id,
        "edad": 35,
        "sexo": "Masculino",
        "lugar_residencia": "Colonia Centro, Pachuca",
        "tipo_sustancia": "Organofosforado (Paratión)",
        "lugar_exposicion": "Campo",
        "otro_lugar_exposicion": None,
        "tipo_intoxicacion": "Accidental",
        "otro_tipo_intoxicacion": None,
        "tipo_caso": "Individual",
        "medio_contaminado": "Agua",
        "otro_medio_contaminado": None,
        "via_exposicion": "Oral / Digestiva",
        "manifestaciones": [cefalea.id, nauseas.id, otro_mc.id],
        "otra_manifestacion": "Mareo intenso y taquicardia ligera",
        "tratamientos": [atropina.id],
        "evolucion": "Recuperación / Alta",
        "fecha_defuncion": None,
        "observaciones": "Paciente en observación por 48 horas.",
    }

    notif = PlaguicidasService.create_notificacion(form_data=form_data)

    print(
        f" [+] Notificación de Plaguicida creada con ID: {notif.id} (Folio: {notif.folio})"
    )
    assert notif.id is not None
    assert notif.activo is True
    assert len(notif.manifestaciones) == 3
    assert len(notif.tratamientos) == 1

    # 2. Consultar Notificación creada
    notif_db = PlaguicidasService.get_by_id(notif.id)
    assert notif_db is not None
    assert notif_db.tipo_sustancia == "Organofosforado (Paratión)"
    print(
        f" [+] Consulta exitosa: {notif_db.tipo_sustancia}, Paciente de {notif_db.edad} años, Sexo {notif_db.sexo}"
    )

    # 3. Editar Notificación
    form_data_edit = form_data.copy()
    form_data_edit["edad"] = 36
    form_data_edit["evolucion"] = "Defunción"
    form_data_edit["fecha_defuncion"] = date.today() - timedelta(days=1)
    form_data_edit["manifestaciones"] = [cefalea.id]
    form_data_edit["tratamientos"] = [atropina.id]

    notif_updated = PlaguicidasService.update_notificacion(notif_db, form_data_edit)

    assert notif_updated.edad == 36
    assert notif_updated.evolucion == "Defunción"
    assert notif_updated.fecha_defuncion == date.today() - timedelta(days=1)
    assert len(notif_updated.manifestaciones) == 1
    print(
        f" [+] Edición exitosa: Edad {notif_updated.edad}, Evolución {notif_updated.evolucion}"
    )

    # 4. Soft Delete Notificación
    PlaguicidasService.soft_delete_notificacion(notif_updated.id)
    notif_deleted = PlaguicidasService.get_by_id(notif.id)
    assert notif_deleted is None
    print(f" [+] Borrado lógico (Soft Delete) comprobado exitosamente.")

    print(
        "\n--- TODOS LOS TESTS DE INTEGRACIÓN DE PLAGUICIDAS SE COMPLETARON CON ÉXITO ---"
    )

from datetime import datetime
from sqlalchemy.orm import joinedload
from app.extensions import db
from app.models.plaguicidas_models import (
    NotificacionPlaguicida,
    Manifestacion,
    Tratamiento,
)
from app.models.jurisdiccion import Jurisdiccion
from app.models.institucion import Institucion
from app.models.municipio import Municipio
from app.services.plaguicidas_excel_exporter import generate_plaguicidas_excel


class PlaguicidasService:
    @staticmethod
    def get_filter_catalogs():
        """Obtiene los catálogos de jurisdicciones, instituciones y municipios activos para filtros."""
        jurisdicciones = (
            Jurisdiccion.query.filter_by(activo=True).order_by(Jurisdiccion.clave).all()
        )
        instituciones = (
            Institucion.query.filter_by(activo=True).order_by(Institucion.nombre).all()
        )
        municipios = (
            Municipio.query.filter_by(activo=True).order_by(Municipio.nombre).all()
        )
        return {
            "jurisdicciones": jurisdicciones,
            "instituciones": instituciones,
            "municipios": municipios,
        }

    @staticmethod
    def get_form_catalogs():
        """Obtiene los 5 catálogos activos necesarios para poblar los formularios de notificaciones."""
        return {
            "municipios": Municipio.query.filter_by(activo=True)
            .order_by(Municipio.nombre)
            .all(),
            "jurisdicciones": Jurisdiccion.query.filter_by(activo=True)
            .order_by(Jurisdiccion.clave)
            .all(),
            "instituciones": Institucion.query.filter_by(activo=True)
            .order_by(Institucion.nombre)
            .all(),
            "manifestaciones": Manifestacion.query.filter_by(activo=True)
            .order_by(Manifestacion.id)
            .all(),
            "tratamientos": Tratamiento.query.filter_by(activo=True)
            .order_by(Tratamiento.id)
            .all(),
        }

    @staticmethod
    def get_notification_form_initial_data(notif):
        """Retorna los datos iniciales M:N formateados para poblar el formulario de edición."""
        if not notif:
            return {"manifestaciones": [], "tratamientos": []}
        return {
            "manifestaciones": [m.id for m in notif.manifestaciones],
            "tratamientos": [t.id for t in notif.tratamientos],
        }

    @staticmethod
    def get_all_paginated(page=1, per_page=10, filters=None):
        """Retorna notificaciones activas con paginación y filtros opcionales."""
        query = NotificacionPlaguicida.query.options(
            joinedload(NotificacionPlaguicida.municipio),
            joinedload(NotificacionPlaguicida.jurisdiccion),
        ).filter(NotificacionPlaguicida.activo == True)

        if filters:
            if filters.get("q"):
                search = f"%{filters['q'].strip()}%"
                query = query.filter(
                    (NotificacionPlaguicida.tipo_sustancia.ilike(search))
                    | (NotificacionPlaguicida.lugar_residencia.ilike(search))
                )

            if filters.get("jurisdiccion_id"):
                try:
                    query = query.filter(
                        NotificacionPlaguicida.jurisdiccion_id
                        == int(filters["jurisdiccion_id"])
                    )
                except (ValueError, TypeError):
                    pass

            if filters.get("institucion_id"):
                try:
                    query = query.filter(
                        NotificacionPlaguicida.institucion_id
                        == int(filters["institucion_id"])
                    )
                except (ValueError, TypeError):
                    pass

            if filters.get("municipio_id"):
                try:
                    query = query.filter(
                        NotificacionPlaguicida.municipio_id
                        == int(filters["municipio_id"])
                    )
                except (ValueError, TypeError):
                    pass

            if filters.get("fecha_inicio"):
                try:
                    f_inc = datetime.strptime(
                        filters["fecha_inicio"], "%Y-%m-%d"
                    ).date()
                    query = query.filter(
                        NotificacionPlaguicida.fecha_notificacion_jurisdiccion >= f_inc
                    )
                except ValueError:
                    pass

            if filters.get("fecha_fin"):
                try:
                    f_fin = datetime.strptime(filters["fecha_fin"], "%Y-%m-%d").date()
                    query = query.filter(
                        NotificacionPlaguicida.fecha_notificacion_jurisdiccion <= f_fin
                    )
                except ValueError:
                    pass

        return query.order_by(NotificacionPlaguicida.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )

    @staticmethod
    def get_by_id(notificacion_id):
        """Obtiene una notificación por su ID siempre que esté activa."""
        return NotificacionPlaguicida.query.filter_by(
            id=notificacion_id, activo=True
        ).first()

    @staticmethod
    def create_notificacion(form_data):
        """Crea un nuevo registro de notificación de plaguicida."""
        try:
            lugar_exp = form_data["lugar_exposicion"]
            otro_lugar = (
                form_data.get("otro_lugar_exposicion") if lugar_exp == "Otra" else None
            )

            tipo_intox = form_data["tipo_intoxicacion"]
            otro_tipo = (
                form_data.get("otro_tipo_intoxicacion")
                if tipo_intox == "Otra"
                else None
            )

            medio_cont = form_data["medio_contaminado"]
            otro_medio = (
                form_data.get("otro_medio_contaminado")
                if medio_cont == "Otro"
                else None
            )

            evolucion_val = form_data["evolucion"]
            fecha_def = (
                form_data.get("fecha_defuncion")
                if evolucion_val == "Defunción"
                else None
            )

            notif = NotificacionPlaguicida(
                fecha_notificacion_jurisdiccion=form_data["fecha_jurisdiccion"],
                fecha_notificacion_estado=form_data["fecha_estado"],
                municipio_id=form_data["municipio_id"],
                jurisdiccion_id=form_data["jurisdiccion_id"],
                institucion_id=form_data["institucion_id"],
                edad=form_data["edad"],
                sexo=form_data["sexo"],
                lugar_residencia=form_data["lugar_residencia"].strip()
                if form_data.get("lugar_residencia")
                else "",
                tipo_sustancia=form_data["tipo_sustancia"].strip()
                if form_data.get("tipo_sustancia")
                else "",
                lugar_exposicion=lugar_exp,
                otro_lugar_exposicion=otro_lugar.strip() if otro_lugar else None,
                tipo_intoxicacion=tipo_intox,
                otro_tipo_intoxicacion=otro_tipo.strip() if otro_tipo else None,
                tipo_caso=form_data["tipo_caso"],
                medio_contaminado=medio_cont,
                otro_medio_contaminado=otro_medio.strip() if otro_medio else None,
                via_exposicion=form_data["via_exposicion"],
                otra_manifestacion=form_data.get("otra_manifestacion").strip()
                if form_data.get("otra_manifestacion")
                else None,
                evolucion=evolucion_val,
                fecha_defuncion=fecha_def,
            )
            db.session.add(notif)

            manifestaciones_ids = form_data.get("manifestaciones") or []
            if manifestaciones_ids:
                notif.manifestaciones = Manifestacion.query.filter(
                    Manifestacion.id.in_(manifestaciones_ids)
                ).all()

            tratamientos_ids = form_data.get("tratamientos") or []
            if tratamientos_ids:
                notif.tratamientos = Tratamiento.query.filter(
                    Tratamiento.id.in_(tratamientos_ids)
                ).all()

            db.session.commit()
            return notif
        except Exception as e:
            db.session.rollback()
            raise e

    @staticmethod
    def update_notificacion(notif, form_data):
        """Actualiza un registro de notificación existente."""
        try:
            lugar_exp = form_data["lugar_exposicion"]
            otro_lugar = (
                form_data.get("otro_lugar_exposicion") if lugar_exp == "Otra" else None
            )

            tipo_intox = form_data["tipo_intoxicacion"]
            otro_tipo = (
                form_data.get("otro_tipo_intoxicacion")
                if tipo_intox == "Otra"
                else None
            )

            medio_cont = form_data["medio_contaminado"]
            otro_medio = (
                form_data.get("otro_medio_contaminado")
                if medio_cont == "Otro"
                else None
            )

            evolucion_val = form_data["evolucion"]
            fecha_def = (
                form_data.get("fecha_defuncion")
                if evolucion_val == "Defunción"
                else None
            )

            notif.fecha_notificacion_jurisdiccion = form_data["fecha_jurisdiccion"]
            notif.fecha_notificacion_estado = form_data["fecha_estado"]
            notif.municipio_id = form_data["municipio_id"]
            notif.jurisdiccion_id = form_data["jurisdiccion_id"]
            notif.institucion_id = form_data["institucion_id"]
            notif.edad = form_data["edad"]
            notif.sexo = form_data["sexo"]
            notif.lugar_residencia = (
                form_data["lugar_residencia"].strip()
                if form_data.get("lugar_residencia")
                else ""
            )
            notif.tipo_sustancia = (
                form_data["tipo_sustancia"].strip()
                if form_data.get("tipo_sustancia")
                else ""
            )
            notif.lugar_exposicion = lugar_exp
            notif.otro_lugar_exposicion = otro_lugar.strip() if otro_lugar else None
            notif.tipo_intoxicacion = tipo_intox
            notif.otro_tipo_intoxicacion = otro_tipo.strip() if otro_tipo else None
            notif.tipo_caso = form_data["tipo_caso"]
            notif.medio_contaminado = medio_cont
            notif.otro_medio_contaminado = otro_medio.strip() if otro_medio else None
            notif.via_exposicion = form_data["via_exposicion"]
            notif.otra_manifestacion = (
                form_data.get("otra_manifestacion").strip()
                if form_data.get("otra_manifestacion")
                else None
            )
            notif.evolucion = evolucion_val
            notif.fecha_defuncion = fecha_def
            notif.observaciones = (
                form_data.get("observaciones").strip()
                if form_data.get("observaciones")
                else None
            )

            manifestaciones_ids = form_data.get("manifestaciones") or []
            notif.manifestaciones = (
                Manifestacion.query.filter(
                    Manifestacion.id.in_(manifestaciones_ids)
                ).all()
                if manifestaciones_ids
                else []
            )

            tratamientos_ids = form_data.get("tratamientos") or []
            notif.tratamientos = (
                Tratamiento.query.filter(Tratamiento.id.in_(tratamientos_ids)).all()
                if tratamientos_ids
                else []
            )

            db.session.commit()
            return notif
        except Exception as e:
            db.session.rollback()
            raise e

    @staticmethod
    def soft_delete_notificacion(notificacion_id):
        """Realiza la eliminación lógica (activo = False) de un registro."""
        notif = PlaguicidasService.get_by_id(notificacion_id)
        if not notif:
            return False

        try:
            notif.activo = False
            db.session.commit()
            return True
        except Exception as e:
            db.session.rollback()
            raise e

    @staticmethod
    def get_export_data(filters=None):
        """Obtiene y prepara las estructuras de datos (headers, rows) para la exportación de plaguicidas."""
        query = NotificacionPlaguicida.query.options(
            joinedload(NotificacionPlaguicida.municipio),
            joinedload(NotificacionPlaguicida.jurisdiccion),
            joinedload(NotificacionPlaguicida.institucion),
        ).filter(NotificacionPlaguicida.activo == True)

        if filters:
            if filters.get("jurisdiccion_id"):
                try:
                    query = query.filter(
                        NotificacionPlaguicida.jurisdiccion_id
                        == int(filters["jurisdiccion_id"])
                    )
                except (ValueError, TypeError):
                    pass

            if filters.get("institucion_id"):
                try:
                    query = query.filter(
                        NotificacionPlaguicida.institucion_id
                        == int(filters["institucion_id"])
                    )
                except (ValueError, TypeError):
                    pass

            if filters.get("fecha_inicio"):
                try:
                    f_inicio = datetime.strptime(
                        filters["fecha_inicio"], "%Y-%m-%d"
                    ).date()
                    query = query.filter(
                        NotificacionPlaguicida.fecha_notificacion_jurisdiccion
                        >= f_inicio
                    )
                except ValueError:
                    pass

            if filters.get("fecha_fin"):
                try:
                    f_fin = datetime.strptime(filters["fecha_fin"], "%Y-%m-%d").date()
                    query = query.filter(
                        NotificacionPlaguicida.fecha_notificacion_jurisdiccion <= f_fin
                    )
                except ValueError:
                    pass

        notificaciones = query.order_by(NotificacionPlaguicida.created_at.desc()).all()
        manifestaciones_cat = (
            Manifestacion.query.filter_by(activo=True).order_by(Manifestacion.id).all()
        )

        headers = [
            "Folio",
            "F. Notificación Jurisdicción",
            "F. Notificación Estado",
            "Municipio",
            "Jurisdicción Sanitaria",
            "Institución",
            "Edad",
            "Sexo",
            "Lugar de Residencia",
            "Sustancia / Plaguicida",
            "Clasificación Caso",
            "Lugar Exposición",
            "Especificación Otro Lugar",
            "Tipo Intoxicación",
            "Especificación Otro Tipo",
            "Medio Contaminado",
            "Especificación Otro Medio",
            "Vía de Exposición",
        ]

        for m in manifestaciones_cat:
            headers.append(m.nombre)

        headers.extend(
            [
                "Otra Manifestación",
                "Tratamiento Indicado",
                "Evolución",
                "Fecha Defunción",
                "Observaciones",
                "Fecha Registro",
            ]
        )

        rows = []
        for notif in notificaciones:
            notif_mans_ids = {m.id for m in notif.manifestaciones}
            tratamientos_str = ", ".join([t.nombre for t in notif.tratamientos])

            row = [
                notif.folio,
                notif.fecha_notificacion_jurisdiccion.strftime("%d/%m/%Y")
                if notif.fecha_notificacion_jurisdiccion
                else "",
                notif.fecha_notificacion_estado.strftime("%d/%m/%Y")
                if notif.fecha_notificacion_estado
                else "",
                notif.municipio.nombre if notif.municipio else "",
                notif.jurisdiccion.nombre if notif.jurisdiccion else "",
                notif.institucion.nombre if notif.institucion else "",
                notif.edad,
                notif.sexo,
                notif.lugar_residencia or "",
                notif.tipo_sustancia or "",
                notif.tipo_caso or "",
                notif.lugar_exposicion or "",
                notif.otro_lugar_exposicion or "",
                notif.tipo_intoxicacion or "",
                notif.otro_tipo_intoxicacion or "",
                notif.medio_contaminado or "",
                notif.otro_medio_contaminado or "",
                notif.via_exposicion or "",
            ]

            for m in manifestaciones_cat:
                row.append("Sí" if m.id in notif_mans_ids else "No")

            row.extend(
                [
                    notif.otra_manifestacion or "",
                    tratamientos_str,
                    notif.evolucion or "",
                    notif.fecha_defuncion.strftime("%d/%m/%Y")
                    if notif.fecha_defuncion
                    else "",
                    notif.observaciones or "",
                    notif.created_at.strftime("%d/%m/%Y %H:%M")
                    if notif.created_at
                    else "",
                ]
            )
            rows.append(row)

        return headers, rows

    @staticmethod
    def export_excel(filters=None):
        """Genera un archivo Excel (.xlsx) formateado con las notificaciones filtradas."""
        headers, rows = PlaguicidasService.get_export_data(filters)
        return generate_plaguicidas_excel(headers, rows)

from datetime import datetime, timezone
from app.extensions import db

notificacion_manifestacion = db.Table(
    'notificacion_manifestacion',
    db.Column('notificacion_id', db.Integer, db.ForeignKey('notificaciones.id', ondelete='CASCADE'), primary_key=True),
    db.Column('manifestacion_id', db.Integer, db.ForeignKey('manifestaciones_clinicas.id', ondelete='CASCADE'), primary_key=True)
)

notificacion_tratamiento = db.Table(
    'notificacion_tratamiento',
    db.Column('notificacion_id', db.Integer, db.ForeignKey('notificaciones.id', ondelete='CASCADE'), primary_key=True),
    db.Column('tratamiento_id', db.Integer, db.ForeignKey('tratamientos.id', ondelete='CASCADE'), primary_key=True)
)

class Manifestacion(db.Model):
    __tablename__ = 'manifestaciones_clinicas'

    id = db.Column(db.Integer, primary_key=True)
    clave = db.Column(db.String(50), nullable=False, unique=True, index=True)
    nombre = db.Column(db.String(100), nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)

    def __repr__(self):
        return f'<Manifestacion {self.clave} - {self.nombre}>'

class Tratamiento(db.Model):
    __tablename__ = 'tratamientos'

    id = db.Column(db.Integer, primary_key=True)
    clave = db.Column(db.String(50), nullable=False, unique=True, index=True)
    nombre = db.Column(db.String(100), nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)

    def __repr__(self):
        return f'<Tratamiento {self.clave} - {self.nombre}>'

class NotificacionPlaguicida(db.Model):
    __tablename__ = 'notificaciones'

    id = db.Column(db.Integer, primary_key=True)
    fecha_notificacion_jurisdiccion = db.Column(db.Date, nullable=False, index=True)
    fecha_notificacion_estado = db.Column(db.Date, nullable=False, index=True)

    municipio_id = db.Column(db.Integer, db.ForeignKey('municipios.id'), nullable=False, index=True)
    jurisdiccion_id = db.Column(db.Integer, db.ForeignKey('jurisdicciones.id'), nullable=False, index=True)
    institucion_id = db.Column(db.Integer, db.ForeignKey('instituciones.id'), nullable=False, index=True)

    edad = db.Column(db.Integer, nullable=False)
    sexo = db.Column(db.String(10), nullable=False)
    lugar_residencia = db.Column(db.String(255), nullable=False)

    tipo_sustancia = db.Column(db.String(255), nullable=False)

    lugar_exposicion = db.Column(db.String(50), nullable=False)
    otro_lugar_exposicion = db.Column(db.String(255), nullable=True)

    tipo_intoxicacion = db.Column(db.String(50), nullable=False)
    otro_tipo_intoxicacion = db.Column(db.String(255), nullable=True)

    tipo_caso = db.Column(db.String(50), nullable=False)

    medio_contaminado = db.Column(db.String(50), nullable=False)
    otro_medio_contaminado = db.Column(db.String(255), nullable=True)

    via_exposicion = db.Column(db.String(50), nullable=False)

    otra_manifestacion = db.Column(db.String(255), nullable=True)

    evolucion = db.Column(db.String(50), nullable=False, index=True)
    fecha_defuncion = db.Column(db.Date, nullable=True)

    observaciones = db.Column(db.Text, nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False, index=True)

    municipio = db.relationship('Municipio', backref='notificaciones_plaguicidas', lazy=True)
    jurisdiccion = db.relationship('Jurisdiccion', backref='notificaciones_plaguicidas', lazy=True)
    institucion = db.relationship('Institucion', backref='notificaciones_plaguicidas', lazy=True)

    manifestaciones = db.relationship(
        'Manifestacion',
        secondary=notificacion_manifestacion,
        backref=db.backref('notificaciones', lazy='dynamic'),
        lazy='subquery'
    )

    tratamientos = db.relationship(
        'Tratamiento',
        secondary=notificacion_tratamiento,
        backref=db.backref('notificaciones', lazy='dynamic'),
        lazy='subquery'
    )

    @property
    def fecha_jurisdiccion(self):
        return self.fecha_notificacion_jurisdiccion

    @fecha_jurisdiccion.setter
    def fecha_jurisdiccion(self, value):
        self.fecha_notificacion_jurisdiccion = value

    @property
    def fecha_estado(self):
        return self.fecha_notificacion_estado

    @fecha_estado.setter
    def fecha_estado(self, value):
        self.fecha_notificacion_estado = value

    @property
    def folio_num(self):
        """Calcula el número consecutivo de folio entre las notificaciones activas."""
        if not self.id:
            return 1
        count = db.session.query(db.func.count(NotificacionPlaguicida.id)).filter(
            NotificacionPlaguicida.activo == True,
            NotificacionPlaguicida.id <= self.id
        ).scalar()
        return count if count else 1

    @property
    def folio(self):
        """Devuelve el folio consecutivo formateado (ej. FOL-0001)."""
        return f"FOL-{self.folio_num:04d}"

    def __repr__(self):
        return f'<NotificacionPlaguicida {self.folio} (ID {self.id}) - Edad: {self.edad} - Sexo: {self.sexo}>'

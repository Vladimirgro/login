from datetime import date
from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    IntegerField,
    SelectField,
    DateField,
    TextAreaField,
    SelectMultipleField,
    widgets,
)
from wtforms.validators import (
    DataRequired,
    Optional,
    Length,
    NumberRange,
    ValidationError,
)


class MultiCheckboxField(SelectMultipleField):
    """Campo personalizado para renderizar selecciones múltiples como checkboxes."""

    widget = widgets.ListWidget(prefix_label=False)
    option_widget = widgets.CheckboxInput()


class PlaguicidaNotificacionForm(FlaskForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._manifestacion_otro_id = None

    # 1. Datos Institucionales y Ubicación
    fecha_jurisdiccion = DateField(
        "Fecha de notificación a Jurisdicción",
        format="%Y-%m-%d",
        validators=[
            DataRequired(
                message="La fecha de notificación a jurisdicción es obligatoria."
            )
        ],
    )
    fecha_estado = DateField(
        "Fecha de notificación a Estado",
        format="%Y-%m-%d",
        validators=[
            DataRequired(message="La fecha de notificación a estado es obligatoria.")
        ],
    )
    municipio_id = SelectField(
        "Municipio de ocurrencia",
        coerce=int,
        validators=[DataRequired(message="Debe seleccionar el municipio.")],
    )
    jurisdiccion_id = SelectField(
        "Jurisdicción Sanitaria",
        coerce=int,
        validators=[DataRequired(message="Debe seleccionar la jurisdicción.")],
    )
    institucion_id = SelectField(
        "Institución notificante",
        coerce=int,
        validators=[DataRequired(message="Debe seleccionar la institución.")],
    )

    # 2. Datos del Paciente
    edad = IntegerField(
        "Edad (años)",
        validators=[
            DataRequired(message="La edad es obligatoria."),
            NumberRange(
                min=0, max=130, message="Ingrese una edad válida entre 0 y 130 años."
            ),
        ],
    )
    sexo = SelectField(
        "Sexo",
        choices=[
            ("", "-- Seleccione --"),
            ("Masculino", "Masculino"),
            ("Femenino", "Femenino"),
        ],
        validators=[DataRequired(message="Debe seleccionar el sexo del paciente.")],
    )
    lugar_residencia = StringField(
        "Lugar de residencia",
        validators=[
            DataRequired(message="El lugar de residencia es obligatorio."),
            Length(
                max=255,
                message="El lugar de residencia no debe exceder 255 caracteres.",
            ),
        ],
    )

    # 3. Datos sobre la Intoxicación
    tipo_sustancia = StringField(
        "Tipo de sustancia / Plaguicida",
        validators=[
            DataRequired(message="El tipo de sustancia es obligatorio."),
            Length(max=255, message="La sustancia no debe exceder 255 caracteres."),
        ],
    )
    lugar_exposicion = SelectField(
        "Lugar de exposición",
        choices=[
            ("", "-- Seleccione --"),
            ("Campo", "Campo"),
            ("Casa", "Casa"),
            ("Empresa", "Empresa"),
            ("Otra", "Otra"),
        ],
        validators=[DataRequired(message="Debe seleccionar el lugar de exposición.")],
    )
    otro_lugar_exposicion = StringField(
        "Especifique otro lugar",
        validators=[Optional(), Length(max=255, message="Máximo 255 caracteres.")],
    )

    tipo_intoxicacion = SelectField(
        "Tipo de intoxicación",
        choices=[
            ("", "-- Seleccione --"),
            ("Intencional", "Intencional"),
            ("Accidental", "Accidental"),
            ("Otra", "Otra"),
        ],
        validators=[DataRequired(message="Debe seleccionar el tipo de intoxicación.")],
    )
    otro_tipo_intoxicacion = StringField(
        "Especifique otro tipo",
        validators=[Optional(), Length(max=255, message="Máximo 255 caracteres.")],
    )

    tipo_caso = SelectField(
        "Clasificación del caso",
        choices=[
            ("", "-- Seleccione --"),
            ("Individual", "Individual"),
            ("Colectiva", "Colectiva"),
        ],
        validators=[DataRequired(message="Debe clasificar el caso.")],
    )

    medio_contaminado = SelectField(
        "Medio contaminado",
        choices=[
            ("", "-- Seleccione --"),
            ("Agua", "Agua"),
            ("Alimentos", "Alimentos"),
            ("Tierra", "Tierra"),
            ("Otro", "Otro"),
        ],
        validators=[DataRequired(message="Debe seleccionar el medio contaminado.")],
    )
    otro_medio_contaminado = StringField(
        "Especifique otro medio",
        validators=[Optional(), Length(max=255, message="Máximo 255 caracteres.")],
    )

    via_exposicion = SelectField(
        "Vía de exposición",
        choices=[
            ("", "-- Seleccione --"),
            ("Oral / Digestiva", "Oral / Digestiva"),
            ("Dérmica", "Dérmica"),
            ("Respiratoria", "Respiratoria"),
            ("Oftálmica", "Oftálmica"),
        ],
        validators=[DataRequired(message="Debe seleccionar la vía de exposición.")],
    )

    manifestaciones = MultiCheckboxField("Manifestaciones clínicas", coerce=int)
    otra_manifestacion = StringField(
        "Especifique otra manifestación clínica",
        validators=[Optional(), Length(max=255, message="Máximo 255 caracteres.")],
    )

    tratamientos = MultiCheckboxField("Tratamiento indicado", coerce=int)

    evolucion = SelectField(
        "Evolución",
        choices=[
            ("", "-- Seleccione --"),
            ("Recuperación / Alta", "Recuperación / Alta"),
            ("Traslado", "Traslado"),
            ("Secuelas", "Secuelas"),
            ("Defunción", "Defunción"),
        ],
        validators=[DataRequired(message="Debe seleccionar la evolución.")],
    )
    fecha_defuncion = DateField(
        "Fecha de defunción", format="%Y-%m-%d", validators=[Optional()]
    )

    observaciones = TextAreaField(
        "Observaciones",
        validators=[
            Optional(),
            Length(
                max=1000, message="Las observaciones no pueden exceder 1000 caracteres."
            ),
        ],
    )

    def load_catalog_choices(self, catalogs):
        """Poblar los selectores dinámicamente desde el diccionario de catálogos proporcionado."""
        catalogs = catalogs or {}
        municipios = catalogs.get("municipios") or []
        jurisdicciones = catalogs.get("jurisdicciones") or []
        instituciones = catalogs.get("instituciones") or []
        manifestaciones = catalogs.get("manifestaciones") or []
        tratamientos = catalogs.get("tratamientos") or []

        otro_m = next(
            (m for m in manifestaciones if getattr(m, "clave", None) == "OTRO"), None
        )
        self._manifestacion_otro_id = otro_m.id if otro_m else None

        self.municipio_id.choices = [(0, "-- Seleccione Municipio --")] + [
            (m.id, m.nombre) for m in municipios
        ]
        self.jurisdiccion_id.choices = [(0, "-- Seleccione Jurisdicción --")] + [
            (j.id, j.nombre) for j in jurisdicciones
        ]
        self.institucion_id.choices = [(0, "-- Seleccione Institución --")] + [
            (i.id, i.nombre) for i in instituciones
        ]
        self.manifestaciones.choices = [(m.id, m.nombre) for m in manifestaciones]
        self.tratamientos.choices = [(t.id, t.nombre) for t in tratamientos]

    def validate_municipio_id(self, field):
        """Validar que se seleccione un municipio válido (> 0)."""
        if not field.data or field.data == 0:
            raise ValidationError("Debe seleccionar el municipio de ocurrencia.")

    def validate_jurisdiccion_id(self, field):
        """Validar que se seleccione una jurisdicción válida (> 0)."""
        if not field.data or field.data == 0:
            raise ValidationError("Debe seleccionar la jurisdicción sanitaria.")

    def validate_institucion_id(self, field):
        """Validar que se seleccione una institución válida (> 0)."""
        if not field.data or field.data == 0:
            raise ValidationError("Debe seleccionar la institución notificante.")

    def validate_fecha_jurisdiccion(self, field):
        """Regla: fecha_jurisdiccion <= hoy"""
        if field.data and field.data > date.today():
            raise ValidationError(
                "La fecha de notificación a jurisdicción no puede ser posterior a la fecha actual."
            )

    def validate_fecha_estado(self, field):
        """Regla: fecha_jurisdiccion <= fecha_estado y fecha_estado <= hoy"""
        if field.data:
            if field.data > date.today():
                raise ValidationError(
                    "La fecha de notificación a Estado no puede ser posterior a la fecha actual."
                )
            if (
                self.fecha_jurisdiccion.data
                and field.data < self.fecha_jurisdiccion.data
            ):
                raise ValidationError(
                    "La fecha de notificación a Estado debe ser mayor o igual a la fecha a jurisdicción."
                )

    def validate_otro_lugar_exposicion(self, field):
        """Obligatorio si lugar_exposicion == 'Otra'"""
        if self.lugar_exposicion.data == "Otra" and not (
            field.data and field.data.strip()
        ):
            raise ValidationError("Debe especificar el otro lugar de exposición.")

    def validate_otro_tipo_intoxicacion(self, field):
        """Obligatorio si tipo_intoxicacion == 'Otra'"""
        if self.tipo_intoxicacion.data == "Otra" and not (
            field.data and field.data.strip()
        ):
            raise ValidationError("Debe especificar el otro tipo de intoxicación.")

    def validate_otro_medio_contaminado(self, field):
        """Obligatorio si medio_contaminado == 'Otro'"""
        if self.medio_contaminado.data == "Otro" and not (
            field.data and field.data.strip()
        ):
            raise ValidationError("Debe especificar el otro medio contaminado.")

    def validate_manifestaciones(self, field):
        """Obligatorio seleccionar al menos 1 manifestación clínica."""
        if not field.data or len(field.data) == 0:
            raise ValidationError(
                "Debe seleccionar al menos una manifestación clínica."
            )

    def validate_otra_manifestacion(self, field):
        """Obligatorio si se selecciona la manifestación 'OTRO'"""
        otro_id = self._manifestacion_otro_id
        if otro_id and otro_id in (self.manifestaciones.data or []):
            if not (field.data and field.data.strip()):
                raise ValidationError("Debe especificar otra manifestación clínica.")

    def validate_tratamientos(self, field):
        """Obligatorio seleccionar al menos 1 tratamiento indicado."""
        if not field.data or len(field.data) == 0:
            raise ValidationError("Debe seleccionar al menos un tratamiento indicado.")

    def validate_fecha_defuncion(self, field):
        """Obligatorio si evolución es 'Defunción' y no puede ser futura"""
        if self.evolucion.data == "Defunción":
            if not field.data:
                raise ValidationError(
                    "La fecha de defunción es obligatoria cuando la evolución es Defunción."
                )
            if field.data > date.today():
                raise ValidationError(
                    "La fecha de defunción no puede ser posterior a la fecha actual."
                )

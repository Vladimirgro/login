document.addEventListener('DOMContentLoaded', function() {
    // 1. Obtener la fecha actual en formato YYYY-MM-DD en la zona horaria local
    function getTodayString() {
        const today = new Date();
        const year = today.getFullYear();
        const month = String(today.getMonth() + 1).padStart(2, '0');
        const day = String(today.getDate()).padStart(2, '0');
        return `${year}-${month}-${day}`;
    }

    const todayStr = getTodayString();

    // 2. Bloquear y validar todos los campos de tipo date para evitar fechas futuras
    const dateInputs = document.querySelectorAll('input[type="date"]');
    dateInputs.forEach(function(dateInput) {
        dateInput.setAttribute('max', todayStr);

        dateInput.addEventListener('change', function() {
            if (this.value && this.value > todayStr) {
                if (typeof Swal !== 'undefined') {
                    Swal.fire({
                        icon: 'warning',
                        title: 'Fecha no válida',
                        text: 'La fecha seleccionada no puede ser posterior a la fecha actual (' + todayStr + '). Se ajustará al día de hoy.',
                        confirmButtonColor: '#0284c7',
                        background: '#1e293b',
                        color: '#f8fafc'
                    });
                } else {
                    alert('La fecha seleccionada no puede ser posterior a la fecha actual (' + todayStr + '). Se ajustará a la fecha de hoy.');
                }
                this.value = todayStr;
            }
            validateDateRange();
        });

        dateInput.addEventListener('input', function() {
            if (this.value && this.value > todayStr) {
                this.value = todayStr;
            }
        });
    });

    // Validación interactiva entre Fecha Jurisdicción y Fecha Estado
    const fechaJurisdiccion = document.getElementById('fecha_jurisdiccion');
    const fechaEstado = document.getElementById('fecha_estado');

    function validateDateRange() {
        if (fechaJurisdiccion && fechaEstado && fechaJurisdiccion.value) {
            fechaEstado.setAttribute('min', fechaJurisdiccion.value);
            if (fechaEstado.value && fechaEstado.value < fechaJurisdiccion.value) {
                fechaEstado.value = fechaJurisdiccion.value;
            }
        }
    }

    if (fechaJurisdiccion) {
        fechaJurisdiccion.addEventListener('change', validateDateRange);
    }
    validateDateRange();

    // 3. Función auxiliar para evaluar si una cadena representa "Otro", "Otra", "Otros", "Otras"
    function isOtroString(str) {
        if (!str) return false;
        const s = str.toString().trim().toUpperCase();
        return s === 'OTRO' || 
               s === 'OTRA' || 
               s === 'OTROS' || 
               s === 'OTRAS' ||
               s.startsWith('OTRO') || 
               s.startsWith('OTRA');
    }

    function checkSelectOtro(selectElem) {
        if (!selectElem) return false;
        const val = selectElem.value;
        const text = selectElem.options && selectElem.selectedIndex >= 0 ? selectElem.options[selectElem.selectedIndex].text : '';
        return isOtroString(val) || isOtroString(text);
    }

    // Vinculación dinámica universal para selectores condicionales
    function bindSelectConditional(selectId, wrapperId, inputId, customCondition) {
        const selectElem = document.getElementById(selectId);
        const wrapperElem = document.getElementById(wrapperId);
        const inputElem = document.getElementById(inputId);

        if (!selectElem || !wrapperElem) return;

        function updateVisibility() {
            const isMatched = customCondition ? customCondition(selectElem) : checkSelectOtro(selectElem);
            const hasValue = inputElem && inputElem.value && inputElem.value.trim() !== '';

            if (isMatched || hasValue) {
                wrapperElem.style.display = 'block';
                wrapperElem.classList.remove('d-none');
                wrapperElem.classList.add('fade-in');
            } else {
                wrapperElem.style.display = 'none';
                wrapperElem.classList.add('d-none');
                wrapperElem.classList.remove('fade-in');
                if (inputElem) {
                    inputElem.value = '';
                }
            }
        }

        selectElem.addEventListener('change', updateVisibility);
        selectElem.addEventListener('input', updateVisibility);
        updateVisibility();
    }

    // Lugar de exposición -> "Otra" -> muestra Especifique otro lugar
    bindSelectConditional('lugar_exposicion', 'container_otro_lugar', 'otro_lugar_exposicion');

    // Tipo de intoxicación -> "Otra" -> muestra Especifique otro tipo
    bindSelectConditional('tipo_intoxicacion', 'container_otro_tipo', 'otro_tipo_intoxicacion');

    // Medio contaminado -> "Otro" -> muestra Especifique otro medio
    bindSelectConditional('medio_contaminado', 'container_otro_medio', 'otro_medio_contaminado');

    // Evolución -> "Defunción" -> muestra Fecha de Defunción
    bindSelectConditional('evolucion', 'container_fecha_defuncion', 'fecha_defuncion', function(selectElem) {
        if (!selectElem) return false;
        const val = selectElem.value;
        const text = selectElem.options && selectElem.selectedIndex >= 0 ? selectElem.options[selectElem.selectedIndex].text : '';
        return val === 'Defunción' || text === 'Defunción';
    });

    // 4. Manejo dinámico para la opción "OTRO" en Manifestaciones Clínicas (Checkboxes)
    function setupOtroManifestacion() {
        const wrapperElem = document.getElementById('container_otra_manifestacion');
        const inputElem = document.getElementById('otra_manifestacion');
        const checkboxes = document.querySelectorAll('input[name="manifestaciones"]');

        if (!wrapperElem) return;

        function updateOtraManifestacion() {
            let isChecked = false;
            checkboxes.forEach(function(cb) {
                const label = document.querySelector('label[for="' + cb.id + '"]');
                const labelText = label ? label.textContent : '';
                if (cb.checked && isOtroString(labelText)) {
                    isChecked = true;
                }
            });
            const hasValue = inputElem && inputElem.value && inputElem.value.trim() !== '';

            if (isChecked || hasValue) {
                wrapperElem.style.display = 'block';
                wrapperElem.classList.remove('d-none');
                wrapperElem.classList.add('fade-in');
            } else {
                wrapperElem.style.display = 'none';
                wrapperElem.classList.add('d-none');
                wrapperElem.classList.remove('fade-in');
                if (inputElem) inputElem.value = '';
            }
        }

        checkboxes.forEach(function(cb) {
            cb.addEventListener('change', updateOtraManifestacion);
        });
        updateOtraManifestacion();
    }

    setupOtroManifestacion();

    // 5. Contador de caracteres en observaciones
    const obsTextarea = document.getElementById('observaciones');
    const charCounter = document.getElementById('charCounter');
    if (obsTextarea && charCounter) {
        function updateCharCount() {
            const len = obsTextarea.value.length;
            charCounter.textContent = len + ' / 1000';
            if (len > 900) {
                charCounter.style.color = '#ef4444';
            } else {
                charCounter.style.color = 'var(--text-muted, #64748b)';
            }
        }
        obsTextarea.addEventListener('input', updateCharCount);
        updateCharCount();
    }

    // 6. VALIDACIÓN Y MENSAJE DE CONFIRMACIÓN AL GUARDAR REGISTRO CON SWEETALERT2
    const plaguicidasForm = document.querySelector('form');
    if (plaguicidasForm) {
        let isConfirmedSubmit = false;

        plaguicidasForm.addEventListener('submit', function(e) {
            if (isConfirmedSubmit) {
                return; // Permite el envío una vez confirmado
            }

            let isValid = true;
            let firstInvalidElem = null;

            function setError(elem, isError) {
                if (!elem) return;
                if (isError) {
                    elem.classList.add('is-invalid');
                    isValid = false;
                    if (!firstInvalidElem) {
                        firstInvalidElem = elem;
                    }
                } else {
                    elem.classList.remove('is-invalid');
                }
            }

            // 1. Fechas
            const fJuris = document.getElementById('fecha_jurisdiccion');
            const fEst = document.getElementById('fecha_estado');
            setError(fJuris, !fJuris || !fJuris.value || fJuris.value > todayStr);
            setError(fEst, !fEst || !fEst.value || fEst.value > todayStr || (fJuris && fJuris.value && fEst.value < fJuris.value));

            // 2. Selects obligatorios (Institución, Jurisdicción, Municipio)
            ['institucion_id', 'jurisdiccion_id', 'municipio_id'].forEach(function(id) {
                const sel = document.getElementById(id);
                setError(sel, !sel || !sel.value || sel.value === '0' || sel.value === '');
            });

            // 3. Edad, Sexo, Residencia
            const edadInput = document.getElementById('edad');
            const edadVal = edadInput ? parseInt(edadInput.value, 10) : NaN;
            setError(edadInput, !edadInput || isNaN(edadVal) || edadVal < 0 || edadVal > 130);

            const sexoInput = document.getElementById('sexo');
            setError(sexoInput, !sexoInput || !sexoInput.value);

            const resInput = document.getElementById('lugar_residencia');
            setError(resInput, !resInput || !resInput.value.trim());

            // 4. Intoxicación
            const sustInput = document.getElementById('tipo_sustancia');
            setError(sustInput, !sustInput || !sustInput.value.trim());

            const casoInput = document.getElementById('tipo_caso');
            setError(casoInput, !casoInput || !casoInput.value);

            const lugInput = document.getElementById('lugar_exposicion');
            setError(lugInput, !lugInput || !lugInput.value);
            if (lugInput && isOtroString(lugInput.value)) {
                const otroLug = document.getElementById('otro_lugar_exposicion');
                setError(otroLug, !otroLug || !otroLug.value.trim());
            }

            const tipoIntoxInput = document.getElementById('tipo_intoxicacion');
            setError(tipoIntoxInput, !tipoIntoxInput || !tipoIntoxInput.value);
            if (tipoIntoxInput && isOtroString(tipoIntoxInput.value)) {
                const otroTipo = document.getElementById('otro_tipo_intoxicacion');
                setError(otroTipo, !otroTipo || !otroTipo.value.trim());
            }

            const medInput = document.getElementById('medio_contaminado');
            setError(medInput, !medInput || !medInput.value);
            if (medInput && isOtroString(medInput.value)) {
                const otroMed = document.getElementById('otro_medio_contaminado');
                setError(otroMed, !otroMed || !otroMed.value.trim());
            }

            const viaInput = document.getElementById('via_exposicion');
            setError(viaInput, !viaInput || !viaInput.value);

            // 5. Manifestaciones y Tratamientos
            const manifChecked = document.querySelectorAll('input[name="manifestaciones"]:checked');
            const manifGrid = document.querySelector('input[name="manifestaciones"]');
            setError(manifGrid, manifChecked.length === 0);

            let otroManifChecked = false;
            document.querySelectorAll('input[name="manifestaciones"]:checked').forEach(function(cb) {
                const label = document.querySelector('label[for="' + cb.id + '"]');
                if (label && isOtroString(label.textContent)) {
                    otroManifChecked = true;
                }
            });
            if (otroManifChecked) {
                const otraManifInput = document.getElementById('otra_manifestacion');
                setError(otraManifInput, !otraManifInput || !otraManifInput.value.trim());
            }

            const tratChecked = document.querySelectorAll('input[name="tratamientos"]:checked');
            const tratGrid = document.querySelector('input[name="tratamientos"]');
            setError(tratGrid, tratChecked.length === 0);

            // 6. Evolución
            const evoInput = document.getElementById('evolucion');
            setError(evoInput, !evoInput || !evoInput.value);
            if (evoInput && evoInput.value === 'Defunción') {
                const defInput = document.getElementById('fecha_defuncion');
                setError(defInput, !defInput || !defInput.value || defInput.value > todayStr);
            }

            if (!isValid) {
                e.preventDefault();
                e.stopPropagation();
                if (firstInvalidElem) {
                    firstInvalidElem.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    firstInvalidElem.focus();
                }
                if (typeof Swal !== 'undefined') {
                    Swal.fire({
                        icon: 'error',
                        title: 'Formulario Incompleto',
                        text: 'Por favor verifique los campos marcados en rojo antes de guardar el registro.',
                        confirmButtonColor: '#0284c7',
                        background: '#1e293b',
                        color: '#f8fafc'
                    });
                } else {
                    alert('Por favor verifique los campos marcados en rojo. Hay información requerida o inválida antes de poder guardar.');
                }
                return;
            }

            // SI TODO ES VÁLIDO: Mostrar diálogo de confirmación con SweetAlert2
            e.preventDefault();
            if (typeof Swal !== 'undefined') {
                Swal.fire({
                    title: '¿Confirmar guardado del registro?',
                    text: 'Verifique que la información epidemiológica capturada sea correcta antes de guardar.',
                    icon: 'question',
                    showCancelButton: true,
                    confirmButtonColor: '#0284c7',
                    cancelButtonColor: '#475569',
                    confirmButtonText: '<i class="fa-solid fa-floppy-disk me-1"></i> Sí, guardar',
                    cancelButtonText: 'Cancelar',
                    background: '#1e293b',
                    color: '#f8fafc'
                }).then((result) => {
                    if (result.isConfirmed) {
                        isConfirmedSubmit = true;
                        plaguicidasForm.submit();
                    }
                });
            } else {
                if (confirm('¿Desea guardar la información de la notificación registrada?')) {
                    isConfirmedSubmit = true;
                    plaguicidasForm.submit();
                }
            }
        });
    }
});

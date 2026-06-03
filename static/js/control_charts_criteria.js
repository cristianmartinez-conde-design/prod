let controlCriteriaInstance;

class ControlChartsCriteria {
    constructor() {
        this.initializeElements();
        this.setupEventListeners();

        // Agregar listener al selector de KPI
        document.getElementById('kpi-select').addEventListener('change', () => {
            const kpiSeleccionado = document.getElementById('kpi-select').value;
            const criterioExperto = Array.from(this.criterioSelect.options).find(option => option.value === 'experto');

            if (criterioExperto) {
                if (!PREDEFINED_LIMITS[kpiSeleccionado]) {
                    criterioExperto.disabled = true;
                    if (this.criterioSelect.value === 'experto') {
                        this.criterioSelect.value = 'ninguno';
                        this.handleCriterioChange();
                    }
                } else {
                    criterioExperto.disabled = false;
                }
            }
        });
    }

    initializeElements() {
        this.criterioSelect = document.getElementById('criterio-select');
        this.criterioEstadistico = document.getElementById('criterio-estadistico');
        this.bandasSelect = document.getElementById('bandas-select');
        this.limitesContainer = document.getElementById('limites-container');
        this.btnAgregarLimite = document.getElementById('agregar-limite');
    }

    setupEventListeners() {
        this.criterioSelect.addEventListener('change', () => this.handleCriterioChange());
        this.btnAgregarLimite.addEventListener('click', () => this.agregarLimitePeriodo());
    }

    handleCriterioChange() {
        const criterio = this.criterioSelect.value;
        const kpiSeleccionado = document.getElementById('kpi-select').value;
        this.criterioEstadistico.classList.toggle('d-none', criterio !== 'estadistico');

        if (criterio === 'experto') {
            if (!PREDEFINED_LIMITS[kpiSeleccionado]) {
                this.criterioSelect.value = 'ninguno';
                alert('Este KPI no tiene criterios de experto definidos.');
                return;
            }
            console.log('Límites predefinidos encontrados:', PREDEFINED_LIMITS[kpiSeleccionado]);
        }
    }

    agregarLimitePeriodo() {
        const limiteElement = document.createElement('div');
        limiteElement.className = 'limite-periodo mb-3 border p-3 rounded';
        limiteElement.innerHTML = `
            <div class="d-flex justify-content-between align-items-center mb-2">
                <h6 class="mb-0">Límite de Control</h6>
                <button class="btn btn-sm btn-outline-danger eliminar-limite">
                    <i class="fas fa-times"></i>
                </button>
            </div>
            <div class="row g-2 mb-2">
                <div class="col-6">
                    <label class="form-label">Fecha Inicio</label>
                    <input type="date" class="form-control fecha-inicio" required>
                </div>
                <div class="col-6">
                    <label class="form-label">Fecha Fin</label>
                    <input type="date" class="form-control fecha-fin" required>
                </div>
            </div>
            <div class="row g-2">
                <div class="col-6">
                    <label class="form-label">Límite Superior</label>
                    <input type="number" class="form-control limite-superior" step="0.01" required>
                </div>
                <div class="col-6">
                    <label class="form-label">Límite Inferior</label>
                    <input type="number" class="form-control limite-inferior" step="0.01" required>
                </div>
            </div>
        `;

        // Agregar event listener para el botón eliminar
        const btnEliminar = limiteElement.querySelector('.eliminar-limite');
        btnEliminar.addEventListener('click', () => limiteElement.remove());

        this.limitesContainer.appendChild(limiteElement);
    }

    getLimites() {
        const criterio = this.criterioSelect.value;
        const kpiSeleccionado = document.getElementById('kpi-select').value;

        const limites = {
            personalizado: false,
            estadistico: false,
            experto: false,
            porPeriodo: []
        };

        // Obtener límites por periodo si existen
        const limitesElements = this.limitesContainer.querySelectorAll('.limite-periodo');
        limitesElements.forEach(elemento => {
            const fechaInicio = elemento.querySelector('.fecha-inicio').value;
            const fechaFin = elemento.querySelector('.fecha-fin').value;
            const limiteSuperior = parseFloat(elemento.querySelector('.limite-superior').value);
            const limiteInferior = parseFloat(elemento.querySelector('.limite-inferior').value);

            if (fechaInicio && fechaFin && !isNaN(limiteSuperior) && !isNaN(limiteInferior)) {
                limites.porPeriodo.push({
                    fechaInicio,
                    fechaFin,
                    limiteSuperior,
                    limiteInferior
                });
            }
        });

        // Configurar múltiples tipos de límites, con prioridad en personalizados
        if (limites.porPeriodo.length > 0) {
            limites.personalizado = true;
            console.log('Aplicando límites personalizados por periodo');
        }

        // Agregar límites de experto si están disponibles
        if (criterio === 'experto' && PREDEFINED_LIMITS[kpiSeleccionado]) {
            limites.experto = true;
            limites.predefinidos = {
                superior: PREDEFINED_LIMITS[kpiSeleccionado].ucl,
                inferior: PREDEFINED_LIMITS[kpiSeleccionado].lcl
            };
            console.log('Aplicando límites predefinidos para:', kpiSeleccionado);
        }

        // Agregar límites estadísticos si están seleccionados
        if (criterio === 'estadistico') {
            limites.estadistico = true;
            const bandas = parseInt(this.bandasSelect.value);
            limites.desviaciones = !isNaN(bandas) ? bandas : 1;
            console.log('Aplicando límites estadísticos con', limites.desviaciones, 'desviaciones');
        }

        console.log('Límites generados:', limites);
        return limites;
    }
}

controlCriteriaInstance = new ControlChartsCriteria();
window.controlCriteria = controlCriteriaInstance;

function updateKPIList() {
    const procesoSelect = document.getElementById('proceso-select');
    const subprocesoSelect = document.getElementById('subproceso-select');
    const itemSelect = document.getElementById('item-select');
    const subitemSelect = document.getElementById('subitem-select');
    const kpiSelect = document.getElementById('kpi-select');

    // Obtener valores seleccionados
    const selectedProceso = procesoSelect.value;
    const selectedSubproceso = subprocesoSelect.value;
    const selectedItem = itemSelect.value;
    const selectedSubitem = subitemSelect.value;

    // Filtrar KPIs según las selecciones y eliminar duplicados
    const filteredKPIs = [...new Set(kpiData
        .filter(kpi => {
            return (!selectedProceso || kpi.proceso === selectedProceso) &&
                (!selectedSubproceso || kpi.sub_proceso === selectedSubproceso) &&
                (!selectedItem || kpi.item === selectedItem) &&
                (!selectedSubitem || kpi.sub_item === selectedSubitem);
        })
        .map(kpi => kpi.id_kpi))] // Convertir a array de id_kpi únicos
        .map(id_kpi => {
            // Encontrar el primer registro con este id_kpi que tenga id_kpi_visualizacion
            return kpiData.find(kpi => kpi.id_kpi === id_kpi && kpi.id_kpi_visualizacion) ||
                kpiData.find(kpi => kpi.id_kpi === id_kpi); // fallback al primer registro si no hay visualización
        });

    // Limpiar el selector de KPIs
    kpiSelect.innerHTML = '<option value="">Seleccione un KPI</option>';

    // Llenar el selector con los KPIs filtrados
    filteredKPIs.forEach(kpi => {
        const option = document.createElement('option');
        option.value = kpi.id_kpi;
        // Usar id_kpi_visualizacion si existe, sino formatear id_kpi
        option.innerHTML = `${kpi.id_kpi_visualizacion ||
            kpi.id_kpi.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, char => char.toUpperCase())}
                            <span style="float: right;">
                                <span style="display: inline-block; width: 8px; height: 8px; background-color: green; border-radius: 50%; margin-left: 2px;"></span>
                                <span style="display: inline-block; width: 8px; height: 8px; background-color: green; border-radius: 50%; margin-left: 2px;"></span>
                                <span style="display: inline-block; width: 8px; height: 8px; background-color: green; border-radius: 50%; margin-left: 2px;"></span>
                            </span>`;
        kpiSelect.appendChild(option);
    });
}

// Primero declaramos los estilos
const styleSheet = document.createElement("style");
styleSheet.textContent = `
    .tooltip.custom-tooltip {
        opacity: 1;
        pointer-events: auto !important;
        position: absolute;
        width: 300px !important;
    }

    .tooltip.custom-tooltip .tooltip-inner {
        background: white;
        border: 1px solid #e2e8f0;
        padding: 12px;
        width: 300px;
        max-width: 300px;
        min-width: 300px;
        text-align: left;
        font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
        color: #1a202c;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }

    .tooltip-content {
        display: flex;
        flex-direction: column;
        gap: 8px;
        width: 100%;
    }

    .tooltip-text {
        font-size: 0.8125rem;
        line-height: 1.4;
        color: #1a202c;
        margin-bottom: 8px;
        width: 100%;
    }

    .tooltip-button {
        text-align: center;
        margin-top: 8px;
    }

    .tooltip-button .btn {
        font-size: 0.75rem;
        padding: 6px 12px;
        transition: all 0.2s ease;
        background-color: #4a5568;
        color: white;
        border: none;
        width: auto;
        display: inline-block;
    }

    .tooltip-button .btn:hover {
        transform: translateY(-1px);
        background-color: #2d3748;
    }

    .select2-container {
        min-width: 200px !important;
        max-width: 100% !important;
    }

    .kpi-option {
        display: flex;
        justify-content: space-between;
        align-items: center;
        width: 100%;
        padding-right: 8px;
    }

    .circles-container {
        display: flex;
        gap: 3px;
        align-items: center;
        margin-left: 12px;
        padding: 2px;
        cursor: pointer;
    }

    .certification-circle {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        margin-left: 2px;
        transition: transform 0.2s ease;
    }

    .circles-container:hover .certification-circle {
        transform: scale(1.2);
    }

    .tooltip.custom-tooltip .tooltip-arrow::before {
        border-top-color: white;
    }

    .tooltip.custom-tooltip .tooltip-arrow::after {
        content: '';
        position: absolute;
        border-width: 5px;
        border-style: solid;
        border-color: transparent;
        border-top-color: white;
    }

    /* Estilos del modal */
    .modal-dialog {
        max-width: 600px;
    }

    .modal-dialog-centered {
        display: flex;
        align-items: center;
        min-height: calc(100% - 1rem);
    }

    @media (min-width: 576px) {
        .modal-dialog-centered {
            min-height: calc(100% - 3.5rem);
        }
    }

    .kpi-info {
        padding: 1rem;
    }

    .info-section {
        margin-bottom: 1.5rem;
        padding: 1rem;
        background-color: #f8fafc;
        border-radius: 0.5rem;
    }

    .info-section:last-child {
        margin-bottom: 0;
    }

    .info-title {
        color: #2c3e50;
        margin-bottom: 1rem;
        font-weight: 600;
        border-bottom: 2px solid #e2e8f0;
        padding-bottom: 0.5rem;
    }

    .info-section p {
        margin-bottom: 0.5rem;
        line-height: 1.5;
    }

    .info-section p:last-child {
        margin-bottom: 0;
    }

    .info-section strong {
        color: #4a5568;
    }
`;

// Agregar los estilos al documento
document.head.appendChild(styleSheet);

// Variable para rastrear el tooltip activo - declarada como global
window.activeTooltip = null;

// Función para limpiar todos los tooltips excepto el activo
function clearOtherTooltips(currentContainer) {
    $('.tooltip').each(function () {
        const tooltipElement = $(this);
        if (!currentContainer || !currentContainer.contains(tooltipElement[0])) {
            tooltipElement.remove();
        }
    });
}

// function formatKPIOption(kpi, element) {
//     if (!kpi.id) {
//         return kpi.text;
//     }

//     // Obtener el KPI completo para acceder a certificacion_final y comentario_certificacion
//     const kpiDataItem = kpiData.find(item => item.id_kpi === kpi.id);

//     // Determinar el número de círculos verdes
//     const numCircles = kpiDataItem ? kpiDataItem.certificacion_final : 0;

//     // Verificar si es una opción seleccionada
//     const isSelected = element && element.selected;

    // Crear el contenido del tooltip
    // const tooltipContent = kpiDataItem ?
    //     `<div class='tooltip-content'>
    //         <div class='tooltip-text'>${kpiDataItem.comentario_certificacion || 'Sin información de certificación'}</div>
    //         <div class='tooltip-button'>
    //             <button class='btn btn-sm btn-primary more-info-btn' type='button' data-kpi-id="${kpiDataItem.id_kpi}">
    //                 Más información
    //             </button>
    //         </div>
    //     </div>` : '';

    // Crear los círculos
    // const circles = Array.from({ length: 3 }, (_, index) => {
    //     const color = index < numCircles ? '#28a745' : 'gray';
    //     return `<span class="certification-circle" style="background-color: ${color};"></span>`;
    // }).join('');

    // const circles = Array.from({ length: 3 }, (_, index) => {
    //     let color;
    //     if (numCircles === 4) {
    //         if (index < 1) {
    //             color = '#28a745'; // Verde
    //         } else {
    //             color = 'red'; // Rojo
    //         }
    //     } else {
    //         color = index < numCircles ? '#28a745' : 'gray'; // Verde o gris
    //     }
    //     return `<span class="certification-circle" style="background-color: ${color};"></span>`;
    // }).join('');


    // const $kpi = $(
    //     `<span class="kpi-option">
    //         <span class="kpi-text">${kpi.text}</span>
    //         <span class="circles-container" 
    //               data-bs-toggle="tooltip" 
    //               data-bs-placement="top" 
    //               data-bs-custom-class="custom-tooltip"
    //               data-bs-html="true"
    //               data-bs-title="${tooltipContent.replace(/"/g, '&quot;')}">
    //             ${circles}
    //         </span>
    //     </span>`
    // );

    // Inicializar el tooltip
    // setTimeout(() => {
    //     const container = $kpi.find('.circles-container')[0];
    //     if (container) {
    //         const tooltip = new bootstrap.Tooltip(container, {
    //             template: `
    //                 <div class="tooltip custom-tooltip" role="tooltip">
    //                     <div class="tooltip-arrow"></div>
    //                     <div class="tooltip-inner"></div>
    //                 </div>
    //             `,
    //             html: true,
    //             sanitize: false,
    //             placement: 'top',
    //             offset: [0, 10],
    //             trigger: 'manual',
    //             popperConfig: {
    //                 modifiers: [
    //                     {
    //                         name: 'computeStyles',
    //                         options: {
    //                             adaptive: false
    //                         }
    //                     },
    //                     {
    //                         name: 'preventOverflow',
    //                         options: {
    //                             altAxis: false,
    //                             tether: false,
    //                             rootBoundary: 'document'
    //                         }
    //                     }
    //                 ]
    //             }
    //         });

    //         // Mostrar tooltip al hacer hover
    //         $(container).on('mouseenter', function () {
    //             // Limpiar otros tooltips antes de mostrar el nuevo
    //             if (window.activeTooltip && window.activeTooltip !== container) {
    //                 const oldTooltip = bootstrap.Tooltip.getInstance(window.activeTooltip);
    //                 if (oldTooltip) {
    //                     oldTooltip.hide();
    //                 }
    //             }
    //             clearOtherTooltips(container);
    //             tooltip.show();
    //             window.activeTooltip = container;
    //         });

    //         // Manejar el cierre del tooltip
    //         $(container).on('mouseleave', function () {
    //             setTimeout(() => {
    //                 const tooltipElement = $('.tooltip')[0];
    //                 if (tooltipElement && !tooltipElement.matches(':hover')) {
    //                     tooltip.hide();
    //                     window.activeTooltip = null;
    //                 }
    //             }, 100);
    //         });

    //         // Agregar event listener para el botón más información
    //         $(container).on('shown.bs.tooltip', function () {
    //             $('.more-info-btn').on('click', function (e) {
    //                 e.preventDefault();
    //                 e.stopPropagation();
    //                 const kpiId = $(this).data('kpi-id');
    //                 tooltip.hide();
    //                 window.activeTooltip = null;
    //                 showMoreInfo(kpiId);
    //             });

    //             // Mantener el tooltip abierto cuando el mouse está sobre él
    //             $('.tooltip').on('mouseenter', function () {
    //                 this.tooltipKeepOpen = true;
    //             }).on('mouseleave', function () {
    //                 this.tooltipKeepOpen = false;
    //                 if (!container.matches(':hover')) {
    //                     tooltip.hide();
    //                     window.activeTooltip = null;
    //                 }
    //             });
    //         });
    //     }
    // }, 0);

    // return $kpi;
// }

// Agregar esta función al inicio del archivo, después de los estilos
function createModal() {
    return new Promise((resolve) => {
        // Remover modal existente si hay uno
        const existingModal = document.getElementById('moreInfoModal');
        if (existingModal) {
            existingModal.remove();
        }

        // Crear el nuevo modal
        const modalHTML = `
            <div class="modal fade" id="moreInfoModal" tabindex="-1" aria-labelledby="moreInfoModalLabel" aria-hidden="true">
                <div class="modal-dialog modal-dialog-centered">
                    <div class="modal-content">
                    </div>
                </div>
            </div>
        `;

        // Agregar el modal al body
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        resolve(document.getElementById('moreInfoModal'));
    });
}

// document.addEventListener('DOMContentLoaded', function () {
//     // Crear el modal
//     createModal();

//     // Inicializar Select2 en el selector de KPI
//     $('#kpi-select').select2({
//         templateResult: formatKPIOption,
//         templateSelection: (kpi) => formatKPIOption(kpi, { selected: true }),
//         width: '100%',
//         dropdownAutoWidth: true,
//         escapeMarkup: function (markup) {
//             return markup;
//         }
//     });

//     // Limpiar tooltips al hacer scroll en el dropdown
//     $('.select2-results__options').on('scroll', function () {
//         clearOtherTooltips();
//         if (window.activeTooltip) {
//             const tooltip = bootstrap.Tooltip.getInstance(window.activeTooltip);
//             if (tooltip) {
//                 tooltip.hide();
//                 window.activeTooltip = null;
//             }
//         }
//     });

//     // Limpiar tooltips al cerrar el dropdown
//     $('#kpi-select').on('select2:close', function () {
//         clearOtherTooltips();
//         window.activeTooltip = null;
//     });

//     updateKPIList();

//     // Asegurarse de que el selector de KPI esté visible
//     const kpiSelect = document.getElementById('kpi-select');
//     if (kpiSelect) {
//         kpiSelect.style.display = '';
//     }
// });

// Modificar la función showMoreInfo
window.showMoreInfo = async function (kpiId) {
    try {
        // Asegurarnos de que el modal existe
        let modalElement = document.getElementById('kpiInfoModal');
        if (!modalElement) {
            modalElement = await createModal();
        }

        // Ocultar todos los tooltips
        $('.tooltip').remove();

        // Obtener la información del KPI
        const kpiInfo = kpiData.find(kpi => kpi.id_kpi === kpiId);
        if (!kpiInfo) {
            console.error('KPI no encontrado:', kpiId);
            return;
        }

        // Actualizar el contenido del modal
        const modalContent = `
            <div class="modal-header">
                <h5 class="modal-title" id="moreInfoModalLabel">Información Detallada del KPI</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
            </div>
            <div class="modal-body">
                <div class="kpi-info">
                    <div class="info-section">
                        <h6 class="info-title">Identificación</h6>
                        <p><strong>ID:</strong> ${kpiInfo.id_kpi}</p>
                        <p><strong>Nombre:</strong> ${kpiInfo.id_kpi_visualizacion || kpiInfo.id_kpi}</p>
                    </div>
                    <div class="info-section">
                        <h6 class="info-title">Clasificación</h6>
                        <p><strong>Proceso:</strong> ${kpiInfo.proceso || 'No definido'}</p>
                        <p><strong>Sub Proceso:</strong> ${kpiInfo.sub_proceso || 'No definido'}</p>
                        <p><strong>Item:</strong> ${kpiInfo.item || 'No definido'}</p>
                        <p><strong>Sub Item:</strong> ${kpiInfo.sub_item || 'No definido'}</p>
                    </div>
                    <div class="info-section">
                        <h6 class="info-title">Detalles Técnicos</h6>
                        <p><strong>Descripción:</strong> ${kpiInfo.descripcion || 'No definido'}</p>
                        <p><strong>Fórmula:</strong> ${kpiInfo.formula || 'No definido'}</p>
                        <p><strong>Unidad de Medida:</strong> ${kpiInfo.unidad_medida || 'No definido'}</p>
                        <p><strong>Frecuencia:</strong> ${kpiInfo.frecuencia || 'No definido'}</p>
                    </div>
                    <div class="info-section">
                        <h6 class="info-title">Certificación</h6>
                        <p><strong>Nivel de Certificación:</strong> ${kpiInfo.certificacion_final || 0}/4</p>
                        <p><strong>Comentario:</strong> ${kpiInfo.comentario_certificacion || 'Sin comentarios'}</p>
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cerrar</button>
            </div>
        `;

        modalElement.querySelector('.modal-content').innerHTML = modalContent;

        // Mostrar el modal
        const modal = new bootstrap.Modal(modalElement);
        modal.show();

    } catch (error) {
        console.error('Error al mostrar el modal:', error);
    }
};

// Modificar la función removeOriginalSelects para mantener el selector de KPI
function removeOriginalSelects() {
    // No eliminar el selector de KPI, solo los demás selectores de Select2
    const select2Elements = document.querySelectorAll('.select2-container:not([aria-labelledby="select2-kpi-select-container"])');
    select2Elements.forEach(el => {
        el.remove();
    });

    // Asegurarse de que el selector de KPI esté visible
    const kpiSelect = document.getElementById('kpi-select');
    if (kpiSelect) {
        kpiSelect.style.display = '';
        return kpiSelect;
    }
    return null;
}

// Reemplazar la función existente con esta versión modificada
window.removeOriginalSelects = removeOriginalSelects; 
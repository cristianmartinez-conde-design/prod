// Asegurarse de que activeTooltip esté disponible globalmente
// if (typeof window.activeTooltip === 'undefined') {
    // window.activeTooltip = null;
// }

// Función para limpiar todos los tooltips excepto el activo
// function clearOtherTooltips(currentContainer) {
//     $('.tooltip').each(function () {
//         const tooltipElement = $(this);
//         if (!currentContainer || !currentContainer.contains(tooltipElement[0])) {
//             tooltipElement.remove();
//         }
//     });
// }

// Función para formatear las opciones de KPI con tooltips en todo el elemento
// function formatKPIOption(kpi) {
//     if (!kpi.id) {
//         return kpi.text;
//     }

//     // Obtener el KPI completo para acceder a certificacion_final y comentario_certificacion
//     const kpiDataItem = window.kpiData ? window.kpiData.find(item => item.id_kpi === kpi.id) : null;

//     // Determinar el número de círculos verdes
//     const numCircles = kpiDataItem ? kpiDataItem.certificacion_final : 0;

//     // Crear el contenido del tooltip
//     const tooltipContent = kpiDataItem ?
//         `<div class='tooltip-content'>
//             <div class='tooltip-text'>${kpiDataItem.comentario_certificacion || 'Sin información de certificación'}</div>
//             <div class='tooltip-button'>
//                 <button class='btn btn-sm btn-primary more-info-btn' type='button' data-kpi-id="${kpiDataItem.id_kpi}">
//                     Más información
//                 </button>
//             </div>
//         </div>` : '';

//     // Crear los círculos 

//     const circles = Array.from({ length: 3 }, (_, index) => {
//         let color;
//         if (numCircles === 4) {
//             if (index < 2) {
//                 color = '#28a745'; // Verde
//             } else {
//                 color = 'red'; // Rojo
//             }
//         } else {
//             color = index < numCircles ? '#28a745' : 'gray'; // Verde o gris
//         }
//         return `<span class="certification-circle" style="background-color: ${color};"></span>`;
//     }).join('');

//     const $kpi = $(
//         `<span class="kpi-option">
//             <span class="kpi-text">${kpi.text}</span>
//             <span class="circles-container">
//                 ${circles}
//             </span>
//         </span>`
//     );

//     // Aplicar atributos de tooltip a todo el elemento
//     $kpi.attr('data-bs-toggle', 'tooltip');
//     $kpi.attr('data-bs-placement', 'top');
//     $kpi.attr('data-bs-custom-class', 'custom-tooltip');
//     $kpi.attr('data-bs-html', 'true');
//     $kpi.attr('data-bs-title', tooltipContent);

//     // Inicializar el tooltip
//     setTimeout(() => {
//         const tooltip = new bootstrap.Tooltip($kpi[0], {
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

//         // Mostrar tooltip al hacer hover en todo el elemento
//         $kpi.on('mouseenter', function () {
//             // Limpiar otros tooltips antes de mostrar el nuevo
//             if (window.activeTooltip && window.activeTooltip !== this) {
//                 const oldTooltip = bootstrap.Tooltip.getInstance(window.activeTooltip);
//                 if (oldTooltip) {
//                     oldTooltip.hide();
//                 }
//             }
//             clearOtherTooltips(this);
//             tooltip.show();
//             window.activeTooltip = this;
//         });

//         // Manejar el cierre del tooltip
//         $kpi.on('mouseleave', function () {
//             setTimeout(() => {
//                 const tooltipElement = $('.tooltip')[0];
//                 if (tooltipElement && !tooltipElement.matches(':hover')) {
//                     tooltip.hide();
//                     window.activeTooltip = null;
//                 }
//             }, 100);
//         });

//         // Agregar event listener para el botón más información
//         $kpi.on('shown.bs.tooltip', function () {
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
//                 if (!$kpi[0].matches(':hover')) {
//                     tooltip.hide();
//                     window.activeTooltip = null;
//                 }
//             });
//         });
//     }, 0);

//     return $kpi;
// }

// Función para mostrar más información del KPI
//function showMoreInfo(kpiId) {
//    try {
//        // Obtener la información del KPI
//        const kpiInfo = window.kpiData ? window.kpiData.find(kpi => kpi.id_kpi === kpiId) : null;
//        if (!kpiInfo) {
//            console.error('KPI no encontrado:', kpiId);
//            return;
//        }
//
//        // Buscar o crear el modal
//        let modalElement = document.getElementById('kpiInfoModal');
//        if (!modalElement) {
//            const modalHTML = `
//                <div class="modal fade" id="kpiInfoModal" tabindex="-1" aria-labelledby="kpiInfoModalLabel" aria-hidden="true">
//                    <div class="modal-dialog modal-lg">
//                        <div class="modal-content">
//                        </div>
//                    </div>
//                </div>
//            `;
//            document.body.insertAdjacentHTML('beforeend', modalHTML);
//            modalElement = document.getElementById('kpiInfoModal');
//        }
//
//        // Actualizar el contenido del modal - usando exactamente la misma estructura que en kpi_selector.js
//        const modalContent = `
//            <div class="modal-header">
//                <h5 class="modal-title" id="kpiInfoModalLabel">Información Detallada del KPI</h5>
//                <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
//            </div>
//            <div class="modal-body">
//                <div class="kpi-info">
//                    <div class="info-section">
//                        <h6 class="info-title">Identificación</h6>
//                        <p><strong>ID:</strong> ${kpiInfo.id_kpi}</p>
//                        <p><strong>Nombre:</strong> ${kpiInfo.id_kpi_visualizacion || kpiInfo.id_kpi}</p>
//                    </div>
//                    <div class="info-section">
//                        <h6 class="info-title">Clasificación</h6>
//                        <p><strong>Proceso:</strong> ${kpiInfo.proceso || 'No definido'}</p>
//                        <p><strong>Sub Proceso:</strong> ${kpiInfo.sub_proceso || 'No definido'}</p>
//                        <p><strong>Item:</strong> ${kpiInfo.item || 'No definido'}</p>
//                        <p><strong>Sub Item:</strong> ${kpiInfo.sub_item || 'No definido'}</p>
//                    </div>
//                    <div class="info-section">
//                        <h6 class="info-title">Detalles Técnicos</h6>
//                        <p><strong>Descripción:</strong> ${kpiInfo.descripcion || 'No definido'}</p>
//                        <p><strong>Fórmula:</strong> ${kpiInfo.formula || 'No definido'}</p>
//                        <p><strong>Unidad de Medida:</strong> ${kpiInfo.unidad_medida || 'No definido'}</p>
//                        <p><strong>Frecuencia:</strong> ${kpiInfo.frecuencia || 'No definido'}</p>
//                    </div>
//                    <div class="info-section">
//                        <h6 class="info-title">Certificación</h6>
//                        <p><strong>Nivel de Certificación:</strong> ${kpiInfo.certificacion_final || 0}/4</p>
//                        <p><strong>Comentario:</strong> ${kpiInfo.comentario_certificacion || 'Sin comentarios'}</p>
//                    </div>
//                </div>
//            </div>
//            <div class="modal-footer">
//                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cerrar</button>
//            </div>
//        `;
//
//        modalElement.querySelector('.modal-content').innerHTML = modalContent;
//
//        // Mostrar el modal
//        const modal = new bootstrap.Modal(modalElement);
//        modal.show();
//
//    } catch (error) {
//        console.error('Error al mostrar el modal:', error);
//    }
//}

// Agregar estilos necesarios para los tooltips y círculos de certificación
// document.addEventListener('DOMContentLoaded', function () {
    // // Verificar si los estilos ya existen
    // if (!document.getElementById('value-trees-tooltip-styles')) {
        // const styleSheet = document.createElement("style");
        // styleSheet.id = 'value-trees-tooltip-styles';
        // styleSheet.textContent = `
            // .tooltip.custom-tooltip {
                // opacity: 1;
                // pointer-events: auto !important;
                // position: absolute;
                // width: 300px !important;
                // z-index: 9999;
            // }

            // .tooltip.custom-tooltip .tooltip-inner {
                // background: white;
                // border: 1px solid #e2e8f0;
                // padding: 12px;
                // width: 300px;
                // max-width: 300px;
                // min-width: 300px;
                // text-align: left;
                // font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
                // color: #1a202c;
                // box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
            // }

            // .tooltip-content {
                // display: flex;
                // flex-direction: column;
                // gap: 8px;
                // width: 100%;
            // }

            // .tooltip-text {
                // font-size: 0.8125rem;
                // line-height: 1.4;
                // color: #1a202c;
                // margin-bottom: 8px;
                // width: 100%;
            // }

            // .tooltip-button {
                // text-align: center;
                // margin-top: 8px;
            // }

            // .tooltip-button .btn {
                // font-size: 0.75rem;
                // padding: 6px 12px;
                // transition: all 0.2s ease;
                // background-color: #4a5568;
                // color: white;
                // border: none;
                // width: auto;
                // display: inline-block;
            // }

            // .tooltip-button .btn:hover {
                // transform: translateY(-1px);
                // background-color: #2d3748;
            // }

            // .kpi-option {
                // display: flex;
                // justify-content: space-between;
                // align-items: center;
                // width: 100%;
                // padding-right: 8px;
                // cursor: pointer;
            // }

            // .circles-container {
                // display: flex;
                // gap: 3px;
                // align-items: center;
                // margin-left: 12px;
                // padding: 2px;
            // }

            // .certification-circle {
                // display: inline-block;
                // width: 8px;
                // height: 8px;
                // border-radius: 50%;
                // margin-left: 2px;
                // transition: transform 0.2s ease;
            // }

            // .kpi-option:hover .certification-circle {
                // transform: scale(1.2);
            // }

            // .tooltip.custom-tooltip .tooltip-arrow::before {
                // border-top-color: white;
            // }

            // .tooltip.custom-tooltip .tooltip-arrow::after {
                // content: '';
                // position: absolute;
                // border-width: 5px;
                // border-style: solid;
                // border-color: transparent;
                // border-top-color: white;
            // }
        // `;
        // document.head.appendChild(styleSheet);
    // }

    // // Inicializar Select2 con el formato personalizado para todos los selectores
    // $('.kpi-select, #source-node-select, #target-node-select').select2({
        // templateResult: formatKPIOption,
        // templateSelection: formatKPIOption,
        // escapeMarkup: function (markup) {
            // return markup;
        // },
        // width: '100%'
    // });

    // // Limpiar tooltips al hacer scroll en el dropdown
    // $('.select2-results__options').on('scroll', function () {
        // clearOtherTooltips();
        // if (window.activeTooltip) {
            // const tooltip = bootstrap.Tooltip.getInstance(window.activeTooltip);
            // if (tooltip) {
                // tooltip.hide();
                // window.activeTooltip = null;
            // }
        // }
    // });

    // // Limpiar tooltips al cerrar el dropdown
    // $('.kpi-select, #source-node-select, #target-node-select').on('select2:close', function () {
        // clearOtherTooltips();
        // window.activeTooltip = null;
    // });

    // // Aplicar tooltips a los elementos KPI existentes en la página
    // setTimeout(() => {
        // // Aplicar tooltips a todos los elementos .kpi-option que ya existen en el DOM
        // $('.kpi-option').each(function () {
            // const $element = $(this);
            // const kpiId = $element.data('value');

            // if (!kpiId) return;

            // const kpiInfo = window.kpiData ? window.kpiData.find(kpi => kpi.id_kpi === kpiId) : null;
            // if (!kpiInfo) return;

            // // Crear el contenido del tooltip
            // const tooltipContent = `
                // <div class='tooltip-content'>
                    // <div class='tooltip-text'>${kpiInfo.comentario_certificacion || 'Sin información de certificación'}</div>
                    // <div class='tooltip-button'>
                        // <button class='btn btn-sm btn-primary more-info-btn' type='button' data-kpi-id="${kpiInfo.id_kpi}">
                            // Más información
                        // </button>
                    // </div>
                // </div>`;

            // // Aplicar atributos para el tooltip
            // $element.attr('data-bs-toggle', 'tooltip');
            // $element.attr('data-bs-placement', 'top');
            // $element.attr('data-bs-custom-class', 'custom-tooltip');
            // $element.attr('data-bs-html', 'true');
            // $element.attr('data-bs-title', tooltipContent);
            // $element.data('tooltip-initialized', true);

            // // Inicializar el tooltip
            // const tooltip = new bootstrap.Tooltip($element[0], {
                // template: `
                    // <div class="tooltip custom-tooltip" role="tooltip">
                        // <div class="tooltip-arrow"></div>
                        // <div class="tooltip-inner"></div>
                    // </div>
                // `,
                // html: true,
                // sanitize: false,
                // placement: 'top',
                // offset: [0, 10],
                // trigger: 'manual'
            // });

            // // Mostrar tooltip al hacer hover
            // $element.on('mouseenter', function () {
                // if (window.activeTooltip && window.activeTooltip !== this) {
                    // const oldTooltip = bootstrap.Tooltip.getInstance(window.activeTooltip);
                    // if (oldTooltip) oldTooltip.hide();
                // }
                // clearOtherTooltips(this);
                // tooltip.show();
                // window.activeTooltip = this;
            // });

            // // Manejar el cierre del tooltip
            // $element.on('mouseleave', function () {
                // setTimeout(() => {
                    // const tooltipElement = $('.tooltip')[0];
                    // if (tooltipElement && !tooltipElement.matches(':hover')) {
                        // tooltip.hide();
                        // window.activeTooltip = null;
                    // }
                // }, 100);
            // });

            // // Agregar event listener para el botón más información
            // $element.on('shown.bs.tooltip', function () {
                // $('.more-info-btn').on('click', function (e) {
                    // e.preventDefault();
                    // e.stopPropagation();
                    // const kpiId = $(this).data('kpi-id');
                    // tooltip.hide();
                    // window.activeTooltip = null;
                    // showMoreInfo(kpiId);
                // });

                // // Mantener el tooltip abierto cuando el mouse está sobre él
                // $('.tooltip').on('mouseenter', function () {
                    // this.tooltipKeepOpen = true;
                // }).on('mouseleave', function () {
                    // this.tooltipKeepOpen = false;
                    // if (!$element[0].matches(':hover')) {
                        // tooltip.hide();
                        // window.activeTooltip = null;
                    // }
                // });
            // });
        // });
    // }, 1000); // Esperar un segundo para asegurarse de que los elementos estén en el DOM

    // // Observador de mutaciones para aplicar tooltips a nuevos elementos
    // const observer = new MutationObserver(function (mutations) {
        // mutations.forEach(function (mutation) {
            // if (mutation.addedNodes.length) {
                // mutation.addedNodes.forEach(function (node) {
                    // if (node.nodeType === 1) { // Solo nodos de elemento
                        // const $newKpiOptions = $(node).find('.kpi-option');
                        // if ($newKpiOptions.length) {
                            // $newKpiOptions.each(function () {
                                // const $element = $(this);
                                // if (!$element.data('tooltip-initialized')) {
                                    // const kpiId = $element.data('value');
                                    // if (!kpiId) return;

                                    // const kpiInfo = window.kpiData ? window.kpiData.find(kpi => kpi.id_kpi === kpiId) : null;
                                    // if (!kpiInfo) return;

                                    // // Crear el contenido del tooltip
                                    // const tooltipContent = `
                                        // <div class='tooltip-content'>
                                            // <div class='tooltip-text'>${kpiInfo.comentario_certificacion || 'Sin información de certificación'}</div>
                                            // <div class='tooltip-button'>
                                                // <button class='btn btn-sm btn-primary more-info-btn' type='button' data-kpi-id="${kpiInfo.id_kpi}">
                                                    // Más información
                                                // </button>
                                            // </div>
                                        // </div>`;

                                    // // Aplicar atributos para el tooltip
                                    // $element.attr('data-bs-toggle', 'tooltip');
                                    // $element.attr('data-bs-placement', 'top');
                                    // $element.attr('data-bs-custom-class', 'custom-tooltip');
                                    // $element.attr('data-bs-html', 'true');
                                    // $element.attr('data-bs-title', tooltipContent);
                                    // $element.data('tooltip-initialized', true);

                                    // // Inicializar el tooltip
                                    // const tooltip = new bootstrap.Tooltip($element[0], {
                                        // template: `
                                            // <div class="tooltip custom-tooltip" role="tooltip">
                                                // <div class="tooltip-arrow"></div>
                                                // <div class="tooltip-inner"></div>
                                            // </div>
                                        // `,
                                        // html: true,
                                        // sanitize: false,
                                        // placement: 'top',
                                        // offset: [0, 10],
                                        // trigger: 'manual'
                                    // });

                                    // // Mostrar tooltip al hacer hover
                                    // $element.on('mouseenter', function () {
                                        // if (window.activeTooltip && window.activeTooltip !== this) {
                                            // const oldTooltip = bootstrap.Tooltip.getInstance(window.activeTooltip);
                                            // if (oldTooltip) oldTooltip.hide();
                                        // }
                                        // clearOtherTooltips(this);
                                        // tooltip.show();
                                        // window.activeTooltip = this;
                                    // });

                                    // // Manejar el cierre del tooltip
                                    // $element.on('mouseleave', function () {
                                        // setTimeout(() => {
                                            // const tooltipElement = $('.tooltip')[0];
                                            // if (tooltipElement && !tooltipElement.matches(':hover')) {
                                                // tooltip.hide();
                                                // window.activeTooltip = null;
                                            // }
                                        // }, 100);
                                    // });

                                    // // Agregar event listener para el botón más información
                                    // $element.on('shown.bs.tooltip', function () {
                                        // $('.more-info-btn').on('click', function (e) {
                                            // e.preventDefault();
                                            // e.stopPropagation();
                                            // const kpiId = $(this).data('kpi-id');
                                            // tooltip.hide();
                                            // window.activeTooltip = null;
                                            // showMoreInfo(kpiId);
                                        // });

                                        // // Mantener el tooltip abierto cuando el mouse está sobre él
                                        // $('.tooltip').on('mouseenter', function () {
                                            // this.tooltipKeepOpen = true;
                                        // }).on('mouseleave', function () {
                                            // this.tooltipKeepOpen = false;
                                            // if (!$element[0].matches(':hover')) {
                                                // tooltip.hide();
                                                // window.activeTooltip = null;
                                            // }
                                        // });
                                    // });
                                // }
                            // });
                        // }
                    // }
                // });
            // }
        // });
    // });

    // // Configurar el observador para observar todo el documento
    // observer.observe(document.body, {
        // childList: true,
        // subtree: true
    // });
// }); 
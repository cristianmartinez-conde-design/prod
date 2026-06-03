App.Components.PivotTableKPISelector = class extends App.Components.KPISelector {
    constructor(options = {}) {
        console.log('PivotTableKPISelector - Iniciando constructor');
        // Llamar al constructor padre con la opción de selección múltiple activada
        super({
            ...options,
            isMultiple: true
        });
    }

    initializeSelect2() {
        console.log('PivotTableKPISelector - Inicializando Select2');
        // Personalizar las opciones de Select2 para la tabla dinámica
        $(this.kpiSelect).select2({
            placeholder: 'Seleccionar KPIs',
            allowClear: true,
            width: '100%',
            multiple: true,
            templateResult: this.formatKPIOption.bind(this),
            templateSelection: this.formatKPIOption.bind(this),
            escapeMarkup: function (markup) {
                return markup;
            }
        }).on('select2:open', () => {
            // Ajustar el estilo del dropdown cuando se abre
            $('.select2-results__options').css({
                'max-height': '300px',
                'font-size': '0.875rem'
            });
        });

        // Ajustar el estilo del contenedor de selección
        $(this.kpiSelect).next('.select2-container').css({
            'font-size': '0.875rem'
        });

        // Agregar estilos personalizados
        const style = document.createElement('style');
        style.textContent = `
            .select2-container--default .select2-selection--multiple {
                min-height: 36px !important;
                height: auto;
                padding: 2px 6px;
            }
            .select2-container--default .select2-selection--multiple .select2-selection__choice {
                padding: 2px 6px;
                margin: 2px 4px 2px 0;
                font-size: 0.875rem;
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
            }
            .select2-container--default .select2-results__option {
                padding: 4px 8px;
                min-height: 32px;
                display: flex;
                align-items: center;
            }
            .select2-container--default .select2-selection--multiple .select2-selection__rendered {
                display: flex;
                flex-wrap: wrap;
                align-items: center;
                gap: 2px;
                padding: 0;
            }
            .certification-circle-tooltip {
                position: relative;
                display: inline-flex;
                align-items: center;
            }
            .certification-circle-tooltip:hover::after {
                content: attr(data-tooltip);
                position: absolute;
                bottom: 100%;
                left: 50%;
                transform: translateX(-50%);
                padding: 4px 8px;
                background-color: rgba(0, 0, 0, 0.8);
                color: white;
                font-size: 0.75rem;
                border-radius: 4px;
                white-space: nowrap;
                z-index: 1000;
                margin-bottom: 4px;
            }
        `;
        document.head.appendChild(style);
    }

    formatKPIOption(kpi) {
        if (!kpi.id) {
            return kpi.text;
        }

        // Obtener el KPI completo para acceder a certificacion_final y comentario
        const kpiDataItem = kpiData.find(item => item.id_kpi === kpi.id);
        if (!kpiDataItem) return kpi.text;

        // Determinar el número de círculos verdes (certificación)
        const numCircles = kpiDataItem.certificacion_final || 0;
        const tooltipText = kpiDataItem.comentario_certificacion || 'Sin información de certificación';

        // Crear los círculos con sus respectivos colores
        const circles = Array.from({ length: 3 }, (_, index) => {
            let color;
            if (numCircles === 4) {
                if (index < 2) {
                    color = '#28a745'; // Verde
                } else {
                    color = 'red'; // Rojo
                }
            } else {
                color = index < numCircles ? '#28a745' : 'gray'; // Verde o gris
            }
            return `<span class="certification-circle" style="background-color: ${color};"></span>`;
        }).join('');

        // Retornar el elemento formateado
        return `<span class="kpi-option" style="display: flex; justify-content: space-between; align-items: center; width: 100%; gap: 8px;">
                    <span class="kpi-text" style="flex: 1; overflow: hidden; text-overflow: ellipsis;">${kpiDataItem.id_kpi_visualizacion || kpi.text}</span>
                    <span class="certification-circle-tooltip" data-tooltip="${tooltipText}" style="display: inline-flex; gap: 2px; padding: 2px;">
                        ${circles}
                    </span>
                </span>`;
    }

    updateKPIOptions(kpis, selectedValues = []) {
        super.updateKPIOptions(kpis, selectedValues);
    }
}; 
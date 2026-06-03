class KPISelector {
    constructor(elementId, options = {}) {
        this.elementId = elementId;
        this.element = document.getElementById(elementId);
        if (!this.element) {
            console.error(`Elemento con ID ${elementId} no encontrado`);
            return;
        }

        // Registrar esta instancia
        KPISelector.instances[elementId] = this;

        this.options = {
            placeholder: options.placeholder || 'Seleccione un KPI',
            onChange: options.onChange || function () { }
        };

        // Asegurarse de que kpiData esté disponible
        this.kpiData = window.kpiData || [];
        if (!this.kpiData.length) {
            console.warn('No se encontraron datos de KPI');
        }

        this.selectedKPI = null;
        this.init();
    }

    init() {
        // Crear el contenedor del selector
        this.container = document.createElement('div');
        this.container.className = 'kpi-selector';

        // Crear el elemento seleccionado
        this.selectedElement = document.createElement('div');
        this.selectedElement.className = 'selected-kpi';
        this.selectedElement.innerHTML = `
            <span class="selected-kpi-name">${this.options.placeholder}</span>
            <i class="fas fa-chevron-down"></i>
        `;

        // Crear el dropdown
        this.dropdown = document.createElement('div');
        this.dropdown.className = 'kpi-dropdown';

        // Crear la barra de búsqueda
        this.searchContainer = document.createElement('div');
        this.searchContainer.className = 'kpi-search';
        this.searchInput = document.createElement('input');
        this.searchInput.type = 'text';
        this.searchInput.placeholder = 'Buscar KPI...';
        this.searchContainer.appendChild(this.searchInput);

        // Crear la lista de KPIs
        this.kpiList = document.createElement('div');
        this.kpiList.className = 'kpi-list';

        // Ensamblar el dropdown
        this.dropdown.appendChild(this.searchContainer);
        this.dropdown.appendChild(this.kpiList);

        // Ensamblar el selector
        this.container.appendChild(this.selectedElement);
        this.container.appendChild(this.dropdown);

        // Reemplazar el select original
        this.element.parentNode.insertBefore(this.container, this.element);
        this.element.style.display = 'none';

        // Llenar la lista de KPIs
        this.populateKPIList();

        // Agregar event listeners
        this.addEventListeners();

        // Si hay un valor seleccionado por defecto, mostrarlo
        if (this.element.value) {
            const selectedOption = Array.from(this.element.options).find(option => option.value === this.element.value);
            if (selectedOption) {
                const kpiInfo = this.kpiData.find(kpi => kpi.id_kpi === selectedOption.value);
                const kpiName = kpiInfo ? kpiInfo.id_kpi_visualizacion : selectedOption.textContent;
                this.selectKPI(selectedOption.value, kpiName, false);
            }
        }
    }

    populateKPIList() {
        // Limpiar la lista
        this.kpiList.innerHTML = '';

        // Obtener las opciones del select original
        const options = Array.from(this.element.options);

        // Crear un elemento para cada opción
        options.forEach(option => {
            if (!option.value) {
                // Para la opción vacía, crear un elemento especial
                const emptyOption = document.createElement('div');
                emptyOption.className = 'kpi-option empty-option';
                emptyOption.innerHTML = `<span class="kpi-name">${option.textContent}</span>`;
                emptyOption.addEventListener('click', () => {
                    this.selectKPI('', option.textContent);
                });
                this.kpiList.appendChild(emptyOption);
                return;
            }

            const kpiOption = document.createElement('div');
            kpiOption.className = 'kpi-option';
            kpiOption.dataset.value = option.value;

            // Buscar información del KPI
            const kpiInfo = this.kpiData.find(kpi => kpi.id_kpi === option.value || kpi.id_kpi_visualizacion === option.value);
            const kpiName = kpiInfo ? kpiInfo.id_kpi_visualizacion : option.textContent;
            const certLevel = kpiInfo ? (kpiInfo.certificacion_final) || 0 : 0;

            // Crear los círculos con la lógica de color según 'certificacion_final'
            const circles = Array.from({ length: 3 }, (_, index) => {
                let color;
                if (certLevel === 4) {
                    // Si el nivel de certificación es 4, los primeros dos círculos son verdes, el tercero rojo
                    color = index < 2 ? '#28a745' : 'red';  // Verde para los primeros dos, Rojo para el último
                } else {
                    // Si el nivel de certificación es menor a 4, asignar verde hasta el nivel 'certLevel', y gris después
                    color = index < certLevel ? '#28a745' : 'gray';  // Verde si está dentro del nivel, gris si no
                }
                return `<span class="certification-circle" style="background-color: ${color};"></span>`;
            }).join('');

            // Crear el contenido del tooltip
            const tooltipContent = kpiInfo ?
                `<div class='tooltip-content'>
                    <div class='tooltip-text'>${kpiInfo.comentario_certificacion || 'Sin información de certificación'}</div>
                    <div class='tooltip-button'>
                        <button class='btn btn-sm btn-primary more-info-btn' type='button' data-kpi-id="${kpiInfo.id_kpi}">
                            Más información
                        </button>
                    </div>
                </div>` : '';

            // Agregar atributos para el tooltip a todo el elemento KPI
            kpiOption.setAttribute('data-bs-toggle', 'tooltip');
            kpiOption.setAttribute('data-bs-placement', 'top');
            kpiOption.setAttribute('data-bs-custom-class', 'custom-tooltip');
            kpiOption.setAttribute('data-bs-html', 'true');
            kpiOption.setAttribute('data-bs-title', tooltipContent);

            kpiOption.innerHTML = `
                <span class="kpi-name">${kpiName}</span>
                <div class="circles-container">
                    ${circles}
                </div>
            `;

            // Agregar event listener para el clic
            kpiOption.addEventListener('click', () => {
                this.selectKPI(option.value, kpiName);
            });

            this.kpiList.appendChild(kpiOption);

            // Inicializar el tooltip para este elemento
            this.initTooltip(kpiOption, kpiInfo);
        });
    }


    initTooltip(element, kpiInfo) {
        if (!kpiInfo) return;

        setTimeout(() => {
            const tooltip = new bootstrap.Tooltip(element, {
                template: `
                    <div class="tooltip custom-tooltip" role="tooltip">
                        <div class="tooltip-arrow"></div>
                        <div class="tooltip-inner"></div>
                    </div>
                `,
                html: true,
                sanitize: false,
                placement: 'top',
                offset: [0, 10],
                trigger: 'manual',
                popperConfig: {
                    modifiers: [
                        {
                            name: 'computeStyles',
                            options: {
                                adaptive: false
                            }
                        },
                        {
                            name: 'preventOverflow',
                            options: {
                                altAxis: false,
                                tether: false,
                                rootBoundary: 'document'
                            }
                        }
                    ]
                }
            });

            // Mostrar tooltip al hacer hover en todo el elemento
            $(element).on('mouseenter', function () {
                // Limpiar otros tooltips antes de mostrar el nuevo
                if (window.activeTooltip && window.activeTooltip !== element) {
                    const oldTooltip = bootstrap.Tooltip.getInstance(window.activeTooltip);
                    if (oldTooltip) {
                        oldTooltip.hide();
                    }
                }

                $('.tooltip').each(function () {
                    const tooltipElement = $(this);
                    if (!element || !element.contains(tooltipElement[0])) {
                        tooltipElement.remove();
                    }
                });

                tooltip.show();
                window.activeTooltip = element;
            });

            // Manejar el cierre del tooltip
            $(element).on('mouseleave', function () {
                setTimeout(() => {
                    const tooltipElement = $('.tooltip')[0];
                    if (tooltipElement && !tooltipElement.matches(':hover')) {
                        tooltip.hide();
                        window.activeTooltip = null;
                    }
                }, 100);
            });

            // Agregar event listener para el botón más información
            $(element).on('shown.bs.tooltip', function () {
                $('.more-info-btn').on('click', function (e) {
                    e.preventDefault();
                    e.stopPropagation();
                    const kpiId = $(this).data('kpi-id');
                    tooltip.hide();
                    window.activeTooltip = null;

                    // Llamar a la función showMoreInfo si existe
                    if (typeof window.showMoreInfo === 'function') {
                        window.showMoreInfo(kpiId);
                    } else if (typeof KPISelector.showMoreInfo === 'function') {
                        KPISelector.showMoreInfo(kpiId);
                    }
                });

                // Mantener el tooltip abierto cuando el mouse está sobre él
                $('.tooltip').on('mouseenter', function () {
                    this.tooltipKeepOpen = true;
                }).on('mouseleave', function () {
                    this.tooltipKeepOpen = false;
                    if (!element.matches(':hover')) {
                        tooltip.hide();
                        window.activeTooltip = null;
                    }
                });
            });
        }, 0);
    }

    selectKPI(value, name, triggerChange = true) {
        // Buscar información del KPI para los indicadores
        const kpiInfo = this.kpiData.find(kpi => kpi.id_kpi === value || kpi.id_kpi_visualizacion === value);
        const certLevel = kpiInfo ? (kpiInfo.certificacion_final) || 0 : 0;

        // Crear los indicadores de certificación
        // const dots = certLevel > 0 ? Array.from({ length: 3 }, (_, i) => {
        //     return `<div class="certification-dot ${i < certLevel ? 'active' : ''}" style="display:inline-block;"></div>`;
        // }).join('') : '';

        const circles = Array.from({ length: 3 }, (_, index) => {
            let color;
            if (certLevel === 4) {
                // Si el nivel de certificación es 4, los primeros dos círculos son verdes, el tercero rojo
                color = index < 2 ? '#28a745' : 'red';  // Verde para los primeros dos, Rojo para el último
            } else {
                // Si el nivel de certificación es menor a 4, asignar verde hasta el nivel 'certLevel', y gris después
                color = index < certLevel ? '#28a745' : 'gray';  // Verde si está dentro del nivel, gris si no
            }
            return `<span class="certification-circle" style="background-color: ${color};"></span>`;
        }).join('');


        // Actualizar el elemento seleccionado
        // this.selectedElement.innerHTML = `
        //     <span class="selected-kpi-name">${name}</span>
        //     <div class="selected-indicators">
        //         ${dots}
        //         <i class="fas fa-chevron-down ml-2"></i>
        //     </div>
        // `;

        this.selectedElement.innerHTML = `
        <span class="selected-kpi-name">${name}</span>
        <div class="selected-indicators">
            ${circles}
            <i class="fas fa-chevron-down ml-2"></i>
        </div>
    `;

        // Actualizar el select original
        this.element.value = value;

        // Actualizar el estado interno
        this.selectedKPI = value;

        // Cerrar el dropdown
        this.closeDropdown();

        // Marcar la opción seleccionada
        const options = this.kpiList.querySelectorAll('.kpi-option');
        options.forEach(option => {
            option.classList.remove('selected');
            if (option.dataset.value === value) {
                option.classList.add('selected');
            }
        });

        // Llamar al callback si es necesario
        if (triggerChange) {
            this.options.onChange(value);

            // Disparar evento change en el select original
            const event = new Event('change', { bubbles: true });
            this.element.dispatchEvent(event);
        }
    }

    openDropdown() {
        // Cerrar otros dropdowns abiertos y quitar la clase active
        document.querySelectorAll('.kpi-dropdown.show').forEach(dropdown => {
            if (dropdown !== this.dropdown) {
                dropdown.classList.remove('show');
                // Encontrar el contenedor padre y quitar la clase active
                const parentSelector = dropdown.closest('.kpi-selector');
                if (parentSelector) {
                    parentSelector.classList.remove('active');
                }
            }
        });

        // Agregar la clase active al selector actual
        this.container.classList.add('active');

        // Mostrar el dropdown
        this.dropdown.classList.add('show');
        this.searchInput.focus();

        // Hacer scroll a la opción seleccionada
        if (this.selectedKPI) {
            const selectedOption = this.kpiList.querySelector(`.kpi-option[data-value="${this.selectedKPI}"]`);
            if (selectedOption) {
                selectedOption.scrollIntoView({ block: 'nearest' });
            }
        }
    }

    closeDropdown() {
        this.dropdown.classList.remove('show');
        this.container.classList.remove('active');
        this.searchInput.value = '';
        this.filterKPIs('');
    }

    filterKPIs(query) {
        const options = this.kpiList.querySelectorAll('.kpi-option');
        let visibleCount = 0;

        options.forEach(option => {
            const kpiName = option.querySelector('.kpi-name').textContent.toLowerCase();
            const matches = kpiName.includes(query.toLowerCase());

            option.style.display = matches ? 'flex' : 'none';
            if (matches) visibleCount++;
        });

        // Mostrar mensaje si no hay resultados
        let noResultsMsg = this.kpiList.querySelector('.no-results-message');
        if (visibleCount === 0) {
            if (!noResultsMsg) {
                noResultsMsg = document.createElement('div');
                noResultsMsg.className = 'no-results-message';
                noResultsMsg.textContent = 'No se encontraron KPIs';
                noResultsMsg.style.padding = '10px';
                noResultsMsg.style.textAlign = 'center';
                noResultsMsg.style.color = '#6b7280';
                this.kpiList.appendChild(noResultsMsg);
            }
        } else if (noResultsMsg) {
            noResultsMsg.remove();
        }
    }

    addEventListeners() {
        // Abrir/cerrar dropdown al hacer clic en el elemento seleccionado
        this.selectedElement.addEventListener('click', (e) => {
            e.stopPropagation();

            // Si el dropdown está abierto, cerrarlo
            if (this.dropdown.classList.contains('show')) {
                this.closeDropdown();
            } else {
                // Si hay otros dropdowns abiertos, cerrarlos primero
                document.querySelectorAll('.kpi-dropdown.show').forEach(dropdown => {
                    if (dropdown !== this.dropdown) {
                        const selectorId = dropdown.closest('.kpi-selector').querySelector('select').id;
                        const selectorInstance = KPISelector.instances[selectorId];
                        if (selectorInstance) {
                            selectorInstance.closeDropdown();
                        }
                    }
                });

                // Abrir este dropdown
                this.openDropdown();
            }
        });

        // Filtrar KPIs al escribir en la barra de búsqueda
        this.searchInput.addEventListener('input', () => {
            this.filterKPIs(this.searchInput.value);
        });

        // Evitar que el clic en el input cierre el dropdown
        this.searchInput.addEventListener('click', (e) => {
            e.stopPropagation();
        });

        // Cerrar dropdown al hacer clic fuera del selector
        document.addEventListener('click', (event) => {
            if (!this.container.contains(event.target)) {
                this.closeDropdown();
            }
        });

        // Manejar navegación con teclado
        this.searchInput.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeDropdown();
            } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
                e.preventDefault();

                const visibleOptions = Array.from(this.kpiList.querySelectorAll('.kpi-option'))
                    .filter(option => option.style.display !== 'none');

                if (visibleOptions.length === 0) return;

                const selectedIndex = visibleOptions.findIndex(option => option.classList.contains('selected'));
                let nextIndex;

                if (e.key === 'ArrowDown') {
                    nextIndex = selectedIndex < 0 ? 0 : (selectedIndex + 1) % visibleOptions.length;
                } else {
                    nextIndex = selectedIndex < 0 ? visibleOptions.length - 1 : (selectedIndex - 1 + visibleOptions.length) % visibleOptions.length;
                }

                const nextOption = visibleOptions[nextIndex];
                const value = nextOption.dataset.value;
                const name = nextOption.querySelector('.kpi-name').textContent;

                // Solo actualizar la selección visual, no cerrar el dropdown
                visibleOptions.forEach(option => option.classList.remove('selected'));
                nextOption.classList.add('selected');
                nextOption.scrollIntoView({ block: 'nearest' });

                // Si se presiona Enter, seleccionar la opción
                if (e.key === 'Enter') {
                    this.selectKPI(value, name);
                }
            } else if (e.key === 'Enter') {
                const selectedOption = this.kpiList.querySelector('.kpi-option.selected');
                if (selectedOption) {
                    const value = selectedOption.dataset.value;
                    const name = selectedOption.querySelector('.kpi-name').textContent;
                    this.selectKPI(value, name);
                }
            }
        });
    }

    // Método estático para mostrar información del KPI
    static showMoreInfo(kpiId) {
        try {
            // Obtener la información del KPI
            const kpiInfo = window.kpiData ? window.kpiData.find(kpi => kpi.id_kpi === kpiId) : null;
            if (!kpiInfo) {
                console.error('KPI no encontrado:', kpiId);
                return;
            }

            // Buscar o crear el modal
            let modalElement = document.getElementById('kpiInfoModal');
            if (!modalElement) {
                const modalHTML = `
                    <div class="modal fade" id="kpiInfoModal" tabindex="-1" aria-labelledby="kpiInfoModalLabel" aria-hidden="true">
                        <div class="modal-dialog modal-lg">
                            <div class="modal-content">
                            </div>
                        </div>
                    </div>
                `;
                document.body.insertAdjacentHTML('beforeend', modalHTML);
                modalElement = document.getElementById('kpiInfoModal');
            }

            // Actualizar el contenido del modal
            const modalContent = `
                <div class="modal-header">
                    <h5 class="modal-title" id="kpiInfoModalLabel">Información Detallada del KPI</h5>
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
    }
}

// Agregar un registro de instancias para poder acceder a ellas
KPISelector.instances = {};

// Asegurarse de que activeTooltip esté disponible globalmente
if (typeof window.activeTooltip === 'undefined') {
    window.activeTooltip = null;
}

// Agregar estilos necesarios para los tooltips y círculos de certificación
document.addEventListener('DOMContentLoaded', function () {
    // Verificar si los estilos ya existen
    if (!document.getElementById('kpi-selector-styles')) {
        const styleSheet = document.createElement("style");
        styleSheet.id = 'kpi-selector-styles';
        styleSheet.textContent = `
            .tooltip.custom-tooltip {
                opacity: 1;
                pointer-events: auto !important;
                position: absolute;
                width: 300px !important;
                z-index: 9999;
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

            .kpi-option {
                display: flex;
                justify-content: space-between;
                align-items: center;
                width: 100%;
                padding: 8px 12px;
                cursor: pointer;
                border-radius: 4px;
                transition: background-color 0.2s;
            }

            .kpi-option:hover {
                background-color: #f3f4f6;
            }

            .certification-indicators {
                display: flex;
                gap: 3px;
                align-items: center;
                margin-left: 12px;
            }

            .certification-dot {
                display: inline-block;
                width: 8px;
                height: 8px;
                border-radius: 50%;
                background-color: gray;
                transition: transform 0.2s ease;
            }

            .certification-dot.active {
                background-color: #28a745;
            }

            .kpi-option:hover .certification-dot {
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
            
            /* Estilos para el selector de KPI */
            .kpi-selector {
                position: relative;
                width: 100%;
            }
            
            .selected-kpi {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 8px 12px;
                border: 1px solid #ced4da;
                border-radius: 4px;
                background-color: white;
                cursor: pointer;
                min-height: 38px;
            }
            
            .kpi-selector.active .selected-kpi {
                border-color: #80bdff;
                box-shadow: 0 0 0 0.2rem rgba(0, 123, 255, 0.25);
            }
            
            .selected-indicators {
                display: flex;
                align-items: center;
                gap: 8px;
            }
            
            .kpi-dropdown {
                position: absolute;
                top: 100%;
                left: 0;
                width: 100%;
                background-color: white;
                border: 1px solid #ced4da;
                border-radius: 4px;
                box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
                z-index: 1000;
                display: none;
                margin-top: 4px;
                max-height: 300px;
                overflow-y: auto;
            }
            
            .kpi-dropdown.show {
                display: block;
            }
            
            .kpi-search {
                padding: 8px;
                border-bottom: 1px solid #e2e8f0;
            }
            
            .kpi-search input {
                width: 100%;
                padding: 8px;
                border: 1px solid #ced4da;
                border-radius: 4px;
            }
            
            .kpi-list {
                max-height: 250px;
                overflow-y: auto;
            }
            
            .kpi-option.selected {
                background-color: #e9ecef;
            }
            
            .kpi-name {
                flex: 1;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }
        `;
        document.head.appendChild(styleSheet);
    }
}); 
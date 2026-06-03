class ColumnConfig {
    constructor(config) {
        this.container = document.getElementById(config.containerId);
        this.columns = [];
        this.init();
    }

    init() {
        this.render();
        this.initDragAndDrop();
        this.initEventListeners();
    }

    render() {
        // console.log('ColumnConfig - Iniciando render');
        if (!this.columns || this.columns.length === 0) {
            // console.log('ColumnConfig - No hay columnas para mostrar');
            this.container.innerHTML = '<div class="p-3 text-muted">No hay columnas configuradas</div>';
            return;
        }

        // Agrupar columnas por secciones específicas para Real vs Plan
        const groupedColumns = {
            'Información Base': this.columns.filter(col => ['kpi', 'type'].includes(col.id)),
            'Valores Diarios': this.columns.filter(col => col.id === 'daily_values'),
            'Métricas': this.columns.filter(col => ['trend', 'accumulated', 'compliance'].includes(col.id))
        };

        let html = '<div class="column-config p-3">';

        // Renderizar grupos con estilos mejorados
        Object.entries(groupedColumns).forEach(([group, columns]) => {
            if (columns.length > 0) {
                html += `
                    <div class="column-section mb-3">
                        <h6 class="section-title mb-2">${group}</h6>
                        <div class="column-list">
                            ${columns.map(column => this.createColumnItem(column)).join('')}
                        </div>
                    </div>
                `;
            }
        });

        html += '</div>';
        this.container.innerHTML = html;

        // Agregar estilos específicos para la configuración
        this.addStyles();
        // console.log('ColumnConfig - Render completado');
    }

    addStyles() {
        // Agregar estilos específicos para la configuración de columnas
        const style = document.createElement('style');
        style.textContent = `
            .column-config {
                background: #f8f9fa;
                border-radius: 4px;
            }
            
            .section-title {
                color: #008B8B;
                font-weight: 600;
                padding-bottom: 4px;
                border-bottom: 2px solid #008B8B;
            }
            
            .column-config-item {
                background: white;
                border: 1px solid #ddd;
                margin: 4px 0;
                border-radius: 4px;
                transition: all 0.2s;
            }
            
            .column-config-item:hover {
                border-color: #008B8B;
            }
            
            .column-config-content {
                display: flex;
                align-items: center;
                padding: 8px 12px;
                gap: 8px;
            }
            
            .required-badge {
                background: #e9ecef;
                color: #6c757d;
                padding: 2px 6px;
                border-radius: 3px;
                font-size: 0.75rem;
                margin-left: auto;
            }
            
            .visibility-btn {
                background: none;
                border: none;
                color: #6c757d;
                cursor: pointer;
                padding: 4px;
                margin-left: auto;
            }
            
            .visibility-btn.visible {
                color: #008B8B;
            }
            
            .drag-handle {
                cursor: move;
                color: #adb5bd;
            }
            
            .column-config-item.hidden {
                opacity: 0.6;
            }
        `;
        document.head.appendChild(style);
    }

    createColumnItem(column) {
        return `
            <div class="column-config-item ${!column.visible ? 'hidden' : ''}" 
                 data-id="${column.id}"
                 data-required="${column.required}">
                <div class="column-config-content">
                    ${!column.required ? '<i class="fas fa-grip-vertical drag-handle"></i>' : ''}
                    <span class="column-name">${column.name}</span>
                    ${!column.required ? `
                        <button class="visibility-btn ${column.visible ? 'visible' : ''}" 
                                data-id="${column.id}" 
                                title="${column.visible ? 'Ocultar columna' : 'Mostrar columna'}">
                            <i class="fas ${column.visible ? 'fa-eye' : 'fa-eye-slash'}"></i>
                        </button>
                    ` : '<span class="required-badge">Requerido</span>'}
                </div>
            </div>
        `;
    }

    initDragAndDrop() {
        const lists = this.container.querySelectorAll('.column-list');
        lists.forEach(list => {
            new Sortable(list, {
                animation: 150,
                handle: '.drag-handle',
                ghostClass: 'sortable-ghost',
                group: 'columns',
                onEnd: () => this.onConfigChange()
            });
        });
    }

    initEventListeners() {
        // Manejar visibilidad de columnas
        this.container.addEventListener('click', (e) => {
            const visibilityBtn = e.target.closest('.visibility-btn');
            if (visibilityBtn) {
                const columnId = visibilityBtn.dataset.id;
                this.toggleColumnVisibility(columnId);
            }
        });
    }

    toggleColumnVisibility(columnId) {
        // console.log('ColumnConfig - Toggling visibilidad de columna:', columnId);
        const column = this.columns.find(col => col.id === columnId);
        if (column && !column.required) {
            column.visible = !column.visible;
            const configItem = this.container.querySelector(`.column-config-item[data-id="${columnId}"]`);
            const visibilityBtn = this.container.querySelector(`.visibility-btn[data-id="${columnId}"]`);
            if (configItem) {
                if (column.visible) {
                    configItem.classList.remove('hidden'); // Mostrar la columna
                } else {
                    configItem.classList.add('hidden'); // Ocultar la columna
                }
            }
            if (visibilityBtn) {
                visibilityBtn.classList.toggle('visible');
                visibilityBtn.querySelector('i').classList.toggle('fa-eye');
                visibilityBtn.querySelector('i').classList.toggle('fa-eye-slash');
                visibilityBtn.title = column.visible ? 'Ocultar columna' : 'Mostrar columna';
            }
            this.onConfigChange(); // Actualizar el cambio
        }
    }

    onConfigChange() {
        // Recolectar el nuevo orden de las columnas
        const newColumns = [];
        this.container.querySelectorAll('.column-list').forEach(list => {
            const sectionColumns = Array.from(list.querySelectorAll('.column-config-item'))
                .map(item => {
                    const columnId = item.dataset.id;
                    return this.columns.find(col => col.id === columnId);
                })
                .filter(Boolean);
            newColumns.push(...sectionColumns);
        });

        this.columns = newColumns;

        // Disparar evento personalizado
        const event = new CustomEvent('columnconfig:change', {
            detail: {
                columns: this.columns.map(col => ({ ...col }))  // Clonar para evitar referencias
            },
            bubbles: true
        });

        this.container.dispatchEvent(event);
    }

    updateColumns(newColumns) {
        // console.log('ColumnConfig - updateColumns iniciado');
        // Validar que las nuevas columnas sean un array
        if (!Array.isArray(newColumns)) {
            console.error('updateColumns: newColumns debe ser un array');
            return;
        }

        // Limpiar columnas existentes
        this.columns = [];

        // Clonar las nuevas columnas para evitar referencias
        this.columns = newColumns.map(col => ({
            id: col.id,
            name: col.name,
            required: col.required || false,
            visible: col.visible !== undefined ? col.visible : true,
            group: col.group || 'default'
        }));

        // Renderizar y reinicializar
        this.render();
        this.initDragAndDrop();
    }
} 
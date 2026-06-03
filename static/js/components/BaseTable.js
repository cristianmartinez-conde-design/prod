class BaseTable {
    constructor(config = {}) {
        this.config = config;
        const containerId = config.containerId || 'dynamic-table-container';
        this.container = document.getElementById(containerId);
        
        if (!this.container) {
            console.error(`No se encontró el contenedor con ID: ${containerId}`);
        }
        
        this.loadingOverlay = document.getElementById('loading-overlay');
        this.displayConfig = null;
        this.columnConfig = null;
        this.loadDisplayConfig();
        this.initColumnConfig();
    }

    async loadDisplayConfig() {
        try {
            const response = await fetch('/static/js/data/display_config.json');
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            this.displayConfig = await response.json();
        } catch (error) {
            console.error('Error cargando configuración:', error);
            this.displayConfig = {
                table_formats: {
                    default: {
                        type: "number",
                        decimals: 1
                    },
                    indicators: {}
                }
            };
        }
    }

    initColumnConfig() {
        const columnConfigContainer = document.getElementById('column-config');
        if (columnConfigContainer) {
            this.columnConfig = new ColumnConfig({ containerId: 'column-config' });
            columnConfigContainer.addEventListener('columnconfig:change', (event) => {
                this.handleColumnConfigChange(event.detail.columns);
            });
        }
    }

    handleColumnConfigChange(columns) {
        // Guardar la configuración en localStorage
        localStorage.setItem(`table-columns-${this.constructor.name}`, JSON.stringify(columns));
        // Actualizar la tabla
        this.render();
    }

    loadSavedColumnConfig() {
        const savedConfig = localStorage.getItem(`table-columns-${this.constructor.name}`);
        if (savedConfig) {
            try {
                return JSON.parse(savedConfig);
            } catch (error) {
                console.error('Error al cargar configuración guardada:', error);
            }
        }
        return null;
    }

    showLoading() {
        if (this.loadingOverlay) {
            this.loadingOverlay.classList.remove('d-none');
        }
    }

    hideLoading() {
        if (this.loadingOverlay) {
            this.loadingOverlay.classList.add('d-none');
        }
    }

    formatValue(value, format = {}) {
        if (value === null || value === undefined) return '-';

        const formatters = {
            number: (v, decimals = 1) => Number(v).toLocaleString('es-CL', {
                minimumFractionDigits: decimals,
                maximumFractionDigits: decimals
            }),
            percentage: (v, decimals = 1) => {
                const formattedValue = this.formatValue(v, { type: 'number', decimals });
                return `${v > 0 ? '+' : ''}${formattedValue}%`;
            },
            text: (v) => String(v)
        };

        return (formatters[format.type] || formatters.text)(value, format.decimals);
    }

    getVarianceClass(value) {
        if (value >= 2) return 'value-positive';
        if (value <= -2) return 'value-negative';
        return 'value-neutral';
    }

    getKPIFormat(kpiName) {
        try {
            const formats = this.displayConfig?.table_formats?.indicators || {};
            return formats[kpiName] || this.displayConfig?.table_formats?.default || {
                type: "number",
                decimals: 1
            };
        } catch (error) {
            console.error('Error obteniendo formato:', error);
            return {
                type: "number",
                decimals: 1
            };
        }
    }

    createTable(headers, rows, visibleColumns) {
        const table = document.createElement('table');
        table.className = 'dynamic-table table table-hover';
        
        // Crear encabezados solo para columnas visibles
        const thead = document.createElement('thead');
        const headerRow = document.createElement('tr');
        headers.forEach((header, index) => {
            if (visibleColumns[index].visible) {
                const th = document.createElement('th');
                th.textContent = header;
                th.className = 'dynamic-table-header';
                headerRow.appendChild(th);
            }
        });
        thead.appendChild(headerRow);
        
        // Crear cuerpo de la tabla
        const tbody = document.createElement('tbody');
        rows.forEach(row => {
            const tr = document.createElement('tr');
            row.forEach((cell, index) => {
                if (visibleColumns[index].visible) {
                    const td = document.createElement('td');
                    if (typeof cell === 'object' && cell !== null) {
                        td.className = `dynamic-table-cell ${cell.class || ''}`;
                        td.innerHTML = cell.content;
                    } else {
                        td.className = 'dynamic-table-cell';
                        td.textContent = cell;
                    }
                    tr.appendChild(td);
                }
            });
            tbody.appendChild(tr);
        });
        
        table.appendChild(thead);
        table.appendChild(tbody);
        return table;
    }

    enableColumnReordering() {
        const table = this.container.querySelector('table');
        if (!table) return;

        const thead = table.querySelector('thead');
        if (!thead) return;

        // Limpiar event listeners anteriores
        const headers = thead.querySelectorAll('th[draggable="true"]');
        headers.forEach(header => {
            const newHeader = header.cloneNode(true);
            header.parentNode.replaceChild(newHeader, header);
        });

        // Hacer las columnas arrastrables
        thead.querySelectorAll('th').forEach(header => {
            // No hacer draggable las columnas requeridas o con colspan/rowspan
            if (header.hasAttribute('colspan') || header.hasAttribute('rowspan')) return;

            const columnId = this.getColumnIdFromHeader(header);
            const column = this.columns?.find(col => col.id === columnId);
            if (column?.required) return;

            header.setAttribute('draggable', 'true');
            header.classList.add('draggable-header');
            
            header.addEventListener('dragstart', (e) => {
                e.dataTransfer.setData('text/plain', header.cellIndex);
                header.classList.add('dragging');
            });

            header.addEventListener('dragover', (e) => {
                e.preventDefault();
                const draggingIndex = parseInt(e.dataTransfer.getData('text/plain'));
                if (!isNaN(draggingIndex) && draggingIndex !== header.cellIndex) {
                    header.classList.add('drag-over');
                }
            });

            header.addEventListener('dragleave', () => {
                header.classList.remove('drag-over');
            });

            header.addEventListener('drop', (e) => {
                e.preventDefault();
                const fromIndex = parseInt(e.dataTransfer.getData('text/plain'));
                const toIndex = header.cellIndex;

                if (!isNaN(fromIndex) && fromIndex !== toIndex) {
                    this.moveColumn(fromIndex, toIndex);
                }

                header.classList.remove('drag-over');
                document.querySelector('.dragging')?.classList.remove('dragging');
            });

            header.addEventListener('dragend', () => {
                header.classList.remove('dragging');
                document.querySelectorAll('.drag-over').forEach(el => 
                    el.classList.remove('drag-over')
                );
            });
        });
    }

    getColumnIdFromHeader(header) {
        // Obtener el ID de la columna basado en el texto del header
        const headerText = header.textContent.trim();
        return this.columns?.find(col => col.name === headerText)?.id;
    }

    moveColumn(fromIndex, toIndex) {
        // Evitar múltiples actualizaciones
        if (this._isMoving) return;
        this._isMoving = true;

        try {
            const table = this.container.querySelector('table');
            if (!table) {
                this._isMoving = false;
                return;
            }

            const rows = Array.from(table.rows);
            
            // Realizar el movimiento
            rows.forEach(row => {
                const cells = Array.from(row.cells);
                const fromCell = cells[fromIndex];
                const toCell = cells[toIndex];

                // Verificar que ambas celdas existen
                if (!fromCell || !toCell) return;

                if (fromIndex < toIndex) {
                    toCell.after(fromCell);
                } else {
                    toCell.before(fromCell);
                }
            });

            // Actualizar el orden de las columnas en la configuración
            if (this.columns) {
                const newColumns = [...this.columns];
                const [movedColumn] = newColumns.splice(fromIndex, 1);
                newColumns.splice(toIndex, 0, movedColumn);
                this.columns = newColumns;

                // Actualizar la configuración de columnas si existe
                if (this.columnConfig) {
                    this.columnConfig.updateColumns(this.columns);
                }
            }

            // Renderizar la tabla una sola vez
            requestAnimationFrame(() => {
                this.render();
                this._isMoving = false;
            });
        } catch (error) {
            console.error('Error al mover columna:', error);
            this._isMoving = false;
        }
    }
} 
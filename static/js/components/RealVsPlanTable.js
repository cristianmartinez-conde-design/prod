class RealVsPlanTable extends BaseTable {
    constructor(config) {
        super(config);
        this.tableType = 'realVsPlan';

        // Usar las columnas proporcionadas o definir las por defecto
        this.columns = config.columns || [
            { id: 'kpi', name: 'KPI', required: true, visible: true, group: 'base' },
            { id: 'type', name: 'Tipo', required: true, visible: true, group: 'base' },
            { id: 'daily_values', name: 'Valores Diarios', required: true, visible: true, group: 'valores' },
            { id: 'trend', name: 'Real vs Plan', required: false, visible: true, group: 'metricas' },
            { id: 'accumulated', name: '7 días', required: false, visible: true, group: 'metricas' },
            { id: 'compliance', name: 'Cumpl.', required: false, visible: true, group: 'metricas' }
        ];

        // Actualizar la configuración de columnas si existe
        if (this.columnConfig) {
            // console.log('RealVsPlanTable - Actualizando configuración de columnas:', this.columns);
            this.columnConfig.updateColumns(this.columns);
        }
    }

    async render() {
        try {
            this.showLoading();
            const data = await this.fetchData();

            if (!data || !data.length) {
                this.container.innerHTML = '<div class="alert alert-info">No hay datos disponibles</div>';
                return;
            }

            // Crear tabla
            const table = document.createElement('table');
            table.className = 'table';
            table.appendChild(this.createHeaderRow());

            // Crear cuerpo
            const tbody = document.createElement('tbody');
            data.forEach(kpi => {
                const rows = this.createKPIRow(kpi);
                rows.forEach(row => tbody.appendChild(row));
            });

            table.appendChild(tbody);
            this.container.innerHTML = '';
            this.container.appendChild(table);

            // Inicializar gráficos después de que la tabla esté en el DOM
            data.forEach(kpi => {
                this.initChart(`chart-${kpi.name.replace(/\s+/g, '-')}`, kpi.daily_data);
            });

        } catch (error) {
            console.error(error);
            this.container.innerHTML = `<div class="alert alert-danger">${error.message}</div>`;
        } finally {
            this.hideLoading();
        }
    }

    createHeaderRow() {
        const thead = document.createElement('thead');

        // Encabezado principal con estructura de pivote
        const headerRow = document.createElement('tr');

        // Crear las celdas del header individualmente para mejor control
        const kpiHeader = document.createElement('th');
        kpiHeader.className = 'pivot-header';  // Quitar la clase kpi-header específica
        kpiHeader.textContent = 'KPI';
        headerRow.appendChild(kpiHeader);

        const typeHeader = document.createElement('th');
        typeHeader.className = 'pivot-header';
        typeHeader.textContent = 'Tipo';
        headerRow.appendChild(typeHeader);

        // Añadir las fechas
        this.getDates().forEach(date => {
            const dateHeader = document.createElement('th');
            dateHeader.className = 'pivot-header';
            dateHeader.textContent = `${date.getDate()}-${['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'][date.getMonth()]}`;
            headerRow.appendChild(dateHeader);
        });

        // Añadir las métricas
        const trendHeader = document.createElement('th');
        trendHeader.className = 'pivot-header';
        trendHeader.textContent = 'Real vs Plan';
        headerRow.appendChild(trendHeader);

        const accumulatedHeader = document.createElement('th');
        accumulatedHeader.className = 'pivot-header';
        accumulatedHeader.textContent = '7 días';
        headerRow.appendChild(accumulatedHeader);

        const complianceHeader = document.createElement('th');
        complianceHeader.className = 'pivot-header';
        complianceHeader.textContent = 'Cumpl.';
        headerRow.appendChild(complianceHeader);

        thead.appendChild(headerRow);
        return thead;
    }

    createKPIRow(kpi) {
        const rows = [];
        const dates = this.getDates();

        // Fila Real
        const realRow = document.createElement('tr');
        realRow.classList.add('kpi-group-row');
        realRow.innerHTML = `
            <td rowspan="2" class="kpi-name-cell">
                <div class="kpi-name">${kpi.name}</div>
                <div class="kpi-unit">[${kpi.unit || 'kt'}]</div>
            </td>
            <td class="type-cell text-center">Real</td>
            ${dates.map(date => {
            const dateKey = date.toISOString().split('T')[0];
            const value = kpi.daily_data.find(d => d.fecha === dateKey)?.real;
            return `<td class="value-cell real-value text-end">${value !== undefined ? Number(value).toFixed(1) : '-'}</td>`;
        }).join('')}
            <td rowspan="2" class="trend-cell">
                <canvas id="chart-${kpi.name.replace(/\s+/g, '-')}" class="trend-chart"></canvas>
            </td>
            <td class="accumulated-cell real-value text-end">${Number(kpi.accumulated?.real || 0).toFixed(1)}</td>
            <td rowspan="2" class="compliance-cell text-center">
                <span class="compliance-value">${Number(kpi.compliance || 0).toFixed(0)}%</span>
            </td>
        `;

        // Fila Plan (subordinada)
        const planRow = document.createElement('tr');
        planRow.classList.add('kpi-group-row', 'plan-row');
        planRow.innerHTML = `
            <td class="type-cell text-center">Plan</td>
            ${dates.map(date => {
            const dateKey = date.toISOString().split('T')[0];
            const value = kpi.daily_data.find(d => d.fecha === dateKey)?.plan;
            return `<td class="value-cell real-value text-end">${value !== undefined ? Number(value).toFixed(1) : '-'}</td>`;
        }).join('')}
            <td class="accumulated-cell real-value text-end">${Number(kpi.accumulated?.plan || 0).toFixed(1)}</td>
        `;

        rows.push(realRow, planRow);
        return rows;
    }

    async fetchData() {
        try {
            const selectedKPIs = Array.from(document.getElementById('kpi-select').selectedOptions)
                .map(opt => opt.value);

            // Obtener el valor de días a mostrar
            const daysSelect = document.getElementById('days-to-show');
            const days = parseInt(daysSelect?.value) || 7;

            // Validar que los días estén en el rango correcto
            if (days < 1 || days > 14) {
                throw new Error('El número de días debe estar entre 1 y 14');
            }

            const requestBody = {
                kpis: selectedKPIs,
                proceso: document.getElementById('proceso-select')?.value || '',
                subproceso: document.getElementById('subproceso-select')?.value || '',
                days: days
            };

            // console.log('Enviando request:', requestBody);

            const response = await fetch('/api/pivot-table/real-vs-plan', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(requestBody)
            });

            if (!response.ok) {
                const errorText = await response.text();
                console.error('Error en la respuesta:', errorText);
                throw new Error(errorText || 'Error al obtener datos');
            }

            const data = await response.json();
            // console.log('Datos recibidos:', data);
            return data;
        } catch (error) {
            // console.error('Error en fetchData:', error);
            throw error;
        }
    }

    getDates() {
        const daysSelect = document.getElementById('days-to-show');
        const days = parseInt(daysSelect?.value) || 7;

        try {
            const dates = [];
            const today = new Date();
            today.setHours(0, 0, 0, 0);

            // Comenzar desde days días atrás hasta ayer
            for (let i = days; i > 0; i--) {
                const date = new Date(today);
                date.setDate(today.getDate() - i);
                dates.push(date);
            }

            return dates;
        } catch (error) {
            console.error('Error al generar fechas:', error);
            return [];
        }
    }

    getComplianceClass(compliance) {
        if (compliance >= 100) return 'compliance-success';
        if (compliance >= 90) return 'compliance-warning';
        return 'compliance-danger';
    }

    initChart(chartId, dailyData) {
        // Crear un arreglo de fechas
        const labels = dailyData.map(d => d.fecha);  // Las fechas serán las etiquetas

        // Calcular la diferencia entre real y plan
        const dataRealVsPlan = dailyData.map(d => {
            const real = d.real !== undefined ? d.real : 0;
            const plan = d.plan !== undefined ? d.plan : 0;
            return real - plan;  // Calcular la diferencia entre real y plan
        });

        // Configurar los colores dinámicos de las barras
        const barColors = dataRealVsPlan.map(value => {
            return value >= 0 ? 'rgba(75, 192, 192, 0.8)' : 'rgba(255, 99, 132, 0.8)';  // Verde si positivo, rojo si negativo
        });

        // Configurar los datos del gráfico
        const chartData = {
            labels: labels,  // Las fechas como etiquetas del eje X
            datasets: [
                {
                    label: 'Real - Plan',  // Nombre del conjunto de datos
                    data: dataRealVsPlan,  // Los valores de la diferencia
                    backgroundColor: barColors,  // Colores dinámicos para cada barra
                    borderColor: barColors.map(color => color.replace('0.8', '1')),  // El borde de cada barra tiene el mismo color pero más opaco
                    borderWidth: 1,  // Ancho del borde
                }
            ]
        };

        // Crear el gráfico
        const ctx = document.getElementById(chartId).getContext('2d');
        new Chart(ctx, {
            type: 'bar',  // Tipo de gráfico de barras
            data: chartData,
            options: {
                responsive: true,
                maintainAspectRatio: false, // Permitir que el gráfico ocupe todo el espacio disponible
                layout: {
                    padding: {
                        top: 0,
                        bottom: 0,
                        left: 0,
                        right: 0
                    }
                },
                plugins: {
                    legend: {
                        display: false  // Desactivar la leyenda
                    },
                    tooltip: {
                        enabled: true,  // Habilitar los tooltips
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',  // Fondo oscuro del tooltip
                        titleColor: '#fff',  // Color del título del tooltip
                        bodyColor: '#fff',  // Color del cuerpo del tooltip
                        callbacks: {
                            // Personalizar el contenido del tooltip
                            label: function (tooltipItem) {
                                const value = tooltipItem.raw;  // Obtener el valor de la diferencia (real - plan)
                                return `Diferencia: ${value.toFixed(1)}`;  // Mostrar la diferencia con 1 decimal
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        display: false,  // Ocultar el eje X
                        grid: {
                            display: false  // Ocultar la cuadrícula del eje X
                        }
                    },
                    y: {
                        display: false,  // Ocultar el eje Y
                        grid: {
                            display: false  // Ocultar la cuadrícula del eje Y
                        }
                    }
                }
            }
        });
    }



    // Agregar método para manejar el movimiento de columnas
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
            // No hacer draggable las columnas requeridas
            const columnId = this.getColumnIdFromHeader(header);
            const column = this.columns.find(col => col.id === columnId);
            if (column?.required) return;

            header.setAttribute('draggable', 'true');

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
        return this.columns.find(col => col.name === headerText)?.id;
    }

    moveColumn(fromIndex, toIndex) {
        // Evitar múltiples actualizaciones
        if (this._isMoving) return;
        this._isMoving = true;

        const table = this.container.querySelector('table');
        if (!table) {
            this._isMoving = false;
            return;
        }

        const rows = Array.from(table.rows);
        const headerRow = rows[0];

        // Verificar si la columna es parte de un grupo
        const fromCell = headerRow.cells[fromIndex];
        const toCell = headerRow.cells[toIndex];

        // No permitir mover columnas que son parte de un grupo (tienen colspan)
        if (fromCell.getAttribute('colspan') || toCell.getAttribute('colspan')) {
            this._isMoving = false;
            return;
        }

        // No permitir mover columnas requeridas
        const columnId = this.getColumnIdFromHeader(fromCell);
        const column = this.columns.find(col => col.id === columnId);
        if (column?.required) {
            this._isMoving = false;
            return;
        }

        try {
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
            const newColumns = [...this.columns];
            const [movedColumn] = newColumns.splice(fromIndex, 1);
            newColumns.splice(toIndex, 0, movedColumn);
            this.columns = newColumns;

            // Guardar la nueva configuración
            this.saveColumnConfig();

            // Actualizar la configuración de columnas si existe
            if (this.columnConfig) {
                this.columnConfig.updateColumns(this.columns);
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

    // ... resto del código existente ...
} 
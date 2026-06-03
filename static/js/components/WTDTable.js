class WTDTable extends BaseTable {
    constructor(config = {}) {
        super(config);
        // console.log('WTDTable - Constructor iniciado');
        this.tableType = 'wtd';
        
        // Usar las columnas proporcionadas o definir las por defecto
        this.columns = config.columns || [
            { id: 'indicador', name: 'Indicador', group: 'Columnas Base', required: true, visible: true, canHide: false },
            { id: 'unidad', name: 'Unidad', group: 'Columnas Base', required: true, visible: true, canHide: true },
            { id: 'real_daily', name: 'Real', group: 'Valores Diarios', required: false, visible: true, canHide: true },
            { id: 'meta_daily', name: 'Meta', group: 'Valores Diarios', required: false, visible: true, canHide: true },
            { id: 'var_daily', name: 'Var', group: 'Valores Diarios', required: false, visible: true, canHide: true },
            { id: 'real_wtd', name: 'Real', group: 'Valores Semanales', required: false, visible: true, canHide: true },
            { id: 'meta_wtd', name: 'Meta', group: 'Valores Semanales', required: false, visible: true, canHide: true },
            { id: 'var_wtd', name: 'Var', group: 'Valores Semanales', required: false, visible: true, canHide: true },
            { id: 'real_mtd', name: 'Real', group: 'Valores Mensuales', required: false, visible: true, canHide: true },
            { id: 'meta_mtd', name: 'Meta', group: 'Valores Mensuales', required: false, visible: true, canHide: true },
            { id: 'var_mtd', name: 'Var', group: 'Valores Mensuales', required: false, visible: true, canHide: true },
            { id: 'trend', name: 'Tendencia', group: 'Tendencia', required: false, visible: true, canHide: true }
        ];

        // Actualizar la configuración de columnas si existe
        if (config.columnConfig) {
            this.columnConfig = config.columnConfig;
            this.columnConfig.updateColumns(this.columns);
            
            // Escuchar cambios en la configuración de columnas
            document.addEventListener('columnconfig:change', (e) => {
                // console.log('WTDTable - Cambio en configuración de columnas:', e.detail);
                this.updateColumns(e.detail.columns);
            });
        }
    }

    // Método para actualizar las columnas
    updateColumns(newColumns) {
        if (!newColumns) return;
        
        // Actualizar visibilidad de las columnas
        this.columns = this.columns.map(col => {
            const newCol = newColumns.find(c => c.id === col.id);
            if (newCol) {
                return { ...col, visible: newCol.visible };
            }
            return col;
        });

        // Volver a renderizar la tabla
        this.render();
    }

    isValidWTDConfig(config) {
        if (!Array.isArray(config)) return false;
        
        // Verificar que tenga las columnas necesarias para WTD
        const requiredGroups = ['Columnas Base', 'Valores Diarios', 'Valores Semanales', 'Valores Mensuales'];
        const configGroups = [...new Set(config.map(col => col.group))];
        
        // Verificar que todos los grupos requeridos estén presentes
        const hasAllGroups = requiredGroups.every(group => configGroups.includes(group));
        
        // console.log('WTDTable - Validación de configuración:', {
            hasAllGroups,
            requiredGroups,
            configGroups
        });
        
        return hasAllGroups;
    }

    createHeaderRows() {
        const thead = document.createDocumentFragment();
        
        // Obtener columnas visibles y agrupadas
        const visibleColumns = this.columns.filter(col => col.visible);
        const groupedColumns = this.groupColumnsByType(visibleColumns);

        // Primera fila - Headers de grupo
        const headerRow = document.createElement('tr');
        
        // Columnas base (rowspan=2)
        groupedColumns.base.forEach(col => {
            const th = document.createElement('th');
            th.textContent = col.name;
            th.className = this.getHeaderClass(col.id);
            th.setAttribute('rowspan', '2');
            headerRow.appendChild(th);
        });

        // Headers de grupo
        ['Valores Diarios', 'Valores Semanales', 'Valores Mensuales', 'Tendencia'].forEach(group => {
            if (groupedColumns.groups[group]?.length > 0) {
                const th = document.createElement('th');
                th.textContent = group;
                th.className = 'text-center group-header';
                th.setAttribute('colspan', groupedColumns.groups[group].length);
                headerRow.appendChild(th);
            }
        });

        thead.appendChild(headerRow);

        // Segunda fila - Subheaders
        const subheaderRow = document.createElement('tr');
        
        // Agregar subheaders para cada grupo
        ['Valores Diarios', 'Valores Semanales', 'Valores Mensuales', 'Tendencia'].forEach(group => {
            if (groupedColumns.groups[group]?.length > 0) {
                groupedColumns.groups[group].forEach(col => {
                    const th = document.createElement('th');
                    th.textContent = col.name;
                    th.className = 'text-center subheader';
                    subheaderRow.appendChild(th);
                });
            }
        });

        thead.appendChild(subheaderRow);
        
        return thead;
    }

    groupColumnsByType(columns) {
        return {
            base: columns.filter(col => col.group === 'Columnas Base'),
            groups: {
                'Valores Diarios': columns.filter(col => col.group === 'Valores Diarios'),
                'Valores Semanales': columns.filter(col => col.group === 'Valores Semanales'),
                'Valores Mensuales': columns.filter(col => col.group === 'Valores Mensuales'),
                'Tendencia': columns.filter(col => col.group === 'Tendencia')
            }
        };
    }

    getHeaderClass(columnId) {
        const classes = ['text-center'];
        
        if (columnId === 'indicador') {
            classes.push('text-start', 'sticky-col', 'first-col');
        }
        
        return classes.join(' ');
    }

    createKPIRow(kpi) {
        try {
            const tr = document.createElement('tr');
            const format = this.getKPIFormat(kpi.name);
            const chartId = `trend-${kpi.name}-${Math.random().toString(36).substr(2, 9)}`;
            
            // Obtener columnas visibles
            const visibleColumns = this.columns.filter(col => col.visible);
            let html = '';

            // Procesar cada columna visible
            visibleColumns.forEach(col => {
                switch(col.id) {
                    case 'indicador':
                        html += `<td class="text-start sticky-col first-col border" style="min-width: 180px;">${kpi.name}</td>`;
                        break;
                    case 'unidad':
                        html += `<td class="text-center border" style="min-width: 100px;">${kpi.unit || '-'}</td>`;
                        break;
                    case 'real_daily':
                        html += `<td class="text-end value-cell border" style="min-width: 70px;">${this.formatValue(kpi.daily?.real, format)}</td>`;
                        break;
                    case 'meta_daily':
                        html += `<td class="text-end value-cell border" style="min-width: 70px;">${this.formatValue(kpi.daily?.meta, format)}</td>`;
                        break;
                    case 'var_daily':
                        html += `<td class="text-center variation-cell border" style="min-width: 70px;">${this.formatVariation(kpi.daily?.variation)}</td>`;
                        break;
                    case 'real_wtd':
                        html += `<td class="text-end value-cell border" style="min-width: 70px;">${this.formatValue(kpi.wtd?.real, format)}</td>`;
                        break;
                    case 'meta_wtd':
                        html += `<td class="text-end value-cell border" style="min-width: 70px;">${this.formatValue(kpi.wtd?.meta, format)}</td>`;
                        break;
                    case 'var_wtd':
                        html += `<td class="text-center variation-cell border" style="min-width: 70px;">${this.formatVariation(kpi.wtd?.variation)}</td>`;
                        break;
                    case 'real_mtd':
                        html += `<td class="text-end value-cell border" style="min-width: 70px;">${this.formatValue(kpi.mtd?.real, format)}</td>`;
                        break;
                    case 'meta_mtd':
                        html += `<td class="text-end value-cell border" style="min-width: 70px;">${this.formatValue(kpi.mtd?.meta, format)}</td>`;
                        break;
                    case 'var_mtd':
                        html += `<td class="text-center variation-cell border" style="min-width: 70px;">${this.formatVariation(kpi.mtd?.variation)}</td>`;
                        break;
                    case 'trend':
                        html += `
                            <td class="text-center border trend-cell p-0" style="width: 180px; height: 60px;">
                                <div class="trend-chart-container" style="width: 100%; height: 100%;">
                                    <canvas id="${chartId}" style="width: 100%; height: 100%;"></canvas>
                                </div>
                            </td>
                        `;
                        break;
                }
            });

            tr.innerHTML = html;
            
            // Inicializar gráfico si la columna de tendencia está visible
            if (visibleColumns.some(col => col.id === 'trend')) {
                setTimeout(() => this.initTrendChart(chartId, kpi), 0);
            }
            
            return tr;
        } catch (error) {
            console.error('Error al crear fila de KPI:', error);
            return null;
        }
    }

    initTrendChart(chartId, kpi) {
        // console.log('Iniciando gráfico de tendencia para:', kpi.name);
        
        const canvas = document.getElementById(chartId);
        if (!canvas) {
            console.error('Canvas no encontrado:', chartId);
            return;
        }

        const ctx = canvas.getContext('2d');
        if (!ctx) {
            console.error('Contexto 2D no disponible:', chartId);
            return;
        }

        // Obtener datos de tendencia
        const trendData = kpi.daily_data || [];
        
        if (!trendData.length) {
            console.warn('No hay datos de tendencia para:', kpi.name);
            canvas.closest('.trend-chart-container').innerHTML = '<div class="text-muted small">Sin datos</div>';
            return;
        }

        // Filtrar datos nulos y ordenar por fecha
        const filteredData = trendData
            .filter(d => d.tipo_dato === 'Real' && d.valor !== null && d.valor !== undefined)
            .sort((a, b) => new Date(a.fecha) - new Date(b.fecha))
            .slice(-7); // Últimos 7 días

        if (filteredData.length === 0) {
            console.warn('No hay datos válidos para el gráfico:', kpi.name);
            canvas.closest('.trend-chart-container').innerHTML = '<div class="text-muted small">Sin datos válidos</div>';
            return;
        }

        // Asegurar que el canvas tenga las dimensiones correctas
        const container = canvas.closest('.trend-chart-container');
        canvas.style.width = '100%';
        canvas.style.height = '100%';
        canvas.width = container.offsetWidth;
        canvas.height = container.offsetHeight;

        // Crear el gráfico
        try {
            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: filteredData.map(d => {
                        const fecha = new Date(d.fecha);
                        return fecha.getDate().toString();
                    }),
                    datasets: [{
                        data: filteredData.map(d => d.valor),
                        borderColor: '#16a34a',
                        backgroundColor: 'rgba(22, 163, 74, 0.1)',
                        borderWidth: 1.5,
                        fill: true,
                        tension: 0.3,
                        pointRadius: 2,
                        pointHoverRadius: 4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    layout: {
                        padding: 2
                    },
                    plugins: {
                        legend: {
                            display: false
                        },
                        tooltip: {
                            enabled: true,
                            mode: 'nearest',
                            intersect: false,
                            backgroundColor: 'rgba(255, 255, 255, 0.95)',
                            titleColor: '#1e293b',
                            bodyColor: '#334155',
                            titleFont: {
                                size: 10,
                                weight: 600
                            },
                            bodyFont: {
                                size: 10
                            },
                            padding: 4,
                            cornerRadius: 2,
                            displayColors: false,
                            callbacks: {
                                title: (items) => {
                                    const idx = items[0].dataIndex;
                                    const fecha = new Date(filteredData[idx].fecha);
                                    return fecha.toLocaleDateString('es-CL', {
                                        day: '2-digit',
                                        month: 'short'
                                    });
                                },
                                label: (context) => {
                                    const value = context.raw;
                                    return `${this.formatValue(value, { decimals: 2 })}`;
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            display: true,
                            grid: {
                                display: false,
                                drawBorder: false
                            },
                            ticks: {
                                color: '#64748b',
                                font: {
                                    size: 9
                                },
                                padding: 0
                            }
                        },
                        y: {
                            display: false,
                            beginAtZero: false
                        }
                    },
                    animation: false
                }
            });
        } catch (error) {
            console.error('Error al crear el gráfico:', error);
            canvas.closest('.trend-chart-container').innerHTML = '<div class="text-muted small">Error al crear gráfico</div>';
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

            // Limpiar contenedor
            this.container.innerHTML = '';
            
            // Crear estructura de tabla
            const table = document.createElement('table');
            table.className = 'table table-bordered table-hover align-middle wtd-table';
            
            // Crear thead y agregar headers
            const thead = document.createElement('thead');
            thead.appendChild(this.createHeaderRows());
            table.appendChild(thead);
            
            // Crear tbody y agregar filas
            const tbody = document.createElement('tbody');
            data.forEach(kpi => {
                const row = this.createKPIRow(kpi);
                if (row) tbody.appendChild(row);
            });
            
            table.appendChild(tbody);

            // Agregar estilos específicos
            const style = document.createElement('style');
            style.textContent = `
                .wtd-table {
                    margin-bottom: 0;
                    white-space: nowrap;
                }
                .wtd-table td, .wtd-table th {
                    padding: 0.5rem;
                    vertical-align: middle;
                    font-size: 0.875rem;
                }
                .wtd-table .group-header {
                    background-color: #f8fafc;
                    font-weight: 600;
                    text-align: center;
                    border-bottom: 2px solid #e2e8f0;
                }
                .wtd-table .subheader {
                    background-color: #f8fafc;
                    font-weight: 500;
                    text-align: center;
                }
                .wtd-table .trend-cell {
                    padding: 0 !important;
                    width: 180px;
                    height: 60px;
                }
                .wtd-table .trend-chart-container {
                    width: 100%;
                    height: 100%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                }
                .wtd-table .variation-cell {
                    min-width: 70px;
                    text-align: center;
                }
                .wtd-table .value-cell {
                    min-width: 70px;
                    text-align: right;
                }
                .wtd-table .sticky-col {
                    position: sticky;
                    left: 0;
                    background-color: white;
                    z-index: 1;
                }
                .wtd-table .first-col {
                    min-width: 180px;
                }
            `;
            
            const wrapper = document.createElement('div');
            wrapper.className = 'table-responsive';
            wrapper.appendChild(style);
            wrapper.appendChild(table);
            this.container.appendChild(wrapper);

        } catch (error) {
            console.error('Error al renderizar tabla:', error);
            this.container.innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-circle me-2"></i>
                    ${error.message || 'Error al renderizar la tabla'}
                </div>
            `;
        } finally {
            this.hideLoading();
        }
    }

    async fetchData() {
        try {
            const selectedKPIs = Array.from(document.getElementById('kpi-select').selectedOptions)
                .map(opt => opt.value);

            const requestBody = {
                kpis: selectedKPIs,
                proceso: document.getElementById('proceso-select')?.value || '',
                subproceso: document.getElementById('subproceso-select')?.value || '',
                type: 'complete'
            };

            // console.log('Enviando request WTD:', requestBody);

            const response = await fetch('/api/pivot-table/wtd-mtd-ytd', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(requestBody)
            });

            if (!response.ok) {
                const errorText = await response.text();
                console.error('Error en la respuesta WTD:', errorText);
                throw new Error(errorText || 'Error al obtener datos');
            }

            const data = await response.json();
            // console.log('Datos WTD recibidos:', data);
            return data;
        } catch (error) {
            console.error('Error en fetchData WTD:', error);
            throw error;
        }
    }

    formatVariation(variation) {
        if (variation === undefined || variation === null) return '-';
        const value = parseFloat(variation);
        // Truncar a 2 decimales
        const truncatedValue = Math.trunc(value * 100) / 100;
        const formattedValue = this.formatValue(Math.abs(truncatedValue), { decimals: 2 });
        const color = value >= 0 ? 'success' : 'danger';
        const symbol = value >= 0 ? '+' : '-';
        return `<span class="text-${color}">${symbol}${formattedValue}%</span>`;
    }

    getColumnClass(columnId) {
        const classes = ['border'];
        
        switch(columnId) {
            case 'kpi':
                classes.push('text-start', 'sticky-col', 'first-col');
                break;
            case 'trend':
                classes.push('trend-cell', 'text-center');
                break;
            default:
                if (columnId.includes('var')) {
                    classes.push('text-center', 'variation-cell');
                } else {
                    classes.push('text-end', 'value-cell');
                }
                break;
        }
        
        return classes.join(' ');
    }
} 
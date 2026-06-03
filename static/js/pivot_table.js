document.addEventListener('DOMContentLoaded', function () {
    console.log('pivot_table.js - Iniciando carga');

    if (!App.Components.KPISelector || !App.Components.PivotTableKPISelector) {
        console.error('pivot_table.js - Las clases necesarias no están disponibles');
        return;
    }

    if (typeof kpiData === 'undefined') {
        console.error('pivot_table.js - kpiData no está definido');
        return;
    }
    console.log('pivot_table.js - kpiData disponible:', kpiData.length, 'registros');

    let currentTable = null;
    let columnConfig = null;
    const container = document.getElementById('dynamic-table-container');
    const tableTypeSelect = document.getElementById('table-type-select');
    const daysSelect = document.getElementById('days-to-show');
    const applyButton = document.getElementById('aplicar-filtros');
    const validationMessage = document.getElementById('validation-message');
    const loadingOverlay = document.getElementById('loading-overlay');
    const columnConfigContainer = document.getElementById('column-config');

    if (!container || !tableTypeSelect || !daysSelect || !applyButton) {
        console.error('pivot_table.js - Elementos esenciales del DOM no encontrados');
        return;
    }
    console.log('pivot_table.js - Elementos del DOM encontrados');

    const kpiSelector = new App.Components.PivotTableKPISelector({
        elementId: 'kpi-select',
        data: kpiData
    });

    if (columnConfigContainer) {
        columnConfig = new ColumnConfig({ containerId: 'column-config' });
        console.log('pivot_table.js - Configuración de columnas inicializada');
    } else {
        console.error('pivot_table.js - Contenedor de configuración de columnas no encontrado');
    }

    document.addEventListener('columnconfig:change', async function (event) {
        console.log('pivot_table.js - Cambio detectado en configuración:', event.detail);
        if (currentTable) {
            currentTable.columns = event.detail.columns;
            localStorage.setItem(
                `table-columns-${currentTable.constructor.name}`,
                JSON.stringify(event.detail.columns)
            );
            await currentTable.render();
        }
    });

    function getDatesForLastWeek() {
        const dates = [];
        const today = moment();

        // Retroceder hasta encontrar el último domingo
        while (today.day() !== 0) {
            today.subtract(1, 'days');
        }

        // Obtener los 7 días anteriores
        for (let i = 6; i >= 0; i--) {
            dates.push(moment(today).subtract(i, 'days'));
        }

        return dates;
    }

    async function updateTable(forceType = null) {
        console.log('pivot_table.js - Iniciando updateTable, forceType:', forceType);

        if (loadingOverlay) {
            loadingOverlay.classList.remove('d-none');
        }

        try {
            const selectedKPIs = kpiSelector.getSelectedKPIs();
            console.log('pivot_table.js - KPIs seleccionados:', selectedKPIs);

            if (!selectedKPIs.length) {
                console.log('pivot_table.js - No hay KPIs seleccionados');
                if (validationMessage) {
                    validationMessage.classList.remove('d-none');
                }
                container.innerHTML = '';
                return;
            } else if (validationMessage) {
                validationMessage.classList.add('d-none');
            }

            const tableType = forceType || tableTypeSelect?.value || 'real-vs-plan';
            console.log('pivot_table.js - Tipo de tabla seleccionado:', tableType);

            if (currentTable) {
                currentTable = null;
            }

            let columns = [];
            if (tableType === 'real-vs-plan') {
                columns = [
                    { id: 'kpi', name: 'KPI', required: true, visible: true, width: '180px', group: 'Información Base' },
                    { id: 'type', name: 'Tipo', required: true, visible: true, width: '80px', group: 'Información Base' },
                    { id: 'daily_values', name: 'Valores Diarios', required: true, visible: true, width: '80px', group: 'Valores Diarios' },
                    { id: 'trend', name: 'Real vs Plan', required: false, visible: true, width: '160px', group: 'Métricas' },
                    { id: 'accumulated', name: '7 días', required: false, visible: true, width: '80px', group: 'Métricas' },
                    { id: 'compliance', name: 'Cumpl.', required: false, visible: true, width: '80px', group: 'Métricas' }
                ];

                const dates = getDatesForLastWeek();
                dates.forEach(date => {
                    columns.splice(2, 0, {
                        id: `date_${date.format('DD-MMM')}`,
                        name: date.format('DD-MMM'),
                        required: false,
                        visible: true,
                        width: '80px',
                        group: 'Valores Diarios'
                    });
                });
            } else {
                columns = [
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
            }

            if (columnConfig) {
                columnConfig.updateColumns(columns);
            }

            if (tableType === 'real-vs-plan') {
                console.log('pivot_table.js - Creando RealVsPlanTable');
                currentTable = new RealVsPlanTable({
                    containerId: 'dynamic-table-container',
                    columns: columns,
                    columnConfig: columnConfig
                });
            } else {
                console.log('pivot_table.js - Creando WTDTable');
                currentTable = new WTDTable({
                    containerId: 'dynamic-table-container',
                    columns: columns,
                    columnConfig: columnConfig
                });
            }

            if (currentTable) {
                await currentTable.render();
                console.log('pivot_table.js - Renderizado completado');

                if (typeof currentTable.enableColumnReordering === 'function') {
                    currentTable.enableColumnReordering();
                }
            }

        } catch (error) {
            console.error('pivot_table.js - Error al actualizar tabla:', error);
            container.innerHTML = `<div class="alert alert-danger">${error.message || 'Error al actualizar la tabla'}</div>`;
        } finally {
            if (loadingOverlay) {
                loadingOverlay.classList.add('d-none');
            }
        }
    }

    applyButton.addEventListener('click', () => {
        console.log('pivot_table.js - Click en Aplicar Filtros');
        updateTable();
    });

    tableTypeSelect.addEventListener('change', function () {
        const newType = this.value;
        console.log('pivot_table.js - Cambio de tipo de tabla a:', newType);

        if (daysSelect) {
            daysSelect.closest('.col-md-2').style.display = newType === 'real-vs-plan' ? 'block' : 'none';
        }

        updateTable(newType);
    });

    const initialType = tableTypeSelect.value || 'real-vs-plan';
    console.log('pivot_table.js - Tipo inicial de tabla:', initialType);

    if (daysSelect) {
        daysSelect.closest('.col-md-2').style.display = initialType === 'real-vs-plan' ? 'block' : 'none';
    }

    updateTable(initialType);
});


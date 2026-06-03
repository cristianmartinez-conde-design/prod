let chartAppearanceInstance;

class ChartAppearance {
    constructor() {
        this.defaultColors = {
            real: '#4f46e5',      // azul
            st: '#10b981',        // verde - Plan Semanal
            ps: '#f59e0b',        // naranja - Plan Mensual
            upperLimit: '#ef4444', // rojo
            lowerLimit: '#dc2626', // rojo oscuro
            limitLines: '#ef4444', // rojo
            limitPointSize: 4,
            distA: '#4f46e5',    // Color distribución periodo A
            distB: '#f59e0b',    // Color distribución periodo B
            distOpacity: 40      // Opacidad del relleno (0-100)
        };

        this.manualYLimits = {
            enabled: false,
            min: null,
            max: null
        };

        this.initializeElements();
        this.setupEventListeners();
        this.loadSavedColors();
    }

    initializeElements() {
        this.realColor = document.getElementById('real-color');
        this.stColor = document.getElementById('st-color');
        this.psColor = document.getElementById('ps-color');
        this.upperLimitColor = document.getElementById('upper-limit-color');
        this.lowerLimitColor = document.getElementById('lower-limit-color');
        this.limitLinesColor = document.getElementById('limit-lines-color');
        this.limitPointSize = document.getElementById('limit-point-size');
        this.distAColor = document.getElementById('dist-a-color');
        this.distBColor = document.getElementById('dist-b-color');
        this.distOpacity = document.getElementById('dist-opacity');
        
        // Nuevos controles para límites manuales
        this.manualYLimitsToggle = document.getElementById('manual-y-limits');
        this.yMinInput = document.getElementById('y-min');
        this.yMaxInput = document.getElementById('y-max');
        this.yAxisControls = document.getElementById('y-axis-controls');

        // Establecer colores por defecto
        this.realColor.value = this.defaultColors.real;
        this.stColor.value = this.defaultColors.st;
        this.psColor.value = this.defaultColors.ps;
        this.upperLimitColor.value = this.defaultColors.upperLimit;
        this.lowerLimitColor.value = this.defaultColors.lowerLimit;
        this.limitLinesColor.value = this.defaultColors.limitLines;
        this.limitPointSize.value = this.defaultColors.limitPointSize;
        this.distAColor.value = this.defaultColors.distA;
        this.distBColor.value = this.defaultColors.distB;
        this.distOpacity.value = this.defaultColors.distOpacity;
    }

    setupEventListeners() {
        const elements = [
            this.realColor, this.stColor, this.psColor,
            this.upperLimitColor, this.lowerLimitColor,
            this.limitLinesColor, this.limitPointSize,
            this.distAColor, this.distBColor, this.distOpacity
        ];

        elements.forEach(element => {
            element.addEventListener('change', () => {
                this.saveColors();
                // Actualizar gráficos si existen
                if (window.overviewChart) window.overviewChart.update();
                if (window.detailChart) window.detailChart.update();
            });
        });
        
        // Añadir eventos para los límites manuales
        if (this.manualYLimitsToggle) {
            this.manualYLimitsToggle.addEventListener('change', (e) => {
                this.manualYLimits.enabled = e.target.checked;
                this.yAxisControls.classList.toggle('d-none', !e.target.checked);
                this.saveYLimits();
                if (window.overviewChart) window.overviewChart.update();
                if (window.detailChart) window.detailChart.update();
            });
        }
        
        if (this.yMinInput) {
            this.yMinInput.addEventListener('change', (e) => {
                this.manualYLimits.min = e.target.value ? parseFloat(e.target.value) : null;
                this.saveYLimits();
                if (window.overviewChart) window.overviewChart.update();
                if (window.detailChart) window.detailChart.update();
            });
        }
        
        if (this.yMaxInput) {
            this.yMaxInput.addEventListener('change', (e) => {
                this.manualYLimits.max = e.target.value ? parseFloat(e.target.value) : null;
                this.saveYLimits();
                if (window.overviewChart) window.overviewChart.update();
                if (window.detailChart) window.detailChart.update();
            });
        }
    }

    getColors() {
        return {
            real: this.realColor.value,
            st: this.stColor.value,
            ps: this.psColor.value,
            upperLimit: this.upperLimitColor.value,
            lowerLimit: this.lowerLimitColor.value,
            limitLines: this.limitLinesColor.value,
            limitPointSize: parseInt(this.limitPointSize.value),
            distA: this.distAColor.value,
            distB: this.distBColor.value,
            distOpacity: parseInt(this.distOpacity.value)
        };
    }

    getDefaultColors() {
        return this.defaultColors;
    }

    saveColors() {
        localStorage.setItem('chartColors', JSON.stringify(this.getColors()));
    }

    saveYLimits() {
        localStorage.setItem('chartYLimits', JSON.stringify(this.manualYLimits));
    }

    loadSavedColors() {
        const savedColors = localStorage.getItem('chartColors');
        if (savedColors) {
            const colors = JSON.parse(savedColors);
            this.realColor.value = colors.real;
            this.stColor.value = colors.st;
            this.psColor.value = colors.ps;
            this.upperLimitColor.value = colors.upperLimit;
            this.lowerLimitColor.value = colors.lowerLimit;
            this.limitLinesColor.value = colors.limitLines;
            this.limitPointSize.value = colors.limitPointSize;
            this.distAColor.value = colors.distA;
            this.distBColor.value = colors.distB;
            this.distOpacity.value = colors.distOpacity;
        }
        
        // Cargar límites guardados
        const savedYLimits = localStorage.getItem('chartYLimits');
        if (savedYLimits && this.manualYLimitsToggle) {
            const limits = JSON.parse(savedYLimits);
            this.manualYLimits = limits;
            
            this.manualYLimitsToggle.checked = limits.enabled;
            this.yAxisControls.classList.toggle('d-none', !limits.enabled);
            
            if (this.yMinInput) {
                this.yMinInput.value = limits.min !== null ? limits.min : '';
            }
            
            if (this.yMaxInput) {
                this.yMaxInput.value = limits.max !== null ? limits.max : '';
            }
        }
    }

    resetToDefaults() {
        Object.entries(this.defaultColors).forEach(([key, value]) => {
            const element = document.getElementById(`${key}-color`);
            if (element) {
                element.value = value;
            }
        });
        this.limitPointSize.value = this.defaultColors.limitPointSize;
        this.saveColors();
    }

    addDownloadButtons() {
        const chartWrappers = document.querySelectorAll('.chart-wrapper');
        
        chartWrappers.forEach(wrapper => {
            // Remover botón existente si hay uno
            const existingBtn = wrapper.querySelector('.download-chart-btn');
            if (existingBtn) {
                existingBtn.remove();
            }

            const downloadBtn = document.createElement('button');
            downloadBtn.className = 'btn btn-sm btn-outline-primary download-chart-btn';
            downloadBtn.innerHTML = '<i class="fas fa-download"></i> Descargar';
            
            downloadBtn.addEventListener('click', () => {
                const canvas = wrapper.querySelector('canvas');
                const chartTitle = wrapper.querySelector('.chart-title').textContent;
                
                // Crear un enlace temporal
                const link = document.createElement('a');
                link.download = `${chartTitle.replace(/[^a-z0-9]/gi, '_').toLowerCase()}.png`;
                link.href = canvas.toDataURL('image/png');
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
            });
            
            wrapper.appendChild(downloadBtn);
        });
    }

    _get_color(tipo_dato) {
        const colors = this.getColors();
        switch(tipo_dato.toLowerCase()) {
            case 'real':
                return colors.real;
            case 'st':
                return colors.st;
            case 'ps':
                return colors.ps;
            default:
                return '#6b7280';
        }
    }

    createLineChart(canvasId, data, title, limites = null) {
        const ctx = document.getElementById(canvasId);
        const colors = this.getColors();

        // Destruir el gráfico existente si hay uno
        if (window[canvasId + 'Chart']) {
            window[canvasId + 'Chart'].destroy();
        }

        // Recrear el canvas para evitar problemas de tamaño
        const oldCanvas = ctx;
        const newCanvas = document.createElement('canvas');
        newCanvas.id = canvasId;

        // Establecer dimensiones explícitas en el elemento canvas
        newCanvas.width = oldCanvas.parentElement.offsetWidth;
        newCanvas.height = 350;
        newCanvas.style.height = '350px';
        newCanvas.style.width = '100%';
        newCanvas.style.maxHeight = '350px';
        newCanvas.style.display = 'block';

        oldCanvas.parentNode.replaceChild(newCanvas, oldCanvas);

        // Preparar arrays para los límites superior e inferior
        const upperLimitData = Array(data.labels.length).fill(null);
        const lowerLimitData = Array(data.labels.length).fill(null);

        // Arrays para puntos fuera de límites
        const upperViolationPoints = Array(data.labels.length).fill(null);
        const lowerViolationPoints = Array(data.labels.length).fill(null);

        if (limites) {
            console.log('Aplicando múltiples tipos de límites:', limites);
            
            // Calcular límites estadísticos si están habilitados
            if (limites.estadistico) {
                const realData = data.datasets.find(d => d.label.includes('Real'))?.data || [];
                const validData = realData.filter(val => val !== null && !isNaN(val));
                
                if (validData.length > 0) {
                    const mean = validData.reduce((a, b) => a + b, 0) / validData.length;
                    const stdDev = Math.sqrt(
                        validData.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / validData.length
                    );
                    
                    const numStdDev = limites.desviaciones || 1;
                    const upperLimit = mean + (numStdDev * stdDev);
                    const lowerLimit = mean - (numStdDev * stdDev);
                    
                    // Llenar los arrays con los límites calculados
                    upperLimitData.fill(upperLimit);
                    lowerLimitData.fill(lowerLimit);
                }
            }
            
            // Aplicar límites predefinidos de experto (sobrescribiendo los estadísticos)
            if (limites.experto && limites.predefinidos) {
                upperLimitData.fill(limites.predefinidos.superior);
                lowerLimitData.fill(limites.predefinidos.inferior);
            }
            
            // Aplicar límites personalizados por periodo (solo en las fechas especificadas)
            if (limites.personalizado && limites.porPeriodo.length > 0) {
                limites.porPeriodo.forEach(limite => {
                    const fechaInicio = moment(limite.fechaInicio).format('YYYY-MM-DD');
                    const fechaFin = moment(limite.fechaFin).format('YYYY-MM-DD');
                    
                    const startIndex = data.labels.findIndex(date => 
                        moment(date).format('YYYY-MM-DD') === fechaInicio
                    );
                    const endIndex = data.labels.findIndex(date => 
                        moment(date).format('YYYY-MM-DD') === fechaFin
                    );

                    if (startIndex !== -1 && endIndex !== -1) {
                        for (let i = startIndex; i <= endIndex; i++) {
                            upperLimitData[i] = limite.limiteSuperior;
                            lowerLimitData[i] = limite.limiteInferior;
                        }
                    }
                });
            }

            // Detectar puntos fuera de límites
            const realDataset = data.datasets.find(d => d.label.includes('Real'));
            if (realDataset) {
                realDataset.data.forEach((value, index) => {
                    if (value !== null && !isNaN(value)) {
                        const upperLimit = upperLimitData[index];
                        const lowerLimit = lowerLimitData[index];

                        if (upperLimit !== null && value > upperLimit) {
                            upperViolationPoints[index] = value;
                        }
                        if (lowerLimit !== null && value < lowerLimit) {
                            lowerViolationPoints[index] = value;
                        }
                    }
                });
            }

            // Agregar datasets de límites
            if (upperLimitData.some(val => val !== null)) {
                data.datasets.push({
                    label: 'Límite Superior',
                    data: upperLimitData,
                    borderColor: colors.limitLines,
                    borderWidth: 1,
                    borderDash: [5, 5],
                    fill: false,
                    pointRadius: 0
                });
            }

            if (lowerLimitData.some(val => val !== null)) {
                data.datasets.push({
                    label: 'Límite Inferior',
                    data: lowerLimitData,
                    borderColor: colors.limitLines,
                    borderWidth: 1,
                    borderDash: [5, 5],
                    fill: false,
                    pointRadius: 0
                });
            }

            // Agregar puntos de violación
            if (upperViolationPoints.some(val => val !== null)) {
                data.datasets.push({
                    label: 'Puntos Sobre Límite',
                    data: upperViolationPoints,
                    borderColor: colors.upperLimit,
                    backgroundColor: colors.upperLimit,
                    borderWidth: 2,
                    pointRadius: colors.limitPointSize,
                    pointStyle: 'circle',
                    showLine: false
                });
            }

            if (lowerViolationPoints.some(val => val !== null)) {
                data.datasets.push({
                    label: 'Puntos Bajo Límite',
                    data: lowerViolationPoints,
                    borderColor: colors.lowerLimit,
                    backgroundColor: colors.lowerLimit,
                    borderWidth: 2,
                    pointRadius: colors.limitPointSize,
                    pointStyle: 'circle',
                    showLine: false
                });
            }
        }

        const chart = new Chart(newCanvas, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: data.datasets
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                aspectRatio: 2,
                height: 350,
                interaction: {
                    mode: 'index',
                    intersect: false
                },
                plugins: {
                    title: {
                        display: true,
                        text: title,
                        font: { size: 16, weight: 'bold' },
                        padding: 20,
                        color: '#374151'
                    },
                    tooltip: {
                        backgroundColor: 'rgba(255, 255, 255, 0.95)',
                        titleColor: '#1f2937',
                        bodyColor: '#1f2937',
                        borderColor: '#e5e7eb',
                        borderWidth: 1,
                        padding: 12
                    },
                    legend: {
                        position: 'top',
                        align: 'start',
                        labels: {
                            usePointStyle: true,
                            padding: 20,
                            boxWidth: 8,
                            filter: function(item, chart) {
                                return true; // Mostrar todas las leyendas
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            display: false
                        },
                        ticks: {
                            autoSkip: true,
                            maxTicksLimit: 20,
                            maxRotation: 45,
                            minRotation: 45,
                            callback: function(value, index, values) {
                                const date = new Date(this.getLabelForValue(value));
                                return date.toLocaleDateString('es-ES', {
                                    day: '2-digit',
                                    month: '2-digit'
                                });
                            }
                        }
                    },
                    y: {
                        beginAtZero: false,
                        grid: {
                            color: '#e2e8f0',
                            drawZeroLine: true,
                            zeroLineColor: 'rgba(0, 0, 0, 0.25)',
                            zeroLineWidth: 1
                        },
                        ticks: {
                            callback: function(value) {
                                return value + (data.unidad || '');
                            }
                        },
                        // Calcular valores sugeridos mínimos y máximos basados en los datos
                        afterDataLimits: (scale) => {
                            // Si hay límites manuales configurados, usarlos
                            if (this.manualYLimits && this.manualYLimits.enabled) {
                                if (this.manualYLimits.min !== null) {
                                    scale.min = this.manualYLimits.min;
                                }
                                if (this.manualYLimits.max !== null) {
                                    scale.max = this.manualYLimits.max;
                                }
                                return;
                            }
                            
                            // Cálculo automático de límites si no hay límites manuales
                            // Obtener todos los valores de todos los datasets
                            const allValues = [];
                            data.datasets.forEach(dataset => {
                                dataset.data.forEach(value => {
                                    if (value !== null && value !== undefined && !isNaN(value)) {
                                        allValues.push(value);
                                    }
                                });
                            });

                            if (allValues.length === 0) return;

                            const min = Math.min(...allValues);
                            const max = Math.max(...allValues);
                            const range = max - min;

                            // Caso especial: si todos los valores son cero o muy cercanos a cero
                            if (Math.abs(max) < 0.0001 && Math.abs(min) < 0.0001) {
                                scale.min = -0.5;
                                scale.max = 0.5;
                                return;
                            }

                            // Si hay valores muy cercanos a cero o solo valores positivos pequeños
                            if (min >= 0 && min < 0.1 * max) {
                                scale.min = 0; // Comenzar en cero si tiene sentido
                            } else {
                                // Ajustar un poco el mínimo para dar espacio
                                scale.min = min - (range * 0.1);
                            }

                            // Ajustar el máximo para dar espacio
                            scale.max = max + (range * 0.1);

                            // Si el rango es muy pequeño, agregar un poco de padding
                            if (range < 0.01) {
                                scale.min -= 0.1;
                                scale.max += 0.1;
                            }
                        }
                    }
                },
                layout: {
                    padding: {
                        top: 20,
                        right: 20,
                        bottom: 20,
                        left: 20
                    }
                }
            }
        });

        // Forzar el tamaño después de la creación
        chart.canvas.parentNode.style.height = '350px';
        chart.canvas.parentNode.style.width = '100%';

        window[canvasId + 'Chart'] = chart;
        return chart;
    }

    createDensityChart(canvasId, data, title, unidad) {
        const ctx = document.getElementById(canvasId);
        const colors = this.getColors();

        // Destruir el gráfico existente si hay uno
        if (window[canvasId + 'Chart']) {
            window[canvasId + 'Chart'].destroy();
        }

        // Obtener el contenedor del gráfico antes de recrear el canvas
        const chartWrapper = ctx.closest('.chart-wrapper');
        if (!chartWrapper) {
            console.error('No se encontró el contenedor del gráfico');
            return;
        }

        // Simplificar la estructura para evitar scrolls anidados
        chartWrapper.style.minHeight = 'auto';
        chartWrapper.style.height = 'auto';
        chartWrapper.style.overflow = 'visible';
        
        // Asegurarse de que el contenedor padre también tenga scroll visible
        const distributionContent = document.getElementById('distribution-content');
        if (distributionContent) {
            distributionContent.style.overflow = 'visible';
            distributionContent.style.height = 'auto';
        }

        // Recrear el canvas
        const oldCanvas = ctx;
        const newCanvas = document.createElement('canvas');
        newCanvas.id = canvasId;
        oldCanvas.parentNode.replaceChild(newCanvas, oldCanvas);

        // Establecer dimensiones explícitas
        newCanvas.style.height = '350px';
        newCanvas.style.width = '100%';
        newCanvas.style.marginBottom = '20px';

        // Preparar datos para ambos períodos
        const periodoA = data.periodoA?.filter(value => value !== null && !isNaN(value)) || [];
        const periodoB = data.periodoB?.filter(value => value !== null && !isNaN(value)) || [];
        
        console.log('Datos filtrados:', { 
            periodoA: { 
                length: periodoA.length, 
                valores: periodoA,
                min: Math.min(...periodoA),
                max: Math.max(...periodoA)
            }, 
            periodoB: {
                length: periodoB.length,
                valores: periodoB,
                min: periodoB.length ? Math.min(...periodoB) : 'N/A',
                max: periodoB.length ? Math.max(...periodoB) : 'N/A'
            }
        });

        // Limpiar tabla existente si hay una
        const existingTable = chartWrapper.querySelector('.stats-table-container');
        if (existingTable) {
            existingTable.remove();
        }

        // Función mejorada para crear histograma
        function createHistogram(data, numBins = 10) { // Reducido a 10 bins para mejor visualización
            console.log('Creando histograma para datos:', data);
            if (data.length === 0) return [];
            
            const min = Math.min(...data);
            const max = Math.max(...data);
            const binWidth = (max - min) / numBins;
            
            console.log('Parámetros del histograma:', { min, max, binWidth, numBins });
            
            // Crear bins
            const bins = Array.from({ length: numBins + 1 }, (_, i) => min + (i * binWidth));
            const counts = new Array(numBins).fill(0);
            
            // Contar valores en cada bin
            data.forEach(value => {
                const binIndex = Math.min(Math.floor((value - min) / binWidth), numBins - 1);
                counts[binIndex]++;
            });
            
            console.log('Conteos por bin:', counts);
            
            // Normalizar y crear puntos
            const maxCount = Math.max(...counts);
            const points = [];
            
            for (let i = 0; i < bins.length - 1; i++) {
                const x = (bins[i] + bins[i + 1]) / 2;
                const y = counts[i] / maxCount;
                points.push({ x, y });
            }
            
            console.log('Puntos generados:', points);
            return points;
        }

        const datasets = [];
        
        // Agregar distribuciones
        if (periodoA.length > 0) {
            const histA = createHistogram(periodoA);
            console.log('Histograma Periodo A:', histA);
            datasets.push({
                label: `Valores Reales - Periodo A`,
                data: histA,
                borderColor: colors.distA,
                backgroundColor: colors.distA + Math.floor(colors.distOpacity * 2.55).toString(16).padStart(2, '0'),
                fill: true,
                pointRadius: 0,
                tension: 0.4,
                showLine: true
            });
        }

        if (periodoB.length > 0) {
            const histB = createHistogram(periodoB);
            console.log('Histograma Periodo B:', histB);
            datasets.push({
                label: `Valores Reales - Periodo B`,
                data: histB,
                borderColor: colors.distB,
                backgroundColor: colors.distB + Math.floor(colors.distOpacity * 2.55).toString(16).padStart(2, '0'),
                fill: true,
                pointRadius: 0,
                tension: 0.4,
                showLine: true
            });
        }

        console.log('Datasets finales:', datasets);

        // Modificar el título para ser más específico
        const chartTitle = `Distribución de Valores Reales ${unidad ? '(' + unidad + ')' : ''}`;

        // Crear el gráfico
        const chartConfig = {
            type: 'scatter',
            data: { datasets },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                height: 350,
                plugins: {
                    title: {
                        display: true,
                        text: chartTitle,
                        font: { size: 16, weight: 'bold' }
                    }
                },
                scales: {
                    x: {
                        type: 'linear',
                        position: 'bottom',
                        title: {
                            display: true,
                            text: `Valor Real ${unidad ? '(' + unidad + ')' : ''}`
                        },
                        // Configurar escala para manejar valores cercanos a cero
                        afterDataLimits: (scale) => {
                            // Si hay límites manuales configurados, usarlos
                            if (this.manualYLimits && this.manualYLimits.enabled) {
                                if (this.manualYLimits.min !== null) {
                                    scale.min = this.manualYLimits.min;
                                }
                                if (this.manualYLimits.max !== null) {
                                    scale.max = this.manualYLimits.max;
                                }
                                return;
                            }
                            
                            // Cálculo automático de límites si no hay límites manuales
                            // Obtener los valores mínimos y máximos de ambos periodos
                            let allValues = [];
                            if (periodoA.length > 0) allValues = allValues.concat(periodoA);
                            if (periodoB.length > 0) allValues = allValues.concat(periodoB);
                            
                            if (allValues.length === 0) return;
                            
                            const min = Math.min(...allValues);
                            const max = Math.max(...allValues);
                            const range = max - min;
                            
                            // Caso especial: si todos los valores son cero o muy cercanos a cero
                            if (Math.abs(max) < 0.0001 && Math.abs(min) < 0.0001) {
                                scale.min = -0.5;
                                scale.max = 0.5;
                                return;
                            }
                            
                            // Si hay valores cercanos a cero
                            if (min >= 0 && min < 0.1 * max) {
                                scale.min = 0; // Comenzar en cero si tiene sentido
                            } else {
                                // Dar un poco de espacio al mínimo
                                scale.min = min - (range * 0.1);
                            }
                            
                            // Ajustar el máximo
                            scale.max = max + (range * 0.1);
                            
                            // Si el rango es muy pequeño, agregar padding
                            if (range < 0.01) {
                                scale.min -= 0.1;
                                scale.max += 0.1;
                            }
                        }
                    },
                    y: {
                        type: 'linear',
                        title: {
                            display: true,
                            text: 'Frecuencia de Ocurrencia'
                        },
                        min: 0,
                        max: 1.1
                    }
                }
            }
        };

        console.log('Configuración del gráfico:', chartConfig);

        // Crear tabla de estadísticas
        const tableHtml = `
            <div class="stats-table-container">
                <div class="table-responsive">
                    <table class="table table-sm table-bordered table-hover">
                        <thead class="table-light">
                            <tr>
                                <th>Estadística de Valores Reales</th>
                                <th>Periodo A</th>
                                <th>Periodo B</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td>N° Observaciones</td>
                                <td class="text-end">${periodoA.length || 'N/A'}</td>
                                <td class="text-end">${periodoB.length || 'N/A'}</td>
                            </tr>
                            <tr>
                                <td>Media</td>
                                <td class="text-end">${periodoA.length > 0 ? (periodoA.reduce((a, b) => a + b, 0) / periodoA.length).toFixed(2) || 'N/A' : 'N/A'}${unidad}</td>
                                <td class="text-end">${periodoB.length > 0 ? (periodoB.reduce((a, b) => a + b, 0) / periodoB.length).toFixed(2) || 'N/A' : 'N/A'}${unidad}</td>
                            </tr>
                            <tr>
                                <td>Desv. Estándar</td>
                                <td class="text-end">${periodoA.length > 0 ? Math.sqrt(periodoA.reduce((acc, val) => acc + Math.pow(val - (periodoA.reduce((a, b) => a + b, 0) / periodoA.length), 2), 0) / periodoA.length).toFixed(2) || 'N/A' : 'N/A'}${unidad}</td>
                                <td class="text-end">${periodoB.length > 0 ? Math.sqrt(periodoB.reduce((acc, val) => acc + Math.pow(val - (periodoB.reduce((a, b) => a + b, 0) / periodoB.length), 2), 0) / periodoB.length).toFixed(2) || 'N/A' : 'N/A'}${unidad}</td>
                            </tr>
                            <tr>
                                <td>Mínimo</td>
                                <td class="text-end">${periodoA.length > 0 ? Math.min(...periodoA).toFixed(2) || 'N/A' : 'N/A'}${unidad}</td>
                                <td class="text-end">${periodoB.length > 0 ? Math.min(...periodoB).toFixed(2) || 'N/A' : 'N/A'}${unidad}</td>
                            </tr>
                            <tr>
                                <td>Máximo</td>
                                <td class="text-end">${periodoA.length > 0 ? Math.max(...periodoA).toFixed(2) || 'N/A' : 'N/A'}${unidad}</td>
                                <td class="text-end">${periodoB.length > 0 ? Math.max(...periodoB).toFixed(2) || 'N/A' : 'N/A'}${unidad}</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;

        // Insertar tabla antes del canvas de manera segura
        try {
            // Primero intentar insertar antes del canvas
            const canvasContainer = newCanvas.parentElement;
            if (canvasContainer) {
                canvasContainer.insertAdjacentHTML('beforebegin', tableHtml);
            } else {
                // Si no se puede, insertar al inicio del wrapper
                chartWrapper.insertAdjacentHTML('afterbegin', tableHtml);
            }
        } catch (error) {
            console.error('Error al insertar la tabla de estadísticas:', error);
        }

        const chart = new Chart(newCanvas, chartConfig);
        window[canvasId + 'Chart'] = chart;
        return chart;
    }
}

chartAppearanceInstance = new ChartAppearance();
window.chartAppearance = chartAppearanceInstance;

document.addEventListener('DOMContentLoaded', function() {
    // Inicializar el gestor de cartas
    window.chartAppearance = new ChartAppearance();

    // Objeto para almacenar las imágenes de la carta
    let chartImages = {};

    // Función para mostrar el modal de guardado
    async function showSaveChartModal() {
        try {
            // Verificar autenticación
            const response = await fetch('/api/slides/saved-control-charts');
            if (response.status === 401) {
                Swal.fire({
                    icon: 'warning',
                    title: 'Acceso denegado',
                    text: 'Debe iniciar sesión para guardar cartas de control',
                    confirmButtonText: 'Aceptar'
                });
                return;
            }

            // Limpiar campos
            document.getElementById('chartTitle').value = '';
            document.getElementById('chartDescription').value = '';
            
            // Obtener las imágenes de los gráficos
            const overviewChart = document.getElementById('overview-chart');
            const detailChart = document.getElementById('detail-chart');
            const densityChart = document.getElementById('density-chart');

            if (!overviewChart || !detailChart || !densityChart) {
                throw new Error('No se encontraron todos los gráficos necesarios');
            }

            // Guardar las imágenes en el objeto
            chartImages = {
                periodoA: {
                    image: overviewChart.toDataURL('image/png'),
                    title: 'Vista General - Periodo A'
                },
                periodoB: {
                    image: detailChart.toDataURL('image/png'),
                    title: 'Vista Detalle - Periodo B'
                },
                distribucion: {
                    image: densityChart.toDataURL('image/png'),
                    title: 'Distribución de Valores'
                }
            };

            // Mostrar las imágenes en el modal
            document.getElementById('previewPeriodoA').src = chartImages.periodoA.image;
            document.getElementById('previewPeriodoB').src = chartImages.periodoB.image;
            document.getElementById('previewDistribucion').src = chartImages.distribucion.image;

            // Establecer un título por defecto basado en el KPI seleccionado
            const kpiSelect = document.getElementById('kpi-select');
            if (kpiSelect) {
                const kpiText = kpiSelect.options[kpiSelect.selectedIndex].text;
                document.getElementById('chartTitle').value = `Carta de control - ${kpiText}`;
            }

            // Mostrar el modal
            const modal = new bootstrap.Modal(document.getElementById('saveChartModal'));
            modal.show();
        } catch (error) {
            console.error('Error al preparar el modal:', error);
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'No se pudieron cargar las imágenes de los gráficos',
                confirmButtonText: 'Aceptar'
            });
        }
    }

    // Manejar el guardado cuando se confirma
    const confirmBtn = document.getElementById('confirmSaveChart');
    if (confirmBtn) {
        confirmBtn.onclick = async () => {
            try {
                const title = document.getElementById('chartTitle').value.trim();
                const description = document.getElementById('chartDescription').value.trim();
                const kpiSelect = document.getElementById('kpi-select');

                if (!title) {
                    await Swal.fire({
                        icon: 'warning',
                        title: 'Campo requerido',
                        text: 'Por favor, ingrese un título para la carta',
                        confirmButtonText: 'Aceptar'
                    });
                    return;
                }

                if (!kpiSelect || !kpiSelect.value) {
                    await Swal.fire({
                        icon: 'warning',
                        title: 'Campo requerido',
                        text: 'Por favor, seleccione un KPI',
                        confirmButtonText: 'Aceptar'
                    });
                    return;
                }

                // Mostrar indicador de carga
                const loadingSwal = Swal.fire({
                    title: 'Guardando carta...',
                    text: 'Por favor espere',
                    allowOutsideClick: false,
                    allowEscapeKey: false,
                    showConfirmButton: false,
                    didOpen: () => {
                        Swal.showLoading();
                    }
                });

                // Crear el objeto de datos
                const chartData = {
                    kpi: kpiSelect.value,
                    title: title,
                    description: description || 'Carta de control generada desde el análisis',
                    images: Object.entries(chartImages).map(([type, data]) => ({
                        type,
                        image: data.image.split(',')[1], // Remover el prefijo data:image/png;base64,
                        title: data.title
                    }))
                };

                // Enviar al servidor
                const response = await fetch('/api/slides/save-control-chart', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(chartData)
                });

                // Cerrar indicador de carga
                await loadingSwal.close();

                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.error || 'Error al guardar la carta de control');
                }

                const result = await response.json();
                
                // Cerrar el modal
                const modalElement = document.getElementById('saveChartModal');
                const modal = bootstrap.Modal.getInstance(modalElement);
                if (modal) {
                    modal.hide();
                }

                // Mostrar mensaje de éxito
                await Swal.fire({
                    icon: 'success',
                    title: '¡Guardado exitoso!',
                    text: 'La carta de control se ha guardado correctamente',
                    confirmButtonText: 'Aceptar'
                });

                // Actualizar el contador en el sidebar si existe
                if (window.elementsManager) {
                    window.elementsManager.loadCounts();
                }

            } catch (error) {
                console.error('Error al guardar carta:', error);
                await Swal.fire({
                    icon: 'error',
                    title: 'Error',
                    text: error.message || 'No se pudo guardar la carta de control',
                    confirmButtonText: 'Aceptar'
                });
            }
        };
    }

    // Agregar el botón de guardar a la barra de herramientas
    const saveChartBtn = document.getElementById('saveChartBtn');
    if (saveChartBtn) {
        saveChartBtn.addEventListener('click', showSaveChartModal);
    }
});

// Función para obtener la imagen de un gráfico como base64
async function getChartImage(canvasId, title) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) {
        throw new Error(`No se encontró el canvas ${canvasId}`);
    }
    return {
        image: canvas.toDataURL('image/png'),
        title: title
    };
} 
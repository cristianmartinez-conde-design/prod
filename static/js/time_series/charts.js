// ===== Configuration =====
const CHART_CONFIG = {
    PADDING: 20,
    LINE_TENSION: 0,
    TOOLTIP_OPACITY: 0.95,
    LEGEND_BOX_WIDTH: 8,
    AXIS_ROTATION: 45,
    RANGE_PADDING: 0.1,
};

const seriesTypesToInitials = {
    'Real': 'Real',
    'Plan Semanal': 'St',
    'Plan Mensual': 'Ps',
    'Diferencia Plan Semanal-Real': 'diff_St_Real',
    'Diferencia Plan Mensual-Real': 'diff_Ps_Real'
};

const COLORS = {
    GRID: '#e2e8f0',
    BORDER: '#9cb0d9',
    TEXT: '#1f2937'
};

const LINE_TYPES = {
    Real: {
        borderWidth: 2,
        borderDash: [],
        initiallyVisible: true
    },
    St: {
        borderWidth: 1,
        borderDash: [5, 5],
        initiallyVisible: false
    },
    Ps: {
        borderWidth: 1,
        borderDash: [2, 2],
        initiallyVisible: false
    },
    diff_Ps_Real: {
        borderWidth: 1,
        borderDash: [2, 2],
        initiallyVisible: false
    },
    diff_St_Real: {
        borderWidth: 1,
        borderDash: [5, 5],
        initiallyVisible: false
    },
};

const CHART_TYPES = {
    line: {
        configureDataset: (dataset) => ({
            ...dataset,
            type: 'line',
            tension: 0,
            borderWidth: 2,
            fill: false
        })
    },
    bar: {
        configureDataset: (dataset) => ({
            ...dataset,
            type: 'bar',
            backgroundColor: `${dataset.borderColor}80`,
            borderWidth: 1,
            borderColor: dataset.borderColor,
            barPercentage: 0.6,
            categoryPercentage: 0.8
        })
    },
    difference: {
        configureDataset: (dataset) => ({
            ...dataset,
            type: 'line',
            tension: 0,
            borderWidth: 2,
            fill: false,
            // Add a horizontal line at y=0 for reference
            annotation: {
                type: 'line',
                mode: 'horizontal',
                scaleID: 'y',
                value: 0,
                borderColor: 'rgba(0,0,0,0.1)',
                borderWidth: 1
            }
        })
    }
};

const DIFF_COLORS = {
    positive: '#28a745',
    negative: '#dc3545'
};

// ===== Date Handling =====
class DateFormatter {
    static format(dateString) {
        try {
            const [datePart] = dateString.split('T');
            const [year, month, day] = datePart.split('-');
            return `${day}/${month}/${year}`;
        } catch (error) {
            console.error('Error formatting date:', dateString, error);
            return dateString;
        }
    }
}

// ===== KPI Data Processing =====
class KPIProcessor {
    static groupDatasets(datasets, kpiInfo) {
        const groups = {};
        datasets.forEach(dataset => {
            const kpiName = dataset.kpi
            const [, typesPlan] = dataset.label.split(' - ');
            const type = seriesTypesToInitials[typesPlan];

            if (!groups[kpiName]) {
                groups[kpiName] = {
                    datasets: [],
                    kpiInfo: kpiInfo.find(info => info.id === kpiName)
                };
            }
            
            // Apply line style and initial visibility
            dataset.borderDash = LINE_TYPES[type].borderDash;
            dataset.borderWidth = LINE_TYPES[type].borderWidth;
            dataset.hidden = !LINE_TYPES[type].initiallyVisible;
            
            groups[kpiName].datasets.push(dataset);
        });
        
        return groups;
    }

    static calculateScales(kpiGroups) {
        const scales = {};
        Object.entries(kpiGroups).forEach(([kpiName, group]) => {
            const values = group.datasets
                .flatMap(ds => ds.data)
                .filter(val => val !== null);
            
            const range = this.calculateRange(values, group.kpiInfo.unit === '%');
            scales[kpiName] = { ...range, unit: group.kpiInfo.unit };
        });
        return scales;
    }

    static calculateRange(values, isPercentage) {
        const min = Math.min(...values);
        const max = Math.max(...values);
        const range = max - min;
        
        return {
            min: isPercentage ? Math.max(0, min - range * CHART_CONFIG.RANGE_PADDING) 
                             : min - range * CHART_CONFIG.RANGE_PADDING,
            max: isPercentage ? Math.min(100, max + range * CHART_CONFIG.RANGE_PADDING) 
                             : max + range * CHART_CONFIG.RANGE_PADDING
        };
    }
}

// ===== Chart Configuration Builders =====
class ChartConfigBuilder {
    static createScales(kpiGroups, kpiScales) {
        const scales = {
            x: this.createXAxis(),
            y: this.createYAxis('left', Object.keys(kpiGroups)[0], kpiScales)
        };

        if (Object.keys(kpiGroups).length > 1) {
            scales.y2 = this.createYAxis('right', Object.keys(kpiGroups)[1], kpiScales, false);
        }

        return scales;
    }

    static createXAxis() {
        return {
            grid: { display: false },
            ticks: {
                autoSkip: true,
                maxTicksLimit: 12,
                rotation: 0,
                maxRotation: 0,
                minRotation: 0
            }
        };
    }

    static createYAxis(position, kpiName, kpiScales, showGrid = true) {
        return {
            position,
            beginAtZero: kpiScales[kpiName].unit === '%',
            suggestedMin: kpiScales[kpiName].min,
            suggestedMax: kpiScales[kpiName].max,
            grid: {
                display: showGrid,
                color: showGrid ? COLORS.GRID : undefined,
                drawBorder: false
            },
            ticks: {
                callback: value => {
                    // Format the number with appropriate decimal places
                    const formattedValue = Number.isInteger(value) ? value : value.toFixed(1);
                    return kpiScales[kpiName].unit ? 
                        `${formattedValue}${kpiScales[kpiName].unit}` : 
                        `${formattedValue}`;
                }
            }
        };
    }

    static createTooltip(data, kpiScales) {
        return {
            backgroundColor: `rgba(255, 255, 255, ${CHART_CONFIG.TOOLTIP_OPACITY})`,
            titleColor: COLORS.TEXT,
            bodyColor: COLORS.TEXT,
            borderColor: COLORS.BORDER,
            borderWidth: 1,
            padding: CHART_CONFIG.PADDING,
            callbacks: {
                title: tooltipItems => `Fecha: ${data.labels[tooltipItems[0].dataIndex]}`,
                label: context => this.formatTooltipLabel(context, kpiScales)
            }
        };
    }

    static formatTooltipLabel(context, kpiScales) {
        const { raw, dataset } = context;
        const kpiName = dataset.kpi;
        
        if (raw === null || raw === undefined) {
            return `${dataset.label}: Sin datos`;
        }
        
        const unit = kpiScales[kpiName].unit;
        return `${dataset.label}: ${raw.toFixed(2)}${unit === '%' ? '%' : ` ${unit}`}`;
    }
}

// ===== Main Chart Creation =====
function createLineChart(canvasId, data, title, chartTypes = {}) {
    const ctx = document.getElementById(canvasId);
    const kpiGroups = KPIProcessor.groupDatasets(data.datasets, data.kpiInfo);
    const kpiScales = KPIProcessor.calculateScales(kpiGroups);

    // Prepare data with all datasets but some hidden initially
    data.datasets = data.datasets.map(dataset => {
        // Store the original color before any modifications
        dataset.originalColor = dataset.borderColor;
        
        const kpiName = dataset.kpi
        const [ , typesPlan] = dataset.label.split(' - ');
        const type = seriesTypesToInitials[typesPlan];
        
        // Get the chart type configuration for this specific KPI and series type
        let chartTypeConfig = CHART_TYPES.line; // Default to line
        if (chartTypes[kpiName] && chartTypes[kpiName][type]) {
            chartTypeConfig = CHART_TYPES[chartTypes[kpiName][type]];
        }

        // Apply the chart type configuration
        const configuredDataset = chartTypeConfig.configureDataset(dataset);

        return {
            ...configuredDataset,
            hidden: !LINE_TYPES[type].initiallyVisible,
            yAxisID: kpiName === Object.keys(kpiGroups)[0] ? 'y' : 'y2'
        };
    });

    const formattedLabels = data.labels.map(DateFormatter.format);
    validateData(formattedLabels, data.datasets);

    const legendPosition = document.getElementById('legend-position-select')?.value || 'top';
    const pointSize = parseFloat(document.getElementById('point-size-range')?.value || 3);
    const lineWidth = parseFloat(document.getElementById('line-width-range')?.value || 2);
    const fontFamily = document.getElementById('font-family-select')?.value || "'Helvetica Neue', Arial";
    const fontSize = parseInt(document.getElementById('font-size-range')?.value || 12);

    // Update the datasets with the new size settings
    data.datasets = data.datasets.map(dataset => {
        const baseConfig = {
            ...dataset,
            pointRadius: pointSize,
            borderWidth: lineWidth
        };

        // If it's a difference dataset, preserve its special styling
        if (dataset.tipo_dato?.startsWith('diff_')) {
            baseConfig.borderWidth = LINE_TYPES[dataset.tipo_dato]?.borderWidth || lineWidth;
        }

        return baseConfig;
    });

    return new Chart(ctx, {
        type: 'line',
        data: {
            labels: formattedLabels,
            datasets: data.datasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false
            },
            animation: {
                duration: 1000
            },
            transitions: {
                active: {
                    animation: {
                        duration: 300
                    }
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: title,
                    font: { 
                        size: fontSize + 4, // Slightly larger for title
                        weight: 'bold',
                        family: fontFamily
                    },
                    padding: CHART_CONFIG.PADDING
                },
                tooltip: ChartConfigBuilder.createTooltip(data, kpiScales),
                legend: {
                    position: legendPosition,
                    align: 'start',
                    labels: {
                        usePointStyle: true,
                        padding: CHART_CONFIG.PADDING,
                        boxWidth: CHART_CONFIG.LEGEND_BOX_WIDTH,
                        font: {
                            family: fontFamily,
                            size: fontSize
                        },
                        filter: (item, chartData) => 
                            chartData.datasets[item.datasetIndex].data.some(value => value !== null)
                    }
                }
            },
            scales: {
                ...ChartConfigBuilder.createScales(kpiGroups, kpiScales),
                x: {
                    ...ChartConfigBuilder.createScales(kpiGroups, kpiScales).x,
                    ticks: {
                        ...ChartConfigBuilder.createScales(kpiGroups, kpiScales).x.ticks,
                        font: {
                            family: fontFamily,
                            size: fontSize
                        }
                    }
                },
                y: {
                    ...ChartConfigBuilder.createScales(kpiGroups, kpiScales).y,
                    ticks: {
                        ...ChartConfigBuilder.createScales(kpiGroups, kpiScales).y.ticks,
                        font: {
                            family: fontFamily,
                            size: fontSize
                        }
                    }
                }
            },
            elements: {
                line: { tension: CHART_CONFIG.LINE_TENSION },
                point: {
                    radius: pointSize,
                    hoverRadius: pointSize + 2
                }
            }
        }
    });
}

function validateData(labels, datasets) {
    if (new Set(labels).size !== labels.length) {
        console.warn('Hay etiquetas duplicadas después de formatear las fechas.');
    }

    datasets.forEach(dataset => {
        if (dataset.data.length !== labels.length) {
            console.warn(`El dataset "${dataset.label}" tiene una longitud diferente a las etiquetas.`);
        }
    });
}

function toggleLineVisibility(chart, lineType, visible) {
    chart.data.datasets.forEach(dataset => {
        if (dataset.label.includes(` - ${lineType}`)) {
            dataset.hidden = !visible;
        }
    });
    chart.update();
}

function updateDiffColors(chart) {
    const calculoType = document.getElementById('calculo-select').value;
    const chartType = document.getElementById('chart-type-select').value;
    
    chart.data.datasets.forEach(dataset => {
        if (dataset.tipo_dato && dataset.tipo_dato.startsWith('diff_')) {
            if (chartType === 'bar' && calculoType === 'diff') {
                const positiveColor = document.getElementById('diff-positive-color').value;
                const negativeColor = document.getElementById('diff-negative-color').value;
                
                dataset.backgroundColor = dataset.data.map(value => 
                    value === null ? 'rgba(0,0,0,0.1)' :
                    value >= 0 ? `${positiveColor}80` : `${negativeColor}80`
                );
                dataset.borderColor = dataset.data.map(value =>
                    value === null ? 'rgba(0,0,0,0.1)' :
                    value >= 0 ? positiveColor : negativeColor
                );
            } else {
                dataset.borderColor = '#5fa2cf';
                dataset.backgroundColor = 'transparent';
                
                // Also restore original line style properties
                const lineType = LINE_TYPES[dataset.tipo_dato] || LINE_TYPES.Real;
                dataset.borderWidth = lineType.borderWidth;
                dataset.borderDash = lineType.borderDash;
            }
        }
    });
    chart.update('active');
}

function createDistributionChart(data) {
    const ctx = document.getElementById('distribution-chart');
    
    // Filter to get all real values datasets
    const allDatasets = data.datasets.filter(dataset => 
        ['Real', 'St', 'Ps'].includes(dataset.tipo_dato)
    );
    
    if (!allDatasets.length) {
        console.warn('No real data available for distribution chart');
        return null;
    }

    // Check if data is normalized (when there's more than one KPI)
    const isNormalized = allDatasets.some(dataset => 
        dataset.data.some(value => value !== null && value <= 1)
    );

    // Colores estilo matplotlib
    const colors = {
        'Real': 'rgba(78, 201, 176, 0.7)',  // Verde azulado semitransparente
        'St': 'rgba(158, 158, 158, 0.5)',   // Gris semitransparente
        'Ps': 'rgba(247, 127, 127, 0.5)'    // Rojo claro semitransparente
    };

    // Create histogram datasets
    const chartDatasets = allDatasets.map((dataset, index) => {
        // Filter out null values and convert to numbers
        const values = dataset.data
            .filter(value => value !== null && value !== undefined)
            .map(Number)
            .filter(value => !isNaN(value));

        // Check if we have any valid values
        if (values.length === 0) {
            return {
                label: `${dataset.label}`,
                data: [0], // Single bin with zero count
                backgroundColor: colors[dataset.tipo_dato] || `rgba(100, 100, 100, 0.5)`,
                borderColor: 'rgba(0, 0, 0, 0.1)',
                borderWidth: 0.5,
                hidden: !LINE_TYPES[dataset.tipo_dato]?.initiallyVisible,
                binRanges: ['No data'],
                stack: `stack${index}`
            };
        }

        // Usar más bins para un histograma más detallado, similar a matplotlib
        const binCount = Math.min(25, Math.max(10, Math.ceil(Math.sqrt(values.length))));
        const min = Math.min(...values);
        const max = Math.max(...values);
        
        // Añadir un pequeño margen para que los valores extremos no queden en el borde
        const range = max - min;
        const paddedMin = min - (range * 0.05);
        const paddedMax = max + (range * 0.05);
        const binWidth = (paddedMax - paddedMin) / binCount;
        
        // Create histogram data
        const histogram = Array(binCount).fill(0);
        const binRanges = [];
        
        // Fill the bins
        values.forEach(value => {
            const binIndex = Math.min(
                Math.floor((value - paddedMin) / binWidth),
                binCount - 1
            );
            if (binIndex >= 0) {
                histogram[binIndex]++;
            }
        });
        
        // Create bin labels
        for (let i = 0; i < binCount; i++) {
            const start = paddedMin + (i * binWidth);
            const end = start + binWidth;
            // Simplificar las etiquetas para que no sean tan largas
            binRanges.push(isNormalized ? 
                `${start.toFixed(1)}` : 
                `${start.toFixed(1)}`);
        }

        return {
            label: `${dataset.label}`,
            data: histogram,
            backgroundColor: colors[dataset.tipo_dato] || `rgba(100, 100, 100, 0.5)`,
            borderColor: 'rgba(0, 0, 0, 0.1)',
            borderWidth: 0.5,
            hidden: !LINE_TYPES[dataset.tipo_dato]?.initiallyVisible,
            binRanges: binRanges,
            stack: `stack${index}`,
            unit: dataset.unit
        };
    });

    // Only proceed if we have valid datasets with data
    if (!chartDatasets.some(dataset => dataset.data.some(value => value > 0))) {
        console.warn('No valid data for distribution chart');
        return null;
    }

    return new Chart(ctx, {
        type: 'bar',
        data: {
            labels: chartDatasets[0].binRanges,
            datasets: chartDatasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'nearest',
                axis: 'x',
                intersect: false
            },
            plugins: {
                title: {
                    display: true,
                    text: isNormalized ? 'Histograma de Frecuencia (Valores Normalizados)' : 'Histograma de Frecuencia',
                    font: {
                        size: 16,
                        weight: 'bold'
                    },
                    padding: {
                        top: 10,
                        bottom: 20
                    }
                },
                tooltip: {
                    callbacks: {
                        title: (items) => {
                            const item = items[0];
                            const dataset = chartDatasets[item.datasetIndex];
                            const binIndex = item.dataIndex;
                            const start = parseFloat(dataset.binRanges[binIndex]);
                            const end = binIndex < dataset.binRanges.length - 1 
                                ? parseFloat(dataset.binRanges[binIndex + 1]) 
                                : start + (start - parseFloat(dataset.binRanges[binIndex - 1]));
                            return `Rango: ${start.toFixed(1)} - ${end.toFixed(1)} ${dataset.unit || ''}`;
                        },
                        label: (item) => {
                            const dataset = chartDatasets[item.datasetIndex];
                            return `${dataset.label}: ${item.raw} ocurrencias`;
                        }
                    }
                },
                legend: {
                    position: 'top',
                    labels: {
                        usePointStyle: true,
                        padding: 15,
                        font: {
                            size: 12
                        }
                    },
                    onClick: function(e, legendItem, legend) {
                        const index = legendItem.datasetIndex;
                        const chart = legend.chart;
                        
                        // Toggle dataset visibility
                        chart.setDatasetVisibility(index, !chart.isDatasetVisible(index));
                        
                        // Get all visible datasets
                        const visibleDatasets = chart.data.datasets.filter((d, i) => chart.isDatasetVisible(i));
                        
                        if (visibleDatasets.length > 0) {
                            // Update labels to match the first visible dataset's bin ranges
                            chart.data.labels = visibleDatasets[0].binRanges;
                        }
                        
                        chart.update();
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Frecuencia',
                        font: {
                            weight: 'bold',
                            size: 13
                        },
                        padding: {
                            bottom: 10
                        }
                    },
                    grid: {
                        color: 'rgba(200, 200, 200, 0.3)',
                        drawBorder: false
                    },
                    ticks: {
                        padding: 5
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: isNormalized ? 'Valor' : 'Valor',
                        font: {
                            weight: 'bold',
                            size: 13
                        },
                        padding: {
                            top: 10
                        }
                    },
                    grid: {
                        display: false,
                        drawBorder: false
                    },
                    ticks: {
                        maxRotation: 0,
                        autoSkip: true,
                        maxTicksLimit: 10,
                        callback: function(value, index, values) {
                            // Mostrar solo algunas etiquetas para evitar sobrecarga
                            if (index % Math.ceil(values.length / 10) === 0) {
                                return this.getLabelForValue(value);
                            }
                            return '';
                        }
                    }
                }
            },
            barPercentage: 1.0, // Elimina el espacio entre barras
            categoryPercentage: 1.0, // Hace que las barras ocupen todo el espacio disponible
            layout: {
                padding: {
                    left: 10,
                    right: 20,
                    top: 20,
                    bottom: 10
                }
            },
            animation: {
                duration: 1000,
                easing: 'easeOutQuart'
            }
        }
    });
}

function createBoxPlotChart(data) {
    const ctx = document.getElementById('boxplot-chart');
    
    // Filter to get all real values datasets
    const allDatasets = data.datasets.filter(dataset => 
        ['Real', 'St', 'Ps'].includes(dataset.tipo_dato)
    );
    
    if (!allDatasets.length) {
        console.warn('No real data available for boxplot chart');
        return null;
    }

    // Check if data is normalized (when there's more than one KPI)
    const isNormalized = allDatasets.some(dataset => 
        dataset.data.some(value => value !== null && value <= 1)
    );

    // Create boxplot datasets
    const chartDatasets = allDatasets.map(dataset => {
        // Filter out null/undefined values and convert to valid numbers
        const values = dataset.data
            .filter(value => value !== null && value !== undefined)
            .map(Number)
            .filter(value => !isNaN(value));
        
        // If no valid values, return a placeholder dataset
        if (values.length === 0) {
            return {
                label: `${dataset.label}`,
                data: [{
                    min: 0,
                    q1: 0,
                    median: 0,
                    q3: 0,
                    max: 0,
                    outliers: []
                }],
                backgroundColor: `${dataset.borderColor}80`,
                borderColor: dataset.borderColor,
                borderWidth: LINE_TYPES[dataset.tipo_dato]?.borderWidth || 2,
                borderDash: LINE_TYPES[dataset.tipo_dato]?.borderDash || [],
                hidden: !LINE_TYPES[dataset.tipo_dato]?.initiallyVisible,
                unit: dataset.unit || ''
            };
        }

        const lineType = LINE_TYPES[dataset.tipo_dato] || LINE_TYPES.Real;
        return {
            label: `${dataset.label}`,
            data: [{
                min: Math.min(...values),
                q1: quantile(values, 0.25),
                median: quantile(values, 0.5),
                q3: quantile(values, 0.75),
                max: Math.max(...values),
                outliers: findOutliers(values)
            }],
            backgroundColor: `${dataset.borderColor}80`,
            borderColor: dataset.borderColor,
            borderWidth: lineType.borderWidth,
            borderDash: lineType.borderDash,
            hidden: !lineType.initiallyVisible,
            unit: dataset.unit || ''
        };
    });

    // Only proceed if we have valid datasets
    if (!chartDatasets.some(dataset => 
        dataset.data[0].min !== 0 || 
        dataset.data[0].max !== 0 || 
        dataset.data[0].outliers.length > 0
    )) {
        console.warn('No valid data for boxplot chart');
        return null;
    }

    return new Chart(ctx, {
        type: 'boxplot',
        data: {
            labels: ['Distribución'],
            datasets: chartDatasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: isNormalized ? 'Diagrama de Caja (Valores Normalizados)' : 'Diagrama de Caja'
                },
                tooltip: {
                    callbacks: {
                        label: (context) => {
                            const dataset = chartDatasets[context.datasetIndex];
                            const unit = isNormalized ? '' : dataset.unit;
                            const stats = context.raw;
                            
                            // Check if we have valid data
                            if (stats.min === 0 && stats.max === 0 && !stats.outliers.length) {
                                return [
                                    `${dataset.label}:`,
                                    'No hay datos disponibles'
                                ];
                            }

                            return [
                                `${dataset.label}:`,
                                `Mínimo: ${stats.min.toFixed(2)}${unit}`,
                                `Q1: ${stats.q1.toFixed(2)}${unit}`,
                                `Mediana: ${stats.median.toFixed(2)}${unit}`,
                                `Q3: ${stats.q3.toFixed(2)}${unit}`,
                                `Máximo: ${stats.max.toFixed(2)}${unit}`,
                                `Outliers: ${stats.outliers.length}`
                            ];
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: false,
                    title: {
                        display: true,
                        text: isNormalized ? 'Valores Normalizados' : 'Valor'
                    }
                }
            }
        }
    });
}

// Helper functions for boxplot calculations
function quantile(arr, q) {
    if (!arr || arr.length === 0) return 0;
    
    const sorted = [...arr].sort((a, b) => a - b);
    const pos = (sorted.length - 1) * q;
    const base = Math.floor(pos);
    const rest = pos - base;
    
    if (sorted[base + 1] !== undefined) {
        return sorted[base] + rest * (sorted[base + 1] - sorted[base]);
    } else {
        return sorted[base];
    }
}

function findOutliers(arr) {
    if (!arr || arr.length === 0) return [];
    
    const q1 = quantile(arr, 0.25);
    const q3 = quantile(arr, 0.75);
    const iqr = q3 - q1;
    const bounds = {
        lower: q1 - 1.5 * iqr,
        upper: q3 + 1.5 * iqr
    };
    
    return arr.filter(value => value < bounds.lower || value > bounds.upper);
}

function createScatterPlot(data) {
    const ctx = document.getElementById('scatter-chart');
    const kpiSelector = document.getElementById('scatter-kpi-selector');
    const kpiSelect = document.getElementById('scatter-kpi-select');
    
    // Group datasets by KPI
    const kpiGroups = {};
    data.datasets.forEach(dataset => {
        if (['Real', 'St', 'Ps'].includes(dataset.tipo_dato)) {
            const kpiId = dataset.kpi;
            if (!kpiGroups[kpiId]) {
                kpiGroups[kpiId] = [];
            }
            kpiGroups[kpiId].push(dataset);
        }
    });

    // Show/hide and populate KPI selector if multiple KPIs
    const kpiIds = Object.keys(kpiGroups);
    if (kpiIds.length > 1) {
        // Clear and populate KPI selector
        kpiSelect.innerHTML = '';
        kpiIds.forEach(kpiId => {
            const option = document.createElement('option');
            option.value = kpiId;
            // Find a dataset for this KPI to get its label
            const kpiDataset = data.datasets.find(d => d.kpi === kpiId);
            option.textContent = kpiDataset.label.split(' - ')[0]; // Use the same format as line chart
            kpiSelect.appendChild(option);
        });
        kpiSelector.classList.remove('d-none');
    } else {
        kpiSelector.classList.add('d-none');
    }

    // Function to create scatter datasets for a specific KPI
    function createScatterDatasetsForKPI(kpiId) {
        const datasets = kpiGroups[kpiId];
        if (!datasets) return [];

        const scatterDatasets = [];
        const realData = datasets.find(d => d.tipo_dato === 'Real');
        
        if (!realData) return [];

        ['St', 'Ps'].forEach(planType => {
            const planData = datasets.find(d => d.tipo_dato === planType);
            if (!planData) return;

            const points = realData.data.map((real, index) => {
                const plan = planData.data[index];
                if (real === null || plan === null) return null;
                return { x: plan, y: real };
            }).filter(point => point !== null);

            if (points.length > 0) {
                scatterDatasets.push({
                    label: `${kpiId} - Real vs ${planData.label.split(' - ')[1]}`,
                    data: points,
                    backgroundColor: `${planData.borderColor}80`,
                    borderColor: planData.borderColor,
                    borderWidth: LINE_TYPES[planType].borderWidth,
                    pointRadius: 5
                });
            }
        });

        return scatterDatasets;
    }

    // Create and store chart instance
    let scatterChart = null;

    function updateChart(kpiId) {
        const scatterDatasets = createScatterDatasetsForKPI(kpiId);
        
        if (scatterDatasets.length === 0) {
            console.warn('No valid data for scatter plot');
            return null;
        }

        // Add perfect correlation line
        const allPoints = scatterDatasets.flatMap(ds => ds.data);
        const minValue = Math.min(...allPoints.map(p => Math.min(p.x, p.y)));
        const maxValue = Math.max(...allPoints.map(p => Math.max(p.x, p.y)));
        
        scatterDatasets.push({
            label: 'Correlación Perfecta',
            data: [
                { x: minValue, y: minValue },
                { x: maxValue, y: maxValue }
            ],
            type: 'line',
            borderColor: '#ddd',
            borderWidth: 1,
            borderDash: [5, 5],
            pointRadius: 0,
            fill: false,
            showLine: true
        });

        if (scatterChart) {
            scatterChart.destroy();
        }

        scatterChart = new Chart(ctx, {
            type: 'scatter',
            data: {
                datasets: scatterDatasets
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: `Correlación Real vs Plan - ${kpiId}`
                    },
                    tooltip: {
                        callbacks: {
                            label: (context) => {
                                const point = context.raw;
                                if (context.dataset.label === 'Correlación Perfecta') {
                                    return null;
                                }
                                return `Plan: ${point.x.toFixed(2)}, Real: ${point.y.toFixed(2)}`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        title: {
                            display: true,
                            text: 'Valores Plan'
                        }
                    },
                    y: {
                        title: {
                            display: true,
                            text: 'Valores Real'
                        }
                    }
                }
            }
        });

        return scatterChart;
    }

    // Add change event listener to KPI selector
    kpiSelect.addEventListener('change', function() {
        updateChart(this.value);
    });

    // Initial chart creation with first KPI
    return updateChart(kpiIds[0]);
}
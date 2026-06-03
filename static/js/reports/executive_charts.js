function createMP10LineChart(data, config) {
    const ctx = document.getElementById(config.canvasId).getContext('2d');
    
    try {
        // Convert ISO timestamps to moment objects for Chart.js
        const chartData = data.map(d => ({
            x: moment(d.timestamp),
            y: parseFloat(d.valor)
        }));

        return new Chart(ctx, {
            type: 'line',
            data: {
                datasets: [{
                    label: config.label,
                    data: chartData,
                    borderColor: 'rgb(61, 141, 151)',
                    backgroundColor: 'rgba(81, 196, 211, 0.3)',
                    fill: true,
                    pointRadius: 1.5,
                    pointBackgroundColor: 'rgb(61, 141, 151)',
                },
                {
                    label: 'Límite',
                    data: chartData.map(d => ({ x: d.x, y: 50 })),
                    borderColor: '#dc3545',
                    borderDash: [5, 5],
                    fill: false,
                    pointRadius: 0,
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: config.title,
                        color: '#6c757d'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: {
                            display: false 
                        }
                    },
                    x: {
                        type: 'time',
                        time: {
                            unit: 'hour',
                            displayFormats: {
                                hour: 'HH:mm'
                            }
                        },
                        grid: {
                            display: false 
                        },
                        ticks: {
                            maxTicksLimit: 20,
                        }
                    }
                }
            }
        });
    } catch (error) {
        console.error('Error creating chart:', error);
        console.error('Data type:', typeof data);
        console.error('Data:', data);
        return null;
    }
}

// Replace the old functions with wrapper functions for backward compatibility
function createDailyChart(hotelMinaData) {
    return createMP10LineChart(hotelMinaData, {
        canvasId: 'dailyChart',
        title: 'MP10 Hotel Mina[ug/m3N]',
        label: 'MP10 Hotel Mina[ug/m3N]'
    });
}

function createMonthlyChart(chacayData) {
    return createMP10LineChart(chacayData, {
        canvasId: 'monthlyChart',
        title: 'MP10 Chacay[ug/m3N]',
        label: 'MP10 Chacay[ug/m3N]'
    });
}

function createMiniTrendChart(canvasId, data) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;

    // Get the trend values from the data attribute
    const trendValues = canvas.dataset.trendValues.split(',').map(Number);

    const ctx = canvas.getContext('2d');
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['D-7', 'D-6', 'D-5', 'D-4', 'D-3', 'D-2', 'D-1'],
            datasets: [{
                data: trendValues,
                borderColor: '#6c757d',
                backgroundColor: 'rgba(108, 117, 125, 0.1)',
                fill: true,
                pointRadius: 2,
                pointBackgroundColor: '#6c757d',
                borderWidth: 1.5,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                x: {
                    display: false
                },
                y: {
                    display: false
                }
            }
        }
    });
}

function createMonthlyBarChart(seguridad_data) {
    const ctx = document.getElementById('monthlyBarChart');
    
    // Define colors for each metric
    const metricColors = {
        'CTP': 'rgba(255, 0, 0, 0.6)',  // Red
        'IF': 'rgba(0, 0, 255, 0.6)',   // Blue
        'AAP': 'rgba(0, 255, 0, 0.6)'   // Green
    };

    // Process data for each metric
    const datasets = Object.entries(metricColors).map(([metric, color]) => {
        // Filter data for this metric and create monthly values
        const monthlyValues = Array(12).fill(0);
        
        seguridad_data
            .filter(row => row.kpi === metric)
            .forEach(row => {
                // Extract month from timestamp (subtract 1 since array is 0-based)
                const month = parseInt(row.timestamp.substring(4, 6)) - 1;
                monthlyValues[month] = row.valor_real;
            });

        return {
            label: metric,
            data: monthlyValues,
            backgroundColor: color,
            borderColor: color,
            borderWidth: 1
        };
    });

    return new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'],
            datasets: datasets
        },
        options: {
            plugins: {
                legend: {
                    display: true,
                    position: 'bottom'
                }
            },
            scales: {
                x: {
                    stacked: true,
                    grid: {
                        display: false
                    },
                    ticks: {
                        rotation: 0,
                        maxRotation: 0,
                        minRotation: 0
                    }
                },
                
                y: {
                    stacked: true,
                    beginAtZero: true,
                    max: 4,
                    title: {
                        display: true,
                        text: 'Eventos'
                    },
                    grid: {
                        display: false
                    }
                }
            },
        }
    });
}

function createMP10Chart(canvasId, data, maxValue, label) {
    const ctx = document.getElementById(canvasId);
    
    // Process data to get values for the specific MP10 type
    const filteredData = data.filter(row => row.kpi === `MP10 ${label}`);
    
    // Create an array of 12 months initialized with zeros
    const monthlyValues = Array(12).fill(0);
    
    // Fill in the values from the data
    filteredData.forEach(row => {
        // Extract month from timestamp (subtract 1 since array is 0-based)
        const month = parseInt(row.timestamp.substring(4, 6)) - 1;
        monthlyValues[month] = row.valor_real;
    });

    return new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'],
            datasets: [{
                label: `MP10 ${label}`,
                data: monthlyValues,
                borderColor: 'green',
                backgroundColor: 'green',
            }]
        },
        options: {
            plugins: {
                title: {
                    display: true,
                    text: `MP10 Promedio Oficial mes ${label} [ug/m3N]`,
                    padding: {
                        bottom: 10
                    }
                },
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    min: 0,
                    max: maxValue,
                    title: {
                        display: true,
                        text: 'ug/m3N'
                    },
                    grid: {
                        display: false
                    }
                },
                x: {
                    grid: {
                        display: false
                    },
                    ticks: {
                        rotation: 0,
                        maxRotation: 0,
                        minRotation: 0
                    }
                }
            }
        }
    });
}

// Export functions for use in the template
window.createDailyChart = createDailyChart;
window.createMonthlyChart = createMonthlyChart;
window.createMonthlyBarChart = createMonthlyBarChart;
window.createMP10Chart = createMP10Chart;
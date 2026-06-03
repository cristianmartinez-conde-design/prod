const mockChartData = {
    // Datos para el gráfico de líneas
    lineChart: {
        fechas: Array.from({length: 30}, (_, i) => {
            const date = new Date();
            date.setDate(date.getDate() - i);
            return date.toISOString().split('T')[0];
        }).reverse(),
        valores: {
            real: Array.from({length: 30}, () => Math.random() * 100 + 50),
            st: Array.from({length: 30}, () => Math.random() * 100 + 50),
            ps: Array.from({length: 30}, () => Math.random() * 100 + 50)
        },
        limites: {
            ucl: 120,
            lcl: 40,
            mean: 80
        }
    },
    
    // Datos para el histograma
    histogram: {
        overview: Array.from({length: 100}, () => Math.random() * 100 + 50),
        detail: Array.from({length: 50}, () => Math.random() * 100 + 50),
        planSt: Array.from({length: 50}, () => Math.random() * 100 + 50),
        planPs: Array.from({length: 50}, () => Math.random() * 100 + 50),
        limits: {
            ucl: 120,
            lcl: 40
        }
    }
}; 
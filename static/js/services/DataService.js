class DataService {
    constructor() {
        this.cache = new Map();
        this.cacheTimeout = 5 * 60 * 1000; // 5 minutos
    }

    async fetchData(params) {
        const cacheKey = JSON.stringify(params);
        
        // Verificar caché
        if (this.cache.has(cacheKey)) {
            const cached = this.cache.get(cacheKey);
            if (Date.now() - cached.timestamp < this.cacheTimeout) {
                return cached.data;
            }
        }

        // Fetch data from server
        const response = await fetch('/api/pivot-table/data', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(params)
        });

        const data = await response.json();
        
        // Guardar en caché
        this.cache.set(cacheKey, {
            data,
            timestamp: Date.now()
        });

        return data;
    }
} 
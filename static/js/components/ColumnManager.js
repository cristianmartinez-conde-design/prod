class ColumnManager {
    constructor(config) {
        this.columns = config.columns;
        this.onChange = config.onChange;
        this.initializeUI();
    }

    initializeUI() {
        // Crear interfaz de configuración de columnas
        const container = document.createElement('div');
        container.className = 'column-manager';
        
        // Agregar funcionalidad drag & drop
        this.initializeDragAndDrop(container);
        
        // Agregar controles de visibilidad
        this.initializeVisibilityControls(container);
    }

    // ... resto de la implementación
} 
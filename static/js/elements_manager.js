class ElementsManager {
    constructor() {
        this.initializeElements();
        this.setupEventListeners();
        this.loadCounts();

        // Añadir estilos para optimizar el renderizado
        this.addStyles();
    }

    initializeElements() {
        // Cartas de Control
        this.savedControlChartsBtn = document.getElementById('savedControlChartsBtn');
        this.savedControlChartsCount = document.getElementById('savedControlChartsCount');
        
        // Series de Tiempo
        this.savedTimeSeriesBtn = document.getElementById('savedTimeSeriesBtn');
        this.savedTimeSeriesCount = document.getElementById('savedTimeSeriesCount');
        
        // Árboles de Valor
        this.savedValueTreesBtn = document.getElementById('savedValueTreesBtn');
        this.savedValueTreesCount = document.getElementById('savedValueTreesCount');
        
        // True Data (Data Streaming)
        this.savedTrueDataBtn = document.getElementById('savedTrueDataBtn');
        this.savedTrueDataCount = document.getElementById('savedTrueDataCount');
    }

    setupEventListeners() {
        if (this.savedControlChartsBtn) {
            this.savedControlChartsBtn.addEventListener('click', () => this.showSavedControlCharts());
        }
        if (this.savedTimeSeriesBtn) {
            this.savedTimeSeriesBtn.addEventListener('click', () => this.showSavedTimeSeries());
        }
        if (this.savedValueTreesBtn) {
            this.savedValueTreesBtn.addEventListener('click', () => this.showSavedValueTrees());
        }
        if (this.savedTrueDataBtn) {
            this.savedTrueDataBtn.addEventListener('click', () => this.showSavedTrueData());
        }
    }

    async loadCounts() {
        try {
            // Cargar conteo de cartas de control
            const chartsResponse = await fetch('/api/slides/saved-control-charts');
            if (chartsResponse.ok) {
                const charts = await chartsResponse.json();
                if (this.savedControlChartsCount) {
                    this.savedControlChartsCount.textContent = charts.length;
                }
            }

            // Cargar conteo de series de tiempo
            const timeSeriesResponse = await fetch('/api/time-series/list');
            if (timeSeriesResponse.ok) {
                const timeSeries = await timeSeriesResponse.json();
                if (this.savedTimeSeriesCount) {
                    this.savedTimeSeriesCount.textContent = timeSeries.length;
                }
            }
            
            // Cargar conteo de árboles de valor
            const valueTreesResponse = await fetch('/api/slides/saved-value-trees');
            if (valueTreesResponse.ok) {
                const valueTrees = await valueTreesResponse.json();
                if (this.savedValueTreesCount) {
                    this.savedValueTreesCount.textContent = valueTrees.length;
                }
            }
            
            // Cargar conteo de true data (data streaming)
            const trueDataResponse = await fetch('/api/true-data/list');
            if (trueDataResponse.ok) {
                const trueData = await trueDataResponse.json();
                if (this.savedTrueDataCount) {
                    this.savedTrueDataCount.textContent = trueData.length;
                }
            }
        } catch (error) {
            console.error('Error al cargar conteos:', error);
        }
    }

    addStyles() {
        const styles = document.createElement('style');
        styles.textContent = `
            /* Estilos específicos para los modales de gestión */
            #savedChartsModal .chart-previews,
            #savedTimeSeriesModal .chart-previews,
            #savedValueTreesModal .chart-previews {
                display: flex;
                flex-wrap: wrap;
                gap: 10px;
                padding: 10px;
                background: #f8fafc;
            }

            #savedChartsModal .preview-container,
            #savedTimeSeriesModal .preview-container,
            #savedValueTreesModal .preview-container {
                flex: 1 1 calc(50% - 10px);
                min-width: 200px;
                border: 1px solid #e5e7eb;
                border-radius: 6px;
                overflow: hidden;
                background: white;
                transition: transform 0.2s ease;
            }

            #savedChartsModal .preview-container:hover,
            #savedTimeSeriesModal .preview-container:hover,
            #savedValueTreesModal .preview-container:hover {
                transform: translateY(-2px);
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            }

            #savedChartsModal .preview-thumbnail,
            #savedTimeSeriesModal .preview-thumbnail,
            #savedValueTreesModal .preview-thumbnail {
                height: 150px;
                display: flex;
                align-items: center;
                justify-content: center;
                background: #f8fafc;
                overflow: hidden;
            }

            #savedChartsModal .preview-thumbnail img,
            #savedTimeSeriesModal .preview-thumbnail img {
                max-width: 100%;
                max-height: 100%;
                object-fit: contain;
            }
            
            /* Ajuste específico para árboles de valor */
            #savedValueTreesModal .preview-thumbnail img {
                max-width: 90%;
                max-height: 90%;
                object-fit: contain;
            }

            #savedChartsModal .preview-info,
            #savedTimeSeriesModal .preview-info,
            #savedValueTreesModal .preview-info {
                padding: 8px;
                text-align: center;
                border-top: 1px solid #e5e7eb;
                background: #f8fafc;
            }

            #savedChartsModal .no-image-placeholder,
            #savedTimeSeriesModal .no-image-placeholder,
            #savedValueTreesModal .no-image-placeholder {
                display: flex;
                align-items: center;
                justify-content: center;
                width: 100%;
                height: 100%;
                background: #f1f5f9;
                color: #94a3b8;
            }

            #savedChartsModal .no-image-placeholder i,
            #savedTimeSeriesModal .no-image-placeholder i,
            #savedValueTreesModal .no-image-placeholder i {
                font-size: 2rem;
            }

            /* Optimizaciones para el modal */
            #savedChartsModal .modal-dialog,
            #savedTimeSeriesModal .modal-dialog,
            #savedValueTreesModal .modal-dialog {
                max-width: 900px;
                margin: 1.75rem auto;
            }

            #savedChartsModal .modal-content,
            #savedTimeSeriesModal .modal-content,
            #savedValueTreesModal .modal-content {
                border-radius: 8px;
                overflow: hidden;
            }

            #savedChartsModal .modal-body,
            #savedTimeSeriesModal .modal-body,
            #savedValueTreesModal .modal-body {
                max-height: 80vh;
                overflow-y: auto;
                padding: 1.5rem;
            }
        `;
        document.head.appendChild(styles);
    }

    async showSavedControlCharts() {
        try {
            const response = await fetch('/api/slides/saved-control-charts');
            if (!response.ok) {
                throw new Error('Error al cargar cartas guardadas');
            }
            const charts = await response.json();

            // Crear el modal
            const modalHtml = `
                <div class="modal fade" id="savedChartsModal" tabindex="-1">
                    <div class="modal-dialog modal-lg">
                        <div class="modal-content">
                            <div class="modal-header">
                                <h5 class="modal-title">Mis Cartas de Control</h5>
                                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                            </div>
                            <div class="modal-body">
                                ${charts.length === 0 ? `
                                    <div class="text-center p-4">
                                        <i class="fas fa-chart-bar fa-3x text-muted mb-3"></i>
                                        <p>No hay cartas guardadas</p>
                                    </div>
                                ` : `
                                    <div class="row">
                                        ${charts.map(chart => `
                                            <div class="col-md-6 mb-3">
                                                <div class="card h-100">
                                                    <div class="card-header">
                                                        <h6 class="card-title">${chart.title}</h6>
                                                        <p class="card-text small text-muted mb-0">
                                                            KPI: ${chart.kpi}<br>
                                                            Creado: ${new Date(chart.created_at).toLocaleDateString()}
                                                        </p>
                                                    </div>
                                                    <div class="card-body p-0">
                                                        <div class="chart-previews">
                                                            ${Object.entries(chart.images).map(([type, data]) => `
                                                                <div class="preview-container">
                                                                    <div class="preview-thumbnail">
                                                                        <img src="data:image/png;base64,${data.image}" 
                                                                             alt="${data.title}"
                                                                             title="${data.title}">
                                                                    </div>
                                                                    <div class="preview-info">
                                                                        <small class="text-muted">${data.title}</small>
                                                                    </div>
                                                                </div>
                                                            `).join('')}
                                                        </div>
                                                    </div>
                                                    <div class="card-footer bg-transparent text-end">
                                                        <button class="btn btn-sm btn-danger delete-chart" 
                                                                data-chart-id="${chart.id}">
                                                            <i class="fas fa-trash me-1"></i>
                                                            Eliminar Carta
                                                        </button>
                                                    </div>
                                                </div>
                                            </div>
                                        `).join('')}
                                    </div>
                                `}
                            </div>
                        </div>
                    </div>
                </div>
            `;

            // Agregar el modal al DOM
            const modalContainer = document.createElement('div');
            modalContainer.innerHTML = modalHtml;
            document.body.appendChild(modalContainer);

            // Inicializar el modal
            const modal = new bootstrap.Modal(document.getElementById('savedChartsModal'));
            modal.show();

            // Aplicar estilos a las imágenes
            this.addStyles();

            // Event listeners para eliminar cartas
            document.querySelectorAll('.delete-chart').forEach(btn => {
                btn.addEventListener('click', async () => {
                    const chartId = btn.dataset.chartId;
                    try {
                        const result = await Swal.fire({
                            title: '¿Eliminar carta?',
                            text: 'Esta acción no se puede deshacer',
                            icon: 'warning',
                            showCancelButton: true,
                            confirmButtonColor: '#dc3545',
                            cancelButtonColor: '#6c757d',
                            confirmButtonText: 'Eliminar',
                            cancelButtonText: 'Cancelar'
                        });

                        if (result.isConfirmed) {
                            const response = await fetch(`/api/slides/saved-control-charts/${chartId}`, {
                                method: 'DELETE'
                            });

                            if (!response.ok) {
                                throw new Error('Error al eliminar la carta');
                            }

                            // Eliminar la carta del DOM con animación
                            const cardElement = btn.closest('.col-md-6');
                            cardElement.style.transition = 'all 0.3s ease';
                            cardElement.style.opacity = '0';
                            cardElement.style.transform = 'translateY(20px)';
                            
                            setTimeout(() => {
                                cardElement.remove();
                                
                                // Actualizar el contador
                                this.loadCounts();
                                
                                // Si no quedan cartas, actualizar el contenido del modal
                                const cardsContainer = document.querySelector('.modal-body .row');
                                if (!cardsContainer || cardsContainer.children.length === 0) {
                                    document.querySelector('.modal-body').innerHTML = `
                                        <div class="text-center p-4">
                                            <i class="fas fa-chart-bar fa-3x text-muted mb-3"></i>
                                            <p>No hay cartas guardadas</p>
                                        </div>
                                    `;
                                }
                            }, 300);

                            await Swal.fire({
                                icon: 'success',
                                title: 'Eliminada',
                                text: 'La carta ha sido eliminada correctamente',
                                confirmButtonText: 'Aceptar'
                            });
                        }
                    } catch (error) {
                        console.error('Error al eliminar carta:', error);
                        await Swal.fire({
                            icon: 'error',
                            title: 'Error',
                            text: 'No se pudo eliminar la carta',
                            confirmButtonText: 'Aceptar'
                        });
                    }
                });
            });

            // Limpiar modal al cerrar
            document.getElementById('savedChartsModal').addEventListener('hidden.bs.modal', () => {
                modalContainer.remove();
            });

        } catch (error) {
            console.error('Error al mostrar cartas guardadas:', error);
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'No se pudieron cargar las cartas guardadas',
                confirmButtonText: 'Aceptar'
            });
        }
    }

    async showSavedTimeSeries() {
        try {
            const response = await fetch('/api/time-series/list');
            if (!response.ok) {
                throw new Error('Error al cargar series guardadas');
            }
            const series = await response.json();

            // Crear el modal
            const modalHtml = `
                <div class="modal fade" id="savedTimeSeriesModal" tabindex="-1">
                    <div class="modal-dialog modal-lg">
                        <div class="modal-content">
                            <div class="modal-header">
                                <h5 class="modal-title">Mis Series de Tiempo</h5>
                                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                            </div>
                            <div class="modal-body">
                                ${series.length === 0 ? `
                                    <div class="text-center p-4">
                                        <i class="fas fa-chart-line fa-3x text-muted mb-3"></i>
                                        <p>No hay series guardadas</p>
                                    </div>
                                ` : `
                                    <div class="row">
                                        ${series.map(serie => `
                                            <div class="col-md-6 mb-3">
                                                <div class="card h-100">
                                                    <div class="card-header">
                                                        <h6 class="card-title">${serie.title || 'Sin título'}</h6>
                                                        <p class="card-text small text-muted mb-0">
                                                            ${serie.kpis ? `KPIs: ${serie.kpis.join(', ')}` : 'Sin KPIs'}<br>
                                                            Creado: ${new Date(serie.created_at).toLocaleDateString()}
                                                        </p>
                                                    </div>
                                                    <div class="card-body p-0">
                                                        <div class="chart-previews">
                                                            ${Object.entries(serie.charts || {}).map(([type, data]) => `
                                                                <div class="preview-container">
                                                                    <div class="preview-thumbnail">
                                                                        ${data && data.image ? `
                                                                            <img src="data:image/png;base64,${data.image}"
                                                                                 alt="${data.title || type}"
                                                                                 title="${data.title || type}">
                                                                        ` : `
                                                                            <div class="no-image-placeholder">
                                                                                <i class="fas fa-chart-line"></i>
                                                                            </div>
                                                                        `}
                                                                    </div>
                                                                    <div class="preview-info">
                                                                        <small class="text-muted">${data?.title || type}</small>
                                                                    </div>
                                                                </div>
                                                            `).join('')}
                                                        </div>
                                                    </div>
                                                    <div class="card-footer bg-transparent text-end">
                                                        <button class="btn btn-sm btn-danger delete-series" 
                                                                data-series-id="${serie.id}">
                                                            <i class="fas fa-trash me-1"></i>
                                                            Eliminar Serie
                                                        </button>
                                                    </div>
                                                </div>
                                            </div>
                                        `).join('')}
                                    </div>
                                `}
                            </div>
                        </div>
                    </div>
                </div>
            `;

            // Agregar el modal al DOM
            const modalContainer = document.createElement('div');
            modalContainer.innerHTML = modalHtml;
            document.body.appendChild(modalContainer);

            // Inicializar el modal
            const modal = new bootstrap.Modal(document.getElementById('savedTimeSeriesModal'));
            modal.show();

            // Aplicar estilos a las imágenes
            this.addStyles();

            // Event listeners para eliminar series
            document.querySelectorAll('.delete-series').forEach(btn => {
                btn.addEventListener('click', async () => {
                    const seriesId = btn.dataset.seriesId;
                    try {
                        const result = await Swal.fire({
                            title: '¿Eliminar serie?',
                            text: 'Esta acción no se puede deshacer',
                            icon: 'warning',
                            showCancelButton: true,
                            confirmButtonColor: '#dc3545',
                            cancelButtonColor: '#6c757d',
                            confirmButtonText: 'Eliminar',
                            cancelButtonText: 'Cancelar'
                        });

                        if (result.isConfirmed) {
                            const response = await fetch(`/api/time-series/${seriesId}`, {
                                method: 'DELETE'
                            });

                            if (!response.ok) {
                                throw new Error('Error al eliminar la serie');
                            }

                            // Eliminar la serie del DOM con animación
                            const cardElement = btn.closest('.col-md-6');
                            cardElement.style.transition = 'all 0.3s ease';
                            cardElement.style.opacity = '0';
                            cardElement.style.transform = 'translateY(20px)';
                            
                            setTimeout(() => {
                                cardElement.remove();
                                
                                // Actualizar el contador
                                this.loadCounts();

                                // Si no quedan series, actualizar el contenido del modal
                                const cardsContainer = document.querySelector('.modal-body .row');
                                if (!cardsContainer || cardsContainer.children.length === 0) {
                                    document.querySelector('.modal-body').innerHTML = `
                                        <div class="text-center p-4">
                                            <i class="fas fa-chart-line fa-3x text-muted mb-3"></i>
                                            <p>No hay series guardadas</p>
                                        </div>
                                    `;
                                }
                            }, 300);

                            await Swal.fire({
                                icon: 'success',
                                title: 'Eliminada',
                                text: 'La serie ha sido eliminada correctamente',
                                confirmButtonText: 'Aceptar'
                            });
                        }
                    } catch (error) {
                        console.error('Error al eliminar serie:', error);
                        await Swal.fire({
                            icon: 'error',
                            title: 'Error',
                            text: 'No se pudo eliminar la serie',
                            confirmButtonText: 'Aceptar'
                        });
                    }
                });
            });

            // Limpiar modal al cerrar
            document.getElementById('savedTimeSeriesModal').addEventListener('hidden.bs.modal', () => {
                modalContainer.remove();
            });

        } catch (error) {
            console.error('Error al mostrar series guardadas:', error);
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'No se pudieron cargar las series guardadas',
                confirmButtonText: 'Aceptar'
            });
        }
    }

    async showSavedValueTrees() {
        try {
            const response = await fetch('/api/slides/saved-value-trees');
            if (!response.ok) {
                throw new Error('Error al cargar árboles guardados');
            }
            const trees = await response.json();

            // Crear el modal
            const modalHtml = `
                <div class="modal fade" id="savedValueTreesModal" tabindex="-1">
                    <div class="modal-dialog modal-lg">
                        <div class="modal-content">
                            <div class="modal-header">
                                <h5 class="modal-title">Mis Árboles de Valor</h5>
                                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                            </div>
                            <div class="modal-body">
                                ${trees.length === 0 ? `
                                    <div class="text-center p-4">
                                        <i class="fas fa-project-diagram fa-3x text-muted mb-3"></i>
                                        <p>No hay árboles guardados</p>
                                    </div>
                                ` : `
                                    <div class="row">
                                        ${trees.map(tree => `
                                            <div class="col-md-6 mb-3">
                                                <div class="card h-100">
                                                    <div class="card-header">
                                                        <h6 class="card-title">${tree.title || 'Sin título'}</h6>
                                                        <p class="card-text small text-muted mb-0">
                                                            ${tree.description ? `Descripción: ${tree.description}` : ''}<br>
                                                            Creado: ${new Date(tree.created_at).toLocaleDateString()}
                                                        </p>
                                                    </div>
                                                    <div class="card-body p-0">
                                                        <div class="preview-container">
                                                            <div class="preview-thumbnail">
                                                                <img src="data:image/png;base64,${tree.image}"
                                                                     alt="${tree.title}"
                                                                     title="${tree.title}"
                                                                     style="max-width: 90%; max-height: 90%;">
                                                            </div>
                                                        </div>
                                                    </div>
                                                    <div class="card-footer bg-transparent text-end">
                                                        <button class="btn btn-sm btn-danger delete-tree" 
                                                                data-tree-id="${tree.id}">
                                                            <i class="fas fa-trash me-1"></i>
                                                            Eliminar Árbol
                                                        </button>
                                                    </div>
                                                </div>
                                            </div>
                                        `).join('')}
                                    </div>
                                `}
                            </div>
                        </div>
                    </div>
                </div>
            `;

            // Agregar el modal al DOM
            const modalContainer = document.createElement('div');
            modalContainer.innerHTML = modalHtml;
            document.body.appendChild(modalContainer);

            // Inicializar el modal
            const modal = new bootstrap.Modal(document.getElementById('savedValueTreesModal'));
            modal.show();

            // Aplicar estilos a las imágenes
            this.addStyles();

            // Event listeners para eliminar árboles
            document.querySelectorAll('.delete-tree').forEach(btn => {
                btn.addEventListener('click', async () => {
                    const treeId = btn.dataset.treeId;
                    try {
                        const result = await Swal.fire({
                            title: '¿Eliminar árbol?',
                            text: 'Esta acción no se puede deshacer',
                            icon: 'warning',
                            showCancelButton: true,
                            confirmButtonColor: '#dc3545',
                            cancelButtonColor: '#6c757d',
                            confirmButtonText: 'Eliminar',
                            cancelButtonText: 'Cancelar'
                        });

                        if (result.isConfirmed) {
                            const response = await fetch(`/api/slides/saved-value-trees/${treeId}`, {
                                method: 'DELETE'
                            });

                            if (!response.ok) {
                                throw new Error('Error al eliminar el árbol');
                            }

                            // Eliminar el árbol del DOM con animación
                            const cardElement = btn.closest('.col-md-6');
                            cardElement.style.transition = 'all 0.3s ease';
                            cardElement.style.opacity = '0';
                            cardElement.style.transform = 'translateY(20px)';
                            
                            setTimeout(() => {
                                cardElement.remove();
                                
                                // Actualizar el contador
                                this.loadCounts();

                                // Si no quedan árboles, actualizar el contenido del modal
                                const cardsContainer = document.querySelector('.modal-body .row');
                                if (!cardsContainer || cardsContainer.children.length === 0) {
                                    document.querySelector('.modal-body').innerHTML = `
                                        <div class="text-center p-4">
                                            <i class="fas fa-project-diagram fa-3x text-muted mb-3"></i>
                                            <p>No hay árboles guardados</p>
                                        </div>
                                    `;
                                }
                            }, 300);

                            await Swal.fire({
                                icon: 'success',
                                title: 'Eliminado',
                                text: 'El árbol ha sido eliminado correctamente',
                                confirmButtonText: 'Aceptar'
                            });
                        }
                    } catch (error) {
                        console.error('Error al eliminar árbol:', error);
                        await Swal.fire({
                            icon: 'error',
                            title: 'Error',
                            text: 'No se pudo eliminar el árbol',
                            confirmButtonText: 'Aceptar'
                        });
                    }
                });
            });

            // Limpiar modal al cerrar
            document.getElementById('savedValueTreesModal').addEventListener('hidden.bs.modal', () => {
                modalContainer.remove();
            });

        } catch (error) {
            console.error('Error al mostrar árboles guardados:', error);
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'No se pudieron cargar los árboles guardados',
                confirmButtonText: 'Aceptar'
            });
        }
    }

    async showSavedTrueData() {
        try {
            const response = await fetch('/api/true-data/list');
            if (!response.ok) {
                throw new Error('Error al cargar datos de streaming guardados');
            }
            const trueDataItems = await response.json();

            // Crear el modal
            const modalHtml = `
                <div class="modal fade" id="savedTrueDataModal" tabindex="-1">
                    <div class="modal-dialog modal-lg">
                        <div class="modal-content">
                            <div class="modal-header">
                                <h5 class="modal-title">Mis Datos de Streaming</h5>
                                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                            </div>
                            <div class="modal-body">
                                ${trueDataItems.length === 0 ? `
                                    <div class="text-center p-4">
                                        <i class="fas fa-stream fa-3x text-muted mb-3"></i>
                                        <p>No hay datos de streaming guardados</p>
                                    </div>
                                ` : `
                                    <div class="row">
                                        ${trueDataItems.map(item => `
                                            <div class="col-md-6 mb-3">
                                                <div class="card h-100">
                                                    <div class="card-header">
                                                        <h6 class="card-title">${item.title || 'Sin título'}</h6>
                                                        <p class="card-text small text-muted mb-0">
                                                            ${item.kpis ? `KPIs: ${item.kpis.join(', ')}` : 'Sin KPIs'}<br>
                                                            Creado: ${new Date(item.created_at).toLocaleDateString()}
                                                        </p>
                                                    </div>
                                                    <div class="card-body p-0">
                                                        <div class="chart-previews">
                                                            ${Object.entries(item.charts || {}).map(([type, data]) => `
                                                                <div class="preview-container">
                                                                    <div class="preview-thumbnail">
                                                                        ${data && data.image ? `
                                                                            <img src="data:image/png;base64,${data.image}"
                                                                                 alt="${data.title || type}"
                                                                                 title="${data.title || type}">
                                                                        ` : `
                                                                            <div class="no-image-placeholder">
                                                                                <i class="fas fa-stream"></i>
                                                                            </div>
                                                                        `}
                                                                    </div>
                                                                    <div class="preview-info">
                                                                        <small class="text-muted">${data?.title || type}</small>
                                                                    </div>
                                                                </div>
                                                            `).join('')}
                                                        </div>
                                                    </div>
                                                    <div class="card-footer bg-transparent text-end">
                                                        <button class="btn btn-sm btn-danger delete-true-data" 
                                                                data-true-data-id="${item.id}">
                                                            <i class="fas fa-trash me-1"></i>
                                                            Eliminar
                                                        </button>
                                                    </div>
                                                </div>
                                            </div>
                                        `).join('')}
                                    </div>
                                `}
                            </div>
                        </div>
                    </div>
                </div>
            `;

            // Agregar el modal al DOM
            const modalContainer = document.createElement('div');
            modalContainer.innerHTML = modalHtml;
            document.body.appendChild(modalContainer);

            // Inicializar el modal
            const modal = new bootstrap.Modal(document.getElementById('savedTrueDataModal'));
            modal.show();

            // Aplicar estilos a las imágenes
            this.addStyles();

            // Event listeners para eliminar elementos
            document.querySelectorAll('.delete-true-data').forEach(btn => {
                btn.addEventListener('click', async () => {
                    const trueDataId = btn.dataset.trueDataId;
                    try {
                        const result = await Swal.fire({
                            title: '¿Eliminar datos de streaming?',
                            text: 'Esta acción no se puede deshacer',
                            icon: 'warning',
                            showCancelButton: true,
                            confirmButtonColor: '#dc3545',
                            cancelButtonColor: '#6c757d',
                            confirmButtonText: 'Eliminar',
                            cancelButtonText: 'Cancelar'
                        });

                        if (result.isConfirmed) {
                            const response = await fetch(`/api/true-data/${trueDataId}`, {
                                method: 'DELETE'
                            });

                            if (!response.ok) {
                                throw new Error('Error al eliminar los datos de streaming');
                            }

                            // Eliminar el elemento del DOM con animación
                            const cardElement = btn.closest('.col-md-6');
                            cardElement.style.transition = 'all 0.3s ease';
                            cardElement.style.opacity = '0';
                            cardElement.style.transform = 'translateY(20px)';
                            
                            setTimeout(() => {
                                cardElement.remove();
                                
                                // Actualizar el contador
                                this.loadCounts();

                                // Si no quedan elementos, actualizar el contenido del modal
                                const cardsContainer = document.querySelector('.modal-body .row');
                                if (!cardsContainer || cardsContainer.children.length === 0) {
                                    document.querySelector('.modal-body').innerHTML = `
                                        <div class="text-center p-4">
                                            <i class="fas fa-stream fa-3x text-muted mb-3"></i>
                                            <p>No hay datos de streaming guardados</p>
                                        </div>
                                    `;
                                }
                            }, 300);

                            await Swal.fire({
                                icon: 'success',
                                title: 'Eliminado',
                                text: 'Los datos de streaming han sido eliminados correctamente',
                                confirmButtonText: 'Aceptar'
                            });
                        }
                    } catch (error) {
                        console.error('Error al eliminar datos de streaming:', error);
                        await Swal.fire({
                            icon: 'error',
                            title: 'Error',
                            text: 'No se pudieron eliminar los datos de streaming',
                            confirmButtonText: 'Aceptar'
                        });
                    }
                });
            });

            // Limpiar modal al cerrar
            document.getElementById('savedTrueDataModal').addEventListener('hidden.bs.modal', () => {
                modalContainer.remove();
            });

        } catch (error) {
            console.error('Error al mostrar datos de streaming guardados:', error);
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'No se pudieron cargar los datos de streaming guardados',
                confirmButtonText: 'Aceptar'
            });
        }
    }
}

// Inicializar el gestor de elementos cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', () => {
    window.elementsManager = new ElementsManager();
}); 
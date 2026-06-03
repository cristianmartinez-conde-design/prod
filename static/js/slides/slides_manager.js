class SlidesManager {
    constructor() {
        // Estado de la presentación
        this.presentation = {
            id: null,
            title: 'Nueva Presentación',
            slides: [],
            currentSlide: 0,
            user_id: null, // ID del usuario actual
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString()
        };

        // Variables de estado para controlar las actualizaciones
        this.isDragging = false;
        this.isResizing = false;
        this.saveTimeout = null;
        this.saveDelay = 2000; // 2 segundos de retraso

        // Referencias a elementos del DOM
        this.elements = {
            thumbnails: document.getElementById('slidesThumbnails'),
            currentSlide: document.getElementById('currentSlide'),
            addSlideBtn: document.getElementById('addSlideBtn'),
            newPresentationBtn: document.getElementById('newPresentationBtn'),
            openPresentationBtn: document.getElementById('openPresentationBtn'),
            savePresentationBtn: document.getElementById('savePresentationBtn'),
            presentBtn: document.getElementById('presentBtn'),
            presentationTitle: document.getElementById('presentationTitle'),
            sidebar: document.querySelector('.sidebar-menu') // Referencia al sidebar
        };

        // Caché para visualizaciones y datos
        this.cache = {
            visualizations: null,
            charts: {},
            timeSeries: null
        };
        
        // Modales
        this.modals = {};
        
        // Inicializar componentes críticos primero
        this.initEventListeners();
        this.initTitleEditing();
        
        // Verificar si hay un ID de presentación en la URL o en el template
        const urlParams = new URLSearchParams(window.location.search);
        const presentationId = urlParams.get('id') || document.getElementById('workspaceContainer')?.dataset?.presentationId;
        
        // Cargar la presentación o crear una nueva
        if (presentationId) {
            console.log('Cargando presentación:', presentationId);
            this.loadPresentation(presentationId);
        } else {
            console.log('Creando nueva presentación');
            this.createNewPresentation();
        }

        // Inicializar componentes no críticos de forma diferida
        setTimeout(() => {
            this.initSidebarMenu();
            
            // Inicializar modales
            const timeSeriesModalElement = document.getElementById('selectTimeSeriesModal');
            if (timeSeriesModalElement) {
                this.timeSeriesModal = new bootstrap.Modal(timeSeriesModalElement);
            } else {
                console.warn('Modal de series de tiempo no encontrado en el DOM');
            }
            
            // Precarga de datos en segundo plano
            this.preloadCommonData();
        }, 100);

        // Añadir listener para redimensionamiento
        window.addEventListener('resize', () => {
            this.adjustSlideSize();
        });

        // Ajustar tamaño inicial después de que todo esté cargado
        window.addEventListener('load', () => {
            this.adjustSlideSize();
            
            // Inicializar interactJS después de que todo esté cargado
            setTimeout(() => {
                this.initInteractJS();
            }, 200);
        });

        // Configurar el escalado del lienzo
        this.handleCanvasScaling();
    }

    initEventListeners() {
        // Botones principales
        this.elements.addSlideBtn.addEventListener('click', () => this.addSlide());
        this.elements.newPresentationBtn.addEventListener('click', () => this.createNewPresentation());
        this.elements.openPresentationBtn.addEventListener('click', () => this.openPresentation());
        this.elements.savePresentationBtn.addEventListener('click', () => this.savePresentation());
        this.elements.presentBtn.addEventListener('click', () => this.startPresentation());

        // Eventos de inserción directa (sin modal)
        document.querySelectorAll('.toolbar-insert-item').forEach(item => {
            item.addEventListener('click', async (e) => {
                e.preventDefault();
                const type = e.currentTarget.dataset.type;
                await this.insertComponent(type);
            });
        });
        
        // Eventos para cambiar el fondo con presets de imágenes
        document.getElementById('bgPortadaBtn')?.addEventListener('click', () => {
            this.changeSlideBackground('image', '/static/img/Portada.jpg');
        });
        
        document.getElementById('bgIndiceBtn')?.addEventListener('click', () => {
            this.changeSlideBackground('image', '/static/img/Indice.jpg');
        });
        
        document.getElementById('bgContenidoABtn')?.addEventListener('click', () => {
            this.changeSlideBackground('image', '/static/img/Contenido_A.jpg');
        });
        
        document.getElementById('bgContenidoBBtn')?.addEventListener('click', () => {
            this.changeSlideBackground('image', '/static/img/Contenido_B.jpg');
        });
        
        // Mantener la opción de imagen personalizada
        document.getElementById('bgImageBtn')?.addEventListener('click', () => {
            this.selectBackgroundImage();
        });
    }

    initInteractJS() {
        if (!interact) {
            console.error('interact.js no está cargado');
            return;
        }

        // Configurar interacción para componentes
        interact('.component')
            .draggable({
                inertia: true,
                modifiers: [
                    interact.modifiers.restrictRect({
                        restriction: '.slide-content',
                        endOnly: true
                    })
                ],
                autoScroll: true,
                listeners: {
                    move: event => this.dragMoveListener(event),
                    end: event => {
                        // Marcar que el arrastre ha terminado
                        this.isDragging = false;
                        // Actualizar la UI y guardar solo al finalizar el arrastre
                        this.updateUI();
                        this.savePresentation();
                    }
                }
            })
            .resizable({
                edges: { left: true, right: true, bottom: true, top: true },
                modifiers: [
                    interact.modifiers.restrictSize({
                        min: { width: 50, height: 50 }
                    }),
                    interact.modifiers.restrictEdges({
                        outer: '.slide-content'
                    })
                ],
                listeners: {
                    move: event => this.resizeMoveListener(event),
                    end: event => {
                        // Marcar que el redimensionamiento ha terminado
                        this.isResizing = false;
                        // Actualizar la UI y guardar solo al finalizar el redimensionamiento
                        this.updateUI();
                        this.savePresentation();
                    }
                }
            });

        // Agregar indicador de drop
        const dropIndicator = document.createElement('div');
        dropIndicator.className = 'drop-indicator';
        document.body.appendChild(dropIndicator);
    }

    initTitleEditing() {
        if (this.elements.presentationTitle) {
            // Hacer el título editable
            this.elements.presentationTitle.contentEditable = true;
            
            // Estilizar el título editable
            this.elements.presentationTitle.style.cursor = 'pointer';
            this.elements.presentationTitle.title = 'Haz clic para editar el título';
            
            // Manejar eventos de edición
            this.elements.presentationTitle.addEventListener('input', () => {
                this.presentation.title = this.elements.presentationTitle.innerText;
            });

            this.elements.presentationTitle.addEventListener('blur', () => {
                if (!this.elements.presentationTitle.innerText.trim()) {
                    this.elements.presentationTitle.innerText = 'Nueva Presentación';
                    this.presentation.title = 'Nueva Presentación';
                }
                this.savePresentation();
            });

            // Prevenir saltos de línea
            this.elements.presentationTitle.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    this.elements.presentationTitle.blur();
                }
            });
        }
    }

    initSidebarMenu() {
        if (!this.elements.sidebar) return;

        // Crear el elemento del menú de presentaciones
        const presentationsMenu = document.createElement('div');
        presentationsMenu.className = 'sidebar-item';
        presentationsMenu.innerHTML = `
            <a href="#" class="sidebar-link" data-bs-toggle="collapse" data-bs-target="#presentationsSubmenu">
                <i class="fas fa-presentation me-2"></i>
                <span>Mis Presentaciones</span>
                <i class="fas fa-chevron-down ms-auto"></i>
            </a>
            <div class="collapse" id="presentationsSubmenu">
                <div class="sidebar-submenu" id="userPresentationsList">
                    <div class="text-center p-3">
                        <div class="spinner-border spinner-border-sm text-primary" role="status">
                            <span class="visually-hidden">Cargando...</span>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // Crear el menú de formato de texto
        const textFormatMenu = document.createElement('div');
        textFormatMenu.className = 'sidebar-item';
        textFormatMenu.innerHTML = `
            <a href="#" class="sidebar-link" data-bs-toggle="collapse" data-bs-target="#textFormatSubmenu">
                <i class="fas fa-font me-2"></i>
                <span>Formato de Texto</span>
                <i class="fas fa-chevron-down ms-auto"></i>
            </a>
            <div class="collapse" id="textFormatSubmenu">
                <div class="sidebar-submenu p-3">
                    <div class="mb-3">
                        <label class="form-label">Tamaño de Texto</label>
                        <select class="form-select form-select-sm" id="textSizeSelect">
                            <option value="16">Normal (16px)</option>
                            <option value="20">Mediano (20px)</option>
                            <option value="24">Grande (24px)</option>
                            <option value="32">Muy Grande (32px)</option>
                            <option value="48">Título (48px)</option>
                        </select>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Color</label>
                        <input type="color" class="form-control form-control-sm" id="textColorInput" value="#000000">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Alineación</label>
                        <div class="btn-group w-100">
                            <button type="button" class="btn btn-sm btn-outline-secondary" data-align="left">
                                <i class="fas fa-align-left"></i>
                            </button>
                            <button type="button" class="btn btn-sm btn-outline-secondary" data-align="center">
                                <i class="fas fa-align-center"></i>
                            </button>
                            <button type="button" class="btn btn-sm btn-outline-secondary" data-align="right">
                                <i class="fas fa-align-right"></i>
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // Insertar los menús en el sidebar
        this.elements.sidebar.appendChild(presentationsMenu);
        this.elements.sidebar.appendChild(textFormatMenu);

        // Inicializar eventos del menú de formato
        this.initTextFormatEvents();

        // Cargar las presentaciones del usuario
        this.loadUserPresentations();
    }

    initTextFormatEvents() {
        const textSizeSelect = document.getElementById('textSizeSelect');
        const textColorInput = document.getElementById('textColorInput');
        const alignButtons = document.querySelectorAll('[data-align]');

        // Función para aplicar formato al componente de texto seleccionado
        const applyFormatToSelected = () => {
            const selectedComponent = document.querySelector('.component.selected');
            if (!selectedComponent || selectedComponent.dataset.type !== 'text') return;

            const contentEl = selectedComponent.querySelector('.component-content');
            const componentId = selectedComponent.id.replace('component-', '');
            const currentSlide = this.presentation.slides[this.presentation.currentSlide];
            const component = currentSlide.components.find(c => c.id.toString() === componentId);

            if (component) {
                // Actualizar el modelo
                component.content.fontSize = textSizeSelect.value;
                component.content.color = textColorInput.value;
                component.content.align = document.querySelector('[data-align].active')?.dataset.align || 'left';

                // Actualizar el DOM
                contentEl.style.fontSize = `${component.content.fontSize || 16}px`;
                contentEl.style.color = component.content.color;
                contentEl.style.textAlign = component.content.align;

                // Guardar cambios
                this.savePresentation();
            }
        };

        // Event listeners
        textSizeSelect.addEventListener('change', applyFormatToSelected);
        textColorInput.addEventListener('input', applyFormatToSelected);
        alignButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                alignButtons.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                applyFormatToSelected();
            });
        });

        // Actualizar controles cuando se selecciona un componente
        document.addEventListener('click', (e) => {
            const component = e.target.closest('.component');
            if (component) {
                // Remover selección previa
                document.querySelectorAll('.component').forEach(c => c.classList.remove('selected'));
                // Agregar selección al componente actual
                component.classList.add('selected');

                // Si es un componente de texto, actualizar los controles
                if (component.dataset.type === 'text') {
                    const contentEl = component.querySelector('.component-content');
                    const componentId = component.id.replace('component-', '');
                    const currentSlide = this.presentation.slides[this.presentation.currentSlide];
                    const componentData = currentSlide.components.find(c => c.id.toString() === componentId);

                    if (componentData) {
                        textSizeSelect.value = componentData.content.fontSize || '16';
                        textColorInput.value = componentData.content.color || '#000000';
                        alignButtons.forEach(btn => {
                            btn.classList.toggle('active', btn.dataset.align === componentData.content.align);
                        });
                    }
                }
            }
        });
    }

    async loadUserPresentations() {
        try {
            const response = await fetch('/api/slides/list');
            const presentations = await response.json();
            
            const presentationsList = document.getElementById('userPresentationsList');
            if (!presentationsList) return;

            if (presentations.length === 0) {
                presentationsList.innerHTML = `
                    <div class="text-muted p-3 small">
                        No hay presentaciones guardadas
                    </div>
                `;
                return;
            }

            presentationsList.innerHTML = presentations.map(p => `
                <a href="/slides/editor?id=${p.id}" class="sidebar-submenu-item">
                    <i class="fas fa-file-powerpoint me-2"></i>
                    <span class="text-truncate">${p.title}</span>
                    <small class="ms-auto text-muted">${new Date(p.updated_at).toLocaleDateString()}</small>
                </a>
            `).join('');

        } catch (error) {
            console.error('Error al cargar presentaciones:', error);
        }
    }

    dragMoveListener(event) {
        const target = event.target;
        const x = (parseFloat(target.getAttribute('data-x')) || 0) + event.dx;
        const y = (parseFloat(target.getAttribute('data-y')) || 0) + event.dy;

        // Actualizar el DOM
        target.style.transform = `translate(${x}px, ${y}px)`;
        target.setAttribute('data-x', x);
        target.setAttribute('data-y', y);

        // Actualizar el modelo de datos
        const componentId = target.id.replace('component-', '');
        const currentSlide = this.presentation.slides[this.presentation.currentSlide];
        const component = currentSlide.components.find(c => c.id.toString() === componentId);
        if (component) {
            component.position = { x, y };
            
            // No actualizar las miniaturas durante el arrastre
            // Solo programar un guardado sin actualizar la UI
            if (!this.isDragging) {
                this.isDragging = true;
            }
        }
    }

    resizeMoveListener(event) {
        const target = event.target;
        let x = (parseFloat(target.getAttribute('data-x')) || 0);
        let y = (parseFloat(target.getAttribute('data-y')) || 0);

        // Actualizar el DOM
        target.style.width = event.rect.width + 'px';
        target.style.height = event.rect.height + 'px';

        x += event.deltaRect.left;
        y += event.deltaRect.top;

        target.style.transform = `translate(${x}px, ${y}px)`;
        target.setAttribute('data-x', x);
        target.setAttribute('data-y', y);

        // Actualizar el modelo de datos
        const componentId = target.id.replace('component-', '');
        const currentSlide = this.presentation.slides[this.presentation.currentSlide];
        const component = currentSlide.components.find(c => c.id.toString() === componentId);
        if (component) {
            component.position = { x, y };
            component.size = {
                width: event.rect.width,
                height: event.rect.height
            };
            
            // No actualizar las miniaturas durante el redimensionamiento
            // Solo programar un guardado sin actualizar la UI
            if (!this.isResizing) {
                this.isResizing = true;
            }
        }
    }

    async loadPresentation(presentationId) {
        try {
            // Mostrar indicador de carga
            const loadingToast = Swal.mixin({
                toast: true,
                position: 'top-end',
                showConfirmButton: false,
                timer: 10000,
                timerProgressBar: true,
                didOpen: (toast) => {
                    toast.addEventListener('mouseenter', Swal.stopTimer)
                    toast.addEventListener('mouseleave', Swal.resumeTimer)
                }
            });
            
            loadingToast.fire({
                icon: 'info',
                title: 'Cargando presentación...'
            });
            
            // Usar AbortController para limitar el tiempo de espera
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 8000);
            
            const response = await fetch(`/api/slides/presentation/${presentationId}`, {
                signal: controller.signal,
                headers: {
                    'Accept': 'application/json',
                    'Cache-Control': 'no-cache'
                }
            });
            
            clearTimeout(timeoutId);
            
            if (!response.ok) {
                throw new Error(`Error al cargar la presentación: ${response.status} ${response.statusText}`);
            }
            
            const presentation = await response.json();
            this.presentation = presentation;
            
            // Asegurar que siempre se seleccione la primera slide
            this.presentation.currentSlide = 0;
            
            // Cerrar el indicador de carga
            Swal.close();
            
            // Actualizar la UI de forma diferida para mejorar la percepción de velocidad
            setTimeout(() => {
                this.updateUI();
                
                // Actualizar la URL con el ID de la presentación
                const newUrl = new URL(window.location.href);
                newUrl.searchParams.set('id', presentationId);
                window.history.pushState({}, '', newUrl);
                
                // Mostrar mensaje de éxito
                this.showSuccess('Presentación cargada correctamente');
            }, 100);
            
        } catch (error) {
            console.error('Error:', error);
            
            // Cerrar cualquier indicador de carga
            Swal.close();
            
            // Mostrar error específico
            if (error.name === 'AbortError') {
                this.showError('La carga de la presentación tomó demasiado tiempo. Por favor, intente nuevamente.');
            } else {
                this.showError(`Error al cargar la presentación: ${error.message}`);
            }
            
            // Crear una nueva presentación como fallback
            this.createNewPresentation();
        }
    }

    createNewPresentation() {
        // Limpiar la URL
        const newUrl = new URL(window.location.href);
        newUrl.searchParams.delete('id');
        window.history.pushState({}, '', newUrl);

        this.presentation = {
            id: null,
            title: 'Nueva Presentación',
            slides: [],
            currentSlide: 0
        };
        this.addSlide(); // Agregar primer slide
        this.updateUI();
    }

    addSlide() {
        const slide = {
            id: Date.now(),
            components: [],
            background: {
                type: 'color',
                value: '#ffffff' // Color blanco por defecto
            }
        };
        this.presentation.slides.push(slide);
        this.presentation.currentSlide = this.presentation.slides.length - 1;
        this.updateUI();
    }

    updateUI() {
        // Actualizar el título
        if (this.elements.presentationTitle) {
            this.elements.presentationTitle.innerText = this.presentation.title;
        }
        
        // Actualizar las miniaturas
        this.updateThumbnails();
        
        // Actualizar el slide actual
        this.updateCurrentSlide();
        
        // Forzar el centrado del lienzo
        this.forceSlideCenter();
    }

    // Método para forzar el centrado del lienzo sin afectar a los componentes
    forceSlideCenter() {
        const slideContent = document.querySelector('.slide-content');
        const slideContainer = document.querySelector('.slide-container');
        
        if (!slideContent || !slideContainer) return;
        
        // Asegurar que el contenedor tenga las propiedades correctas
        slideContainer.style.display = 'flex';
        slideContainer.style.alignItems = 'center';
        slideContainer.style.justifyContent = 'center';
        
        // Centrar el lienzo usando posicionamiento absoluto
        slideContent.style.position = 'absolute';
        slideContent.style.top = '50%';
        slideContent.style.left = '50%';
        
        // Calcular la escala actual
        const computedStyle = window.getComputedStyle(slideContent);
        const transformMatrix = computedStyle.transform;
        let scale = 1;
        
        // Extraer la escala de la matriz de transformación
        if (transformMatrix && transformMatrix !== 'none') {
            const matrixValues = transformMatrix.match(/matrix\((.+)\)/);
            if (matrixValues && matrixValues[1]) {
                const values = matrixValues[1].split(', ');
                if (values.length >= 1) {
                    scale = parseFloat(values[0]);
                }
            }
        }
        
        // Aplicar transformación para centrar y escalar
        slideContent.style.transform = `translate(-50%, -50%) scale(${scale})`;
        slideContent.style.transformOrigin = 'center';
        
        // Asegurar que el contenedor de componentes no herede la transformación
        const componentsContainer = slideContent.querySelector('.components-container');
        if (componentsContainer) {
            componentsContainer.style.transform = 'none';
        }
    }

    // Método para aplicar el fondo a una diapositiva
    applySlideBackground(slide, slideElement) {
        if (!slide.background) {
            // Si no hay fondo definido, usar blanco por defecto
            slideElement.style.backgroundColor = '#ffffff';
            slideElement.style.backgroundImage = 'none';
            return;
        }
        
        if (slide.background.type === 'color') {
            slideElement.style.backgroundColor = slide.background.value;
            slideElement.style.backgroundImage = 'none';
        } else if (slide.background.type === 'image') {
            // Verificar si es una URL o un base64
            const imageUrl = slide.background.value.startsWith('data:') 
                ? slide.background.value 
                : slide.background.value;
                
            slideElement.style.backgroundImage = `url(${imageUrl})`;
            slideElement.style.backgroundSize = 'cover';
            slideElement.style.backgroundPosition = 'center';
            slideElement.style.backgroundColor = '#ffffff'; // Color de fondo por defecto
        }
    }

    createComponentElement(component) {
        const el = document.createElement('div');
        el.id = `component-${component.id}`;
        el.className = 'component';
        el.dataset.type = component.type;
        
        // Asegurarnos de que component.position existe y tiene valores válidos
        if (!component.position) {
            component.position = { x: 0, y: 0 };
        }
        
        // Posicionar el componente usando transform para mejor rendimiento
        el.style.transform = `translate(${component.position.x}px, ${component.position.y}px)`;
        
        // Guardar la posición como atributos para interact.js
        el.setAttribute('data-x', component.position.x);
        el.setAttribute('data-y', component.position.y);
        
        // Asegurarnos de que component.size existe y tiene valores válidos
        if (!component.size) {
            component.size = { width: 300, height: 200 };
        }
        
        el.style.width = `${component.size.width}px`;
        el.style.height = `${component.size.height}px`;
        
        // Crear el contenido
        const contentEl = document.createElement('div');
        contentEl.className = 'component-content';
        
        // Configurar el contenido según el tipo
        switch (component.type) {
            case 'text':
                contentEl.contentEditable = true;
                contentEl.innerHTML = component.content.text || '';
                contentEl.style.fontSize = `${component.content.fontSize || 16}px`;
                contentEl.style.color = component.content.color || '#000000';
                contentEl.style.textAlign = component.content.align || 'left';
                contentEl.style.backgroundColor = component.content.backgroundColor || 'rgba(255, 255, 255, 0.7)';
                contentEl.style.borderRadius = '4px';
                contentEl.style.padding = '8px';
                
                // Evento para guardar cambios de texto
                contentEl.addEventListener('blur', () => {
                    component.content.text = contentEl.innerHTML;
                    this.savePresentation();
                });
                
                // Evento para mostrar la barra de formato
                contentEl.addEventListener('dblclick', (e) => {
                    e.stopPropagation();
                    this.handleTextEdit(el);
                });
                break;
                
            case 'image':
                // Verificar si la URL ya tiene el prefijo data:
                let imageUrl = component.content.url;
                
                // Usar div con background-image en lugar de img para mayor compatibilidad
                const imgContainer = document.createElement('div');
                imgContainer.style.width = '100%';
                imgContainer.style.height = '100%';
                imgContainer.style.backgroundImage = `url(${imageUrl})`;
                imgContainer.style.backgroundSize = 'contain';
                imgContainer.style.backgroundPosition = 'center';
                imgContainer.style.backgroundRepeat = 'no-repeat';
                contentEl.appendChild(imgContainer);
                break;
                
            case 'control_chart':
                // Verificar si la imagen ya tiene el prefijo data:image
                let chartImageUrl = component.content.chart_image;
                if (!chartImageUrl.startsWith('data:')) {
                    chartImageUrl = `data:image/png;base64,${chartImageUrl}`;
                }
                
                // Usar div con background-image en lugar de img para mayor compatibilidad
                const chartContainer = document.createElement('div');
                chartContainer.style.width = '100%';
                chartContainer.style.height = '100%';
                chartContainer.style.backgroundImage = `url(${chartImageUrl})`;
                chartContainer.style.backgroundSize = 'contain';
                chartContainer.style.backgroundPosition = 'center';
                chartContainer.style.backgroundRepeat = 'no-repeat';
                contentEl.appendChild(chartContainer);
                break;
                
            case 'time_series':
                // Verificar si la imagen ya tiene el prefijo data:image
                let tsImageUrl = component.content.chart_image;
                if (!tsImageUrl.startsWith('data:')) {
                    tsImageUrl = `data:image/png;base64,${tsImageUrl}`;
                }
                
                // Usar div con background-image en lugar de img para mayor compatibilidad
                const timeSeriesContainer = document.createElement('div');
                timeSeriesContainer.style.width = '100%';
                timeSeriesContainer.style.height = '100%';
                timeSeriesContainer.style.backgroundImage = `url(${tsImageUrl})`;
                timeSeriesContainer.style.backgroundSize = 'contain';
                timeSeriesContainer.style.backgroundPosition = 'center';
                timeSeriesContainer.style.backgroundRepeat = 'no-repeat';
                contentEl.appendChild(timeSeriesContainer);
                break;
                
            case 'value_tree':
                if (component.content.image) {
                    // Verificar si la imagen ya tiene el prefijo data:image
                    let treeImageUrl = component.content.image;
                    if (!treeImageUrl.startsWith('data:')) {
                        treeImageUrl = `data:image/png;base64,${treeImageUrl}`;
                    }
                    
                    // Usar div con background-image en lugar de img para mayor compatibilidad
                    const treeContainer = document.createElement('div');
                    treeContainer.style.width = '100%';
                    treeContainer.style.height = '100%';
                    treeContainer.style.backgroundImage = `url(${treeImageUrl})`;
                    treeContainer.style.backgroundSize = 'contain';
                    treeContainer.style.backgroundPosition = 'center';
                    treeContainer.style.backgroundRepeat = 'no-repeat';
                    contentEl.appendChild(treeContainer);
                }
                break;
                
            case 'true_data':
                if (component.content.chart_image) {
                    // Verificar si la imagen ya tiene el prefijo data:image
                    let tdImageUrl = component.content.chart_image;
                    if (!tdImageUrl.startsWith('data:')) {
                        tdImageUrl = `data:image/png;base64,${tdImageUrl}`;
                    }
                    
                    // Usar div con background-image en lugar de img para mayor compatibilidad
                    const trueDataContainer = document.createElement('div');
                    trueDataContainer.style.width = '100%';
                    trueDataContainer.style.height = '100%';
                    trueDataContainer.style.backgroundImage = `url(${tdImageUrl})`;
                    trueDataContainer.style.backgroundSize = 'contain';
                    trueDataContainer.style.backgroundPosition = 'center';
                    trueDataContainer.style.backgroundRepeat = 'no-repeat';
                    contentEl.appendChild(trueDataContainer);
                } else {
                    contentEl.innerHTML = `
                        <div class="chart-placeholder">
                            <i class="fas fa-stream"></i>
                            <span>Datos de Streaming no disponibles</span>
                        </div>
                    `;
                }
                break;
                
            case 'true_data_metrics':
                // Crear un contenedor para las métricas combinadas
                const metricsContainer = document.createElement('div');
                metricsContainer.style.width = '100%';
                metricsContainer.style.height = '100%';
                metricsContainer.style.display = 'flex';
                metricsContainer.style.flexDirection = 'column';
                
                // Título
                const metricsTitle = document.createElement('div');
                metricsTitle.style.textAlign = 'center';
                metricsTitle.style.fontWeight = 'bold';
                metricsTitle.style.marginBottom = '10px';
                metricsTitle.textContent = component.content.title || 'Métricas';
                metricsContainer.appendChild(metricsTitle);
                
                // Contenedor para las imágenes
                const imagesContainer = document.createElement('div');
                imagesContainer.style.display = 'flex';
                imagesContainer.style.flex = '1';
                imagesContainer.style.width = '100%';
                
                // Histograma
                const histContainer = document.createElement('div');
                histContainer.style.flex = '1';
                histContainer.style.marginRight = '5px';
                
                const histTitle = document.createElement('div');
                histTitle.style.textAlign = 'center';
                histTitle.style.fontSize = '0.9em';
                histTitle.style.marginBottom = '5px';
                histTitle.textContent = component.content.histogram.title || 'Histograma';
                histContainer.appendChild(histTitle);
                
                // Verificar si la imagen ya tiene el prefijo data:image
                let histImageUrl = component.content.histogram.image;
                if (!histImageUrl.startsWith('data:')) {
                    histImageUrl = `data:image/png;base64,${histImageUrl}`;
                }
                
                // Usar div con background-image para el histograma
                const histImgContainer = document.createElement('div');
                histImgContainer.style.width = '100%';
                histImgContainer.style.height = 'calc(100% - 20px)';
                histImgContainer.style.backgroundImage = `url(${histImageUrl})`;
                histImgContainer.style.backgroundSize = 'contain';
                histImgContainer.style.backgroundPosition = 'center';
                histImgContainer.style.backgroundRepeat = 'no-repeat';
                histContainer.appendChild(histImgContainer);
                
                // Boxplot
                const boxContainer = document.createElement('div');
                boxContainer.style.flex = '1';
                boxContainer.style.marginLeft = '5px';
                
                const boxTitle = document.createElement('div');
                boxTitle.style.textAlign = 'center';
                boxTitle.style.fontSize = '0.9em';
                boxTitle.style.marginBottom = '5px';
                boxTitle.textContent = component.content.boxplot.title || 'Boxplot';
                boxContainer.appendChild(boxTitle);
                
                // Verificar si la imagen ya tiene el prefijo data:image
                let boxImageUrl = component.content.boxplot.image;
                if (!boxImageUrl.startsWith('data:')) {
                    boxImageUrl = `data:image/png;base64,${boxImageUrl}`;
                }
                
                // Usar div con background-image para el boxplot
                const boxImgContainer = document.createElement('div');
                boxImgContainer.style.width = '100%';
                boxImgContainer.style.height = 'calc(100% - 20px)';
                boxImgContainer.style.backgroundImage = `url(${boxImageUrl})`;
                boxImgContainer.style.backgroundSize = 'contain';
                boxImgContainer.style.backgroundPosition = 'center';
                boxImgContainer.style.backgroundRepeat = 'no-repeat';
                boxContainer.appendChild(boxImgContainer);
                
                imagesContainer.appendChild(histContainer);
                imagesContainer.appendChild(boxContainer);
                metricsContainer.appendChild(imagesContainer);
                
                contentEl.appendChild(metricsContainer);
                break;
        }

        el.appendChild(contentEl);

        // Añadir manija de control
        const handleEl = document.createElement('div');
        handleEl.className = 'component-handle';
        handleEl.innerHTML = `
            <span class="handle-button" data-action="edit"><i class="fas fa-edit"></i></span>
            <span class="handle-button" data-action="delete"><i class="fas fa-trash"></i></span>
        `;

        // Eventos de la manija
        handleEl.querySelector('[data-action="edit"]').addEventListener('click', (e) => {
            e.stopPropagation();
            if (component.type === 'text') {
                contentEl.focus();
            } else {
                this.editComponent(component);
            }
        });

        handleEl.querySelector('[data-action="delete"]').addEventListener('click', (e) => {
            e.stopPropagation();
            Swal.fire({
                title: '¿Eliminar elemento?',
                text: 'Esta acción no se puede deshacer',
                icon: 'warning',
                showCancelButton: true,
                confirmButtonColor: '#dc3545',
                cancelButtonColor: '#6c757d',
                confirmButtonText: 'Eliminar',
                cancelButtonText: 'Cancelar'
            }).then((result) => {
                if (result.isConfirmed) {
                    this.deleteComponent(component);
                    this.savePresentation();
                }
            });
        });

        // Evento para selección de componente
        el.addEventListener('click', (e) => {
            e.stopPropagation();
            document.querySelectorAll('.component').forEach(c => c.classList.remove('selected'));
            el.classList.add('selected');
        });

        el.appendChild(handleEl);
        return el;
    }

    updateThumbnails() {
        if (!this.elements.thumbnails) return;
        
        // Limpiar las miniaturas existentes
        this.elements.thumbnails.innerHTML = '';
        
        // Generar nuevas miniaturas para cada slide
        this.presentation.slides.forEach((slide, index) => {
            const thumbnail = this.generateThumbnail(slide, index);
            
            // Marcar la slide actual como activa
            if (index === this.presentation.currentSlide) {
                thumbnail.classList.add('active');
            }
            
            // Agregar evento de clic para cambiar de slide
            thumbnail.addEventListener('click', () => {
                this.presentation.currentSlide = index;
                this.updateUI();
            });
            
            this.elements.thumbnails.appendChild(thumbnail);
        });
    }

    async insertComponent(type) {
        switch (type) {
            case 'text':
                this.insertText();
                break;
            case 'image':
                await this.handleImageUpload();
                break;
            case 'control_chart':
                await this.handleControlChartSelection();
                break;
            case 'time_series':
                await this.handleTimeSeriesSelection();
                break;
            case 'value_tree':
                await this.handleValueTreeSelection();
                break;
            case 'true_data':
                await this.handleTrueDataSelection();
                break;
        }
    }

    async handleTimeSeriesSelection() {
        try {
            // Mostrar indicador de carga
            Swal.fire({
                title: 'Cargando...',
                text: 'Preparando series de tiempo',
                allowOutsideClick: false,
                didOpen: () => {
                    Swal.showLoading();
                }
            });
            
            // Verificar si ya tenemos datos en caché
            if (!this.cache.timeSeries) {
                try {
                    // Aumentar el timeout a 15 segundos y agregar reintentos
                    let maxRetries = 2;
                    let currentRetry = 0;
                    let success = false;
                    
                    while (!success && currentRetry <= maxRetries) {
                try {
                    // Usar Promise con timeout para evitar esperas infinitas
                    const controller = new AbortController();
                            const timeoutId = setTimeout(() => controller.abort(), 15000); // Aumentado a 15 segundos
                            
                            console.log(`Intento ${currentRetry + 1}/${maxRetries + 1} de cargar series de tiempo...`);
                    
                    const response = await fetch('/api/time-series/list', {
                        signal: controller.signal,
                        headers: {
                            'Accept': 'application/json',
                            'Cache-Control': 'no-cache'
                        }
                    });
                    
                    clearTimeout(timeoutId);
                    
                    if (!response.ok) {
                        throw new Error(`Error HTTP: ${response.status} ${response.statusText}`);
                    }
                    
                    // Guardar en caché para futuras consultas
                    this.cache.timeSeries = await response.json();
                    console.log('Series de tiempo precargadas en caché');
                            success = true;
                        } catch (error) {
                            currentRetry++;
                            console.warn(`Intento ${currentRetry}/${maxRetries + 1} fallido:`, error);
                            
                            // Si no es el último intento, esperar antes de reintentar
                            if (currentRetry <= maxRetries) {
                                console.log(`Esperando 1 segundo antes de reintentar...`);
                                await new Promise(resolve => setTimeout(resolve, 1000));
                            } else {
                                throw error; // Propagar el error después del último intento
                            }
                        }
                    }
                } catch (error) {
                    Swal.close();
                    console.error('Error al cargar series de tiempo:', error);
                    
                    // Mensaje de error más descriptivo según el tipo de error
                    let errorMessage = 'No se pudieron cargar las series de tiempo. Intente nuevamente más tarde.';
                    
                    if (error.name === 'AbortError') {
                        errorMessage = 'La carga de series de tiempo tomó demasiado tiempo. El servidor podría estar ocupado.';
                    } else if (error.message.includes('NetworkError') || error.message.includes('Failed to fetch')) {
                        errorMessage = 'Error de conexión. Verifique su conexión a internet e intente nuevamente.';
                    }
                    
                    Swal.fire({
                        icon: 'error',
                        title: 'Error de carga',
                        text: errorMessage,
                        confirmButtonText: 'Reintentar',
                        showCancelButton: true,
                        cancelButtonText: 'Cancelar'
                    }).then((result) => {
                        if (result.isConfirmed) {
                            // Reintentar la carga
                            this.handleTimeSeriesSelection();
                        }
                    });
                    
                    return;
                }
            }
            
            // Cerrar indicador de carga
            Swal.close();
            
            // Usar los datos en caché
            const series = this.cache.timeSeries;
            
            // Verificar si hay series disponibles
            if (!series || series.length === 0) {
                this.showError('No hay series de tiempo disponibles');
                return;
            }

            const timeSeriesList = document.getElementById('timeSeriesList');
            if (!timeSeriesList) {
                this.showError('Error en la interfaz: No se encontró el contenedor de series');
                return;
            }
            
            timeSeriesList.innerHTML = '';

            // Renderizar las series por lotes para mejor rendimiento
            const batchSize = 5;
            const totalSeries = series.length;
            
            const renderBatch = (startIndex) => {
                const fragment = document.createDocumentFragment();
                const endIndex = Math.min(startIndex + batchSize, totalSeries);
                
                for (let i = startIndex; i < endIndex; i++) {
                    const serie = series[i];
                    const item = document.createElement('div');
                    item.className = 'list-group-item';
                    item.innerHTML = `
                        <h6 class="mb-1">${serie.title}</h6>
                        <p class="mb-1">KPIs: ${serie.kpis ? serie.kpis.join(', ') : 'No definidos'}</p>
                        <small>Creado: ${new Date(serie.created_at).toLocaleDateString()}</small>
                    `;

                    item.addEventListener('click', () => this.showTimeSeriesPreview(serie));
                    fragment.appendChild(item);
                }
                
                timeSeriesList.appendChild(fragment);
                
                // Renderizar el siguiente lote si hay más
                if (endIndex < totalSeries) {
                    setTimeout(() => renderBatch(endIndex), 10);
                }
            };
            
            // Iniciar renderizado por lotes
            renderBatch(0);

            // Mostrar el modal
            if (this.timeSeriesModal) {
                this.timeSeriesModal.show();
            } else {
                this.showError('Error: Modal no inicializado correctamente');
            }
        } catch (error) {
            console.error('Error:', error);
            Swal.close();
            this.showError('Error al cargar las series de tiempo');
        }
    }

    async showTimeSeriesPreview(serie) {
        const previewContainer = document.getElementById('timeSeriesPreview');
        const imagesContainer = document.getElementById('timeSeriesImages');
        
        previewContainer.classList.remove('d-none');
        imagesContainer.innerHTML = '';

        // Verificar si hay imágenes disponibles
        if (!serie.charts || Object.keys(serie.charts).length === 0) {
            imagesContainer.innerHTML = `
                <div class="alert alert-warning">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    No hay imágenes disponibles para esta serie de tiempo.
                </div>
            `;
            return;
        }

        // Crear un fragmento para mejor rendimiento
        const fragment = document.createDocumentFragment();
        
        // Procesar cada imagen
        Object.entries(serie.charts).forEach(([type, data]) => {
            // Verificar que la imagen tenga datos válidos
            if (!data || !data.image) {
                console.warn(`Imagen de tipo ${type} sin datos`);
                return;
            }
            
            // Generar un timestamp único para evitar problemas de caché
            const timestamp = new Date().getTime();
            
            // Crear el contenedor de la tarjeta
            const card = document.createElement('div');
            card.className = 'chart-preview-card';
            card.style.cursor = 'pointer';
            card.style.border = '1px solid #dee2e6';
            card.style.borderRadius = '8px';
            card.style.overflow = 'hidden';
            card.style.marginBottom = '1rem';
            card.style.transition = 'transform 0.2s ease, box-shadow 0.2s ease';
            
            // Efecto hover
            card.addEventListener('mouseenter', () => {
                card.style.transform = 'translateY(-2px)';
                card.style.boxShadow = '0 4px 6px rgba(0,0,0,0.1)';
            });
            
            card.addEventListener('mouseleave', () => {
                card.style.transform = 'translateY(0)';
                card.style.boxShadow = 'none';
            });
            
            // Crear el contenedor de la imagen
            const imageContainer = document.createElement('div');
            imageContainer.style.height = '200px';
            imageContainer.style.display = 'flex';
            imageContainer.style.alignItems = 'center';
            imageContainer.style.justifyContent = 'center';
            imageContainer.style.background = '#f8fafc';
            imageContainer.style.padding = '1rem';
            
            // Verificar si la imagen ya tiene el prefijo data:image
            let imageUrl = data.image;
            if (!imageUrl.startsWith('data:')) {
                imageUrl = `data:image/png;base64,${imageUrl}`;
            }
            
            // Usar div con background-image en lugar de img para mayor compatibilidad
            const imageDiv = document.createElement('div');
            imageDiv.style.width = '90%';
            imageDiv.style.height = '90%';
            imageDiv.style.backgroundImage = `url('${imageUrl}?t=${timestamp}')`;
            imageDiv.style.backgroundSize = 'contain';
            imageDiv.style.backgroundPosition = 'center';
            imageDiv.style.backgroundRepeat = 'no-repeat';
            
            imageContainer.appendChild(imageDiv);
            
            // Crear el pie de la tarjeta
            const cardFooter = document.createElement('div');
            cardFooter.className = 'card-body';
            cardFooter.style.padding = '1rem';
            cardFooter.style.backgroundColor = '#f8fafc';
            cardFooter.style.borderTop = '1px solid #dee2e6';
            
            // Título y botón
            cardFooter.innerHTML = `
                <h6 class="card-title text-center mb-2">${data.title || type}</h6>
                <div class="text-center">
                    <button class="btn btn-sm btn-primary add-series-btn">
                        <i class="fas fa-plus me-1"></i> Agregar
                    </button>
            </div>
            `;

            // Ensamblar la tarjeta
            card.appendChild(imageContainer);
            card.appendChild(cardFooter);
            
            // Agregar evento para insertar la serie
            const addButton = cardFooter.querySelector('.add-series-btn');
            addButton.addEventListener('click', () => {
                this.insertTimeSeries(serie.id, type);
                this.timeSeriesModal.hide();
            });

            // También permitir hacer clic en toda la tarjeta
            card.addEventListener('click', (e) => {
                // Evitar que se active si se hizo clic en el botón
                if (!e.target.closest('.add-series-btn')) {
                    this.insertTimeSeries(serie.id, type);
                    this.timeSeriesModal.hide();
                }
            });
            
            // Agregar la tarjeta al fragmento
            fragment.appendChild(card);
        });
        
        // Agregar todo al contenedor
        imagesContainer.appendChild(fragment);
    }

    async insertTimeSeries(seriesId, imageType) {
        try {
            // Mostrar indicador de carga
            Swal.fire({
                title: 'Cargando...',
                text: 'Agregando serie de tiempo a la presentación',
                allowOutsideClick: false,
                didOpen: () => {
                    Swal.showLoading();
                }
            });
            
            // Contador de intentos
            let attempts = 0;
            const maxAttempts = 2;
            
            const tryFetch = async () => {
                attempts++;
                
                try {
                    // Usar AbortController para limitar el tiempo de espera
                    const controller = new AbortController();
                    const timeoutId = setTimeout(() => controller.abort(), 15000);
                    
                    const response = await fetch(`/api/time-series/${seriesId}`, {
                        signal: controller.signal,
                        headers: {
                            'Accept': 'application/json',
                            'Cache-Control': 'no-cache, no-store, must-revalidate',
                            'Pragma': 'no-cache',
                            'Expires': '0'
                        }
                    });
                    
                    clearTimeout(timeoutId);
                    
            if (!response.ok) {
                throw new Error('Error al cargar la serie de tiempo');
            }
                    
            const series = await response.json();

            const chartData = series.charts[imageType];
            if (!chartData) {
                throw new Error('Tipo de gráfico no encontrado');
            }
                    
                    // Verificar que la imagen tenga datos válidos
                    if (!chartData.image || typeof chartData.image !== 'string' || chartData.image.trim() === '') {
                        throw new Error('La imagen de la serie está vacía o no es válida');
                    }

            const component = {
                id: Date.now(), // Generar un ID único
                type: 'time_series',
                content: {
                    seriesId: seriesId,
                    imageType: imageType,
                    title: chartData.title,
                    chart_image: chartData.image
                },
                position: { x: 50, y: 50 },
                size: { width: 400, height: 300 }
            };

            // Añadir el componente a la slide actual
            const currentSlide = this.presentation.slides[this.presentation.currentSlide];
            if (!currentSlide) {
                throw new Error('No hay slide seleccionada');
            }
            
            currentSlide.components.push(component);
                    
                    // Cerrar indicador de carga
                    Swal.close();
            
            // Renderizar el componente en el DOM
            const componentEl = this.createComponentElement(component);
            this.elements.currentSlide.appendChild(componentEl);
            
            // Actualizar miniaturas y guardar
            this.updateThumbnails();
                            this.savePresentation();
                    
                    // Mostrar mensaje de éxito
                    this.showSuccess('Serie de tiempo agregada correctamente');
                    
                    return component;
        } catch (error) {
                    console.error(`Intento ${attempts} fallido:`, error);
                    
                    // Si es un error de tiempo de espera o de red, intentar nuevamente
                    if ((error.name === 'AbortError' || error.message.includes('network') || error.message.includes('timeout')) && 
                        attempts < maxAttempts) {
                        console.log(`Reintentando (${attempts}/${maxAttempts})...`);
                        await new Promise(resolve => setTimeout(resolve, 1000));
                        return await tryFetch();
                    }
                    
                    throw error;
                }
            };
            
            await tryFetch();
            
        } catch (error) {
            // Cerrar indicador de carga
            Swal.close();
            
            console.error('Error:', error);
            
            // Mensaje de error más descriptivo
            let errorMessage = 'No se pudo insertar la serie de tiempo';
            
            if (error.message.includes('no encontrado')) {
                errorMessage = 'El tipo de gráfico seleccionado no existe';
            } else if (error.message.includes('vacía o no es válida')) {
                errorMessage = 'La imagen de la serie está vacía o dañada';
            } else if (error.name === 'AbortError') {
                errorMessage = 'La operación tomó demasiado tiempo. Por favor, intente nuevamente';
            }
            
            this.showError(errorMessage);
        }
    }

    renderComponent(component) {
        const componentEl = document.createElement('div');
        componentEl.className = 'component';
        componentEl.id = component.id;
        componentEl.dataset.id = component.id;
        componentEl.dataset.type = component.type;
        
        // Aplicar posición y tamaño
        componentEl.style.left = `${component.position.x}px`;
        componentEl.style.top = `${component.position.y}px`;
        componentEl.style.width = `${component.size.width}px`;
        componentEl.style.height = `${component.size.height}px`;
        
        // Crear el contenido según el tipo
        const contentEl = document.createElement('div');
        contentEl.className = 'component-content';
        
        switch (component.type) {
            case 'text':
                contentEl.innerHTML = component.content.text || '';
                contentEl.style.fontSize = `${component.content.fontSize || 16}px`;
                contentEl.style.color = component.content.color || '#000000';
                contentEl.style.backgroundColor = component.content.backgroundColor || 'transparent';
                contentEl.style.textAlign = component.content.align || 'left';
                contentEl.style.fontWeight = component.content.bold ? 'bold' : 'normal';
                contentEl.style.fontStyle = component.content.italic ? 'italic' : 'normal';
                contentEl.style.textDecoration = component.content.underline ? 'underline' : 'none';
                contentEl.contentEditable = 'true';
                contentEl.addEventListener('click', () => this.handleTextEdit(componentEl));
                break;
                
            case 'image':
                const img = document.createElement('img');
                img.src = component.content.url;
                img.alt = 'Imagen';
                img.style.width = '100%';
                img.style.height = '100%';
                img.style.objectFit = 'contain';
                contentEl.appendChild(img);
                break;
                
            case 'control_chart':
                // Usar div con background-image en lugar de img para mayor compatibilidad
                const chartContainer = document.createElement('div');
                chartContainer.style.width = '100%';
                chartContainer.style.height = '100%';
                chartContainer.style.backgroundImage = `url(data:image/png;base64,${component.content.chart_image})`;
                chartContainer.style.backgroundSize = 'contain';
                chartContainer.style.backgroundPosition = 'center';
                chartContainer.style.backgroundRepeat = 'no-repeat';
                contentEl.appendChild(chartContainer);
                break;
                
            case 'time_series':
                // Usar div con background-image en lugar de img para mayor compatibilidad
                const timeSeriesContainer = document.createElement('div');
                timeSeriesContainer.style.width = '100%';
                timeSeriesContainer.style.height = '100%';
                timeSeriesContainer.style.backgroundImage = `url(data:image/png;base64,${component.content.chart_image})`;
                timeSeriesContainer.style.backgroundSize = 'contain';
                timeSeriesContainer.style.backgroundPosition = 'center';
                timeSeriesContainer.style.backgroundRepeat = 'no-repeat';
                contentEl.appendChild(timeSeriesContainer);
                break;
                
            case 'value_tree':
                if (component.content.image) {
                    // Usar div con background-image en lugar de img para mayor compatibilidad
                    const treeContainer = document.createElement('div');
                    treeContainer.style.width = '100%';
                    treeContainer.style.height = '100%';
                    treeContainer.style.backgroundImage = `url(data:image/png;base64,${component.content.image})`;
                    treeContainer.style.backgroundSize = 'contain';
                    treeContainer.style.backgroundPosition = 'center';
                    treeContainer.style.backgroundRepeat = 'no-repeat';
                    contentEl.appendChild(treeContainer);
                }
                break;
                
            case 'true_data':
                if (component.content.chart_image) {
                    // Usar div con background-image en lugar de img para mayor compatibilidad
                    const trueDataContainer = document.createElement('div');
                    trueDataContainer.style.width = '100%';
                    trueDataContainer.style.height = '100%';
                    trueDataContainer.style.backgroundImage = `url(data:image/png;base64,${component.content.chart_image})`;
                    trueDataContainer.style.backgroundSize = 'contain';
                    trueDataContainer.style.backgroundPosition = 'center';
                    trueDataContainer.style.backgroundRepeat = 'no-repeat';
                    contentEl.appendChild(trueDataContainer);
                } else {
                    contentEl.innerHTML = `
                        <div class="chart-placeholder">
                            <i class="fas fa-stream"></i>
                            <span>Datos de Streaming no disponibles</span>
                        </div>
                    `;
                }
                break;
                
            case 'true_data_metrics':
                // Crear un contenedor para las métricas combinadas
                const metricsContainer = document.createElement('div');
                metricsContainer.style.width = '100%';
                metricsContainer.style.height = '100%';
                metricsContainer.style.display = 'flex';
                metricsContainer.style.flexDirection = 'column';
                
                // Título
                const metricsTitle = document.createElement('div');
                metricsTitle.style.textAlign = 'center';
                metricsTitle.style.fontWeight = 'bold';
                metricsTitle.style.marginBottom = '10px';
                metricsTitle.textContent = component.content.title || 'Métricas';
                metricsContainer.appendChild(metricsTitle);
                
                // Contenedor para las imágenes
                const imagesContainer = document.createElement('div');
                imagesContainer.style.display = 'flex';
                imagesContainer.style.flex = '1';
                imagesContainer.style.width = '100%';
                
                // Histograma
                    const histContainer = document.createElement('div');
                histContainer.style.flex = '1';
                histContainer.style.marginRight = '5px';
                    
                    const histTitle = document.createElement('div');
                    histTitle.style.textAlign = 'center';
                histTitle.style.fontSize = '0.9em';
                    histTitle.style.marginBottom = '5px';
                histTitle.textContent = component.content.histogram.title || 'Histograma';
                    histContainer.appendChild(histTitle);
                
                // Usar div con background-image para el histograma
                const histImgContainer = document.createElement('div');
                histImgContainer.style.width = '100%';
                histImgContainer.style.height = 'calc(100% - 20px)';
                histImgContainer.style.backgroundImage = `url(data:image/png;base64,${component.content.histogram.image})`;
                histImgContainer.style.backgroundSize = 'contain';
                histImgContainer.style.backgroundPosition = 'center';
                histImgContainer.style.backgroundRepeat = 'no-repeat';
                histContainer.appendChild(histImgContainer);
                
                // Boxplot
                    const boxContainer = document.createElement('div');
                boxContainer.style.flex = '1';
                boxContainer.style.marginLeft = '5px';
                    
                    const boxTitle = document.createElement('div');
                    boxTitle.style.textAlign = 'center';
                boxTitle.style.fontSize = '0.9em';
                    boxTitle.style.marginBottom = '5px';
                boxTitle.textContent = component.content.boxplot.title || 'Boxplot';
                boxContainer.appendChild(boxTitle);
                
                // Usar div con background-image para el boxplot
                const boxImgContainer = document.createElement('div');
                boxImgContainer.style.width = '100%';
                boxImgContainer.style.height = 'calc(100% - 20px)';
                boxImgContainer.style.backgroundImage = `url(data:image/png;base64,${component.content.boxplot.image})`;
                boxImgContainer.style.backgroundSize = 'contain';
                boxImgContainer.style.backgroundPosition = 'center';
                boxImgContainer.style.backgroundRepeat = 'no-repeat';
                boxContainer.appendChild(boxImgContainer);
                
                imagesContainer.appendChild(histContainer);
                imagesContainer.appendChild(boxContainer);
                metricsContainer.appendChild(imagesContainer);
                
                contentEl.appendChild(metricsContainer);
                break;
        }
        
        el.appendChild(contentEl);
        
        // Añadir manija de control
        const handleEl = document.createElement('div');
        handleEl.className = 'component-handle';
        handleEl.innerHTML = `
            <span class="handle-button" data-action="edit"><i class="fas fa-edit"></i></span>
            <span class="handle-button" data-action="delete"><i class="fas fa-trash"></i></span>
        `;

        // Eventos de la manija
        handleEl.querySelector('[data-action="edit"]').addEventListener('click', (e) => {
            e.stopPropagation();
            if (component.type === 'text') {
                contentEl.focus();
            } else {
            this.editComponent(component);
            }
        });

        handleEl.querySelector('[data-action="delete"]').addEventListener('click', (e) => {
            e.stopPropagation();
            Swal.fire({
                title: '¿Eliminar elemento?',
                text: 'Esta acción no se puede deshacer',
                icon: 'warning',
                showCancelButton: true,
                confirmButtonColor: '#dc3545',
                cancelButtonColor: '#6c757d',
                confirmButtonText: 'Eliminar',
                cancelButtonText: 'Cancelar'
            }).then((result) => {
                if (result.isConfirmed) {
            this.deleteComponent(component);
                    this.savePresentation();
                }
            });
        });

        // Evento para selección de componente
        el.addEventListener('click', (e) => {
            e.stopPropagation();
            document.querySelectorAll('.component').forEach(c => c.classList.remove('selected'));
            el.classList.add('selected');
        });

        el.appendChild(handleEl);
        return el;
    }

    async renderVisualization(component, container) {
        try {
            // Aquí renderizarías la visualización según su configuración
            // Por ahora solo mostraremos un placeholder
            container.innerHTML = `
                <div style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background: #f8fafc;">
                    <i class="fas fa-chart-line fa-3x text-muted"></i>
                </div>
            `;
        } catch (error) {
            console.error('Error al renderizar visualización:', error);
            container.innerHTML = '<div class="text-danger">Error al cargar visualización</div>';
        }
    }

    editComponent(component) {
        if (component.type === 'text') {
            // Obtener referencias al modal y sus elementos
            const modal = new bootstrap.Modal(document.getElementById('textEditModal'));
            const textContent = document.getElementById('textContent');
            const textStyle = document.getElementById('textStyle');
            const textSize = document.getElementById('textSize');
            const textColor = document.getElementById('textColor');
            const backgroundColor = document.getElementById('backgroundColor');
            const fontWeight = document.getElementById('fontWeight');
            const lineHeight = document.getElementById('lineHeight');
            const alignButtons = document.querySelectorAll('[data-align]');
            const decorationButtons = document.querySelectorAll('[data-decoration]');
            const customFormatOptions = document.getElementById('customFormatOptions');

            // Asegurarse de que customFormatOptions sea visible
            if (customFormatOptions) {
                customFormatOptions.style.display = 'block';
            }
            
            // Establecer valores actuales
            textContent.value = component.content.text.replace(/<[^>]*>/g, '');
            textSize.value = component.content.fontSize || '16';
            textColor.value = component.content.color || '#000000';
            backgroundColor.value = component.content.backgroundColor || '#ffffff';
            fontWeight.value = component.content.fontWeight || 'normal';
            lineHeight.value = component.content.lineHeight || '1';
            
            // Marcar el botón de alineación activo
            alignButtons.forEach(btn => {
                btn.classList.toggle('active', btn.dataset.align === (component.content.align || 'left'));
            });

            // Marcar botones de decoración activos
            const currentDecorations = component.content.decorations || [];
            decorationButtons.forEach(btn => {
                btn.classList.toggle('active', currentDecorations.includes(btn.dataset.decoration));
            });

            // Manejar alineación
            alignButtons.forEach(btn => {
                btn.onclick = () => {
                    alignButtons.forEach(b => b.classList.remove('active'));
                    btn.classList.add('active');
                };
            });

            // Manejar decoraciones
            decorationButtons.forEach(btn => {
                btn.onclick = () => {
                    btn.classList.toggle('active');
                };
            });

            // Manejar guardado
            const saveBtn = document.getElementById('saveTextBtn');
            saveBtn.onclick = () => {
                // Obtener decoraciones activas
                const activeDecorations = Array.from(decorationButtons)
                    .filter(btn => btn.classList.contains('active'))
                    .map(btn => btn.dataset.decoration);

                // Actualizar el contenido del componente
                component.content = {
                    text: textContent.value,
                    fontSize: textSize.value,
                    color: textColor.value,
                    backgroundColor: backgroundColor.value,
                    fontWeight: fontWeight.value,
                    align: document.querySelector('[data-align].active')?.dataset.align || 'left',
                    lineHeight: lineHeight.value,
                    decorations: activeDecorations
                };
                
                // Actualizar el componente en el DOM
                const componentEl = document.getElementById(`component-${component.id}`);
                if (componentEl) {
                    const contentEl = componentEl.querySelector('.component-content');
                    contentEl.innerHTML = component.content.text;
                    contentEl.style.fontSize = `${component.content.fontSize}px`;
                    contentEl.style.color = component.content.color;
                    contentEl.style.backgroundColor = component.content.backgroundColor;
                    contentEl.style.fontWeight = component.content.fontWeight;
                    contentEl.style.textAlign = component.content.align;
                    contentEl.style.lineHeight = component.content.lineHeight;
                    contentEl.style.textDecoration = activeDecorations
                        .filter(d => ['underline', 'line-through'].includes(d))
                        .join(' ');
                    contentEl.style.fontStyle = activeDecorations.includes('italic') ? 'italic' : 'normal';
                }
                
                modal.hide();
                this.savePresentation();
            };

            modal.show();
        }
    }

    deleteComponent(component) {
        const currentSlide = this.presentation.slides[this.presentation.currentSlide];
        currentSlide.components = currentSlide.components.filter(c => c.id !== component.id);
        document.getElementById(`component-${component.id}`)?.remove();
    }

    async readFileAsDataURL(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result);
            reader.onerror = reject;
            reader.readAsDataURL(file);
        });
    }

    async loadChartImages(chartId) {
        // Obtener los contenedores correctos
        const previewContainer = document.getElementById('controlChartPreview');
        const imagesContainer = document.getElementById('controlChartImages');
        
        if (!previewContainer || !imagesContainer) {
            console.error('No se encontraron los contenedores de previsualización');
            this.showError('Error en la interfaz: No se encontraron los contenedores de previsualización');
            return;
        }

        // Mostrar indicador de carga
        previewContainer.classList.remove('d-none');
        imagesContainer.innerHTML = `
            <div class="text-center p-3">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Cargando...</span>
                </div>
                <p class="mt-2">Cargando imágenes...</p>
            </div>
        `;

        // Contador de intentos
        let attempts = 0;
        const maxAttempts = 2;
        
        const loadImages = async () => {
            attempts++;
            
            try {
                // Usar AbortController para limitar el tiempo de espera
                const controller = new AbortController();
                const timeoutId = setTimeout(() => controller.abort(), 15000); // 15 segundos de timeout
                
                console.log(`Cargando carta ${chartId} (intento ${attempts}/${maxAttempts})...`);
                
                // Intentar primero con el endpoint de control-charts
                let response = await fetch(`/api/control-charts/${chartId}`, {
                    signal: controller.signal,
                    headers: {
                        'Accept': 'application/json',
                        'Cache-Control': 'no-cache, no-store, must-revalidate',
                        'Pragma': 'no-cache',
                        'Expires': '0'
                    }
                });
                
                // Si falla, intentar con el endpoint de saved-control-charts
                if (!response.ok && response.status === 404) {
                    console.log('Carta no encontrada en /api/control-charts, intentando con /api/slides/saved-control-charts');
                    response = await fetch(`/api/slides/saved-control-charts/${chartId}`, {
                        signal: controller.signal,
                        headers: {
                            'Accept': 'application/json',
                            'Cache-Control': 'no-cache, no-store, must-revalidate',
                            'Pragma': 'no-cache',
                            'Expires': '0'
                        }
                    });
                }
                
                clearTimeout(timeoutId);
                
                if (!response.ok) {
                    throw new Error(`Error al cargar la carta: ${response.status} ${response.statusText}`);
                }

                const chart = await response.json();
                console.log('Datos de la carta cargados:', chart);
                
                // Crear un objeto para almacenar las imágenes
                const images = {};
                
                // Si hay chart_image, usarla para la vista principal
                if (chart.chart_image) {
                    // Solo agregar la vista principal
                    images['main'] = {
                        image: chart.chart_image,
                        title: 'Vista Principal'
                    };
                    
                    // Agregar vistas adicionales solo si hay información específica para ellas
                    if (chart.periodoB) {
                        images['periodoB'] = {
                            image: chart.chart_image,
                            title: 'Periodo B'
                        };
                    }
                    
                    // Agregar vista de distribución
                    images['distribucion'] = {
                        image: chart.chart_image,
                        title: 'Distribución'
                    };
                }
                
                // Buscar en la estructura charts
                if (chart.charts) {
                    Object.entries(chart.charts).forEach(([key, data]) => {
                        if (data && typeof data === 'object' && data.image) {
                            images[key] = {
                                image: data.image,
                                title: data.title || this.formatChartType(key)
                            };
                        }
                    });
                }
                
                // Buscar en la estructura images
                if (chart.images) {
                    Object.entries(chart.images).forEach(([key, data]) => {
                        if (data && typeof data === 'object' && data.image) {
                            images[key] = {
                                image: data.image,
                                title: data.title || this.formatChartType(key)
                            };
                        }
                    });
                }
                
                console.log('Imágenes encontradas:', images);
                
                if (Object.keys(images).length === 0) {
                    imagesContainer.innerHTML = `
                        <div class="alert alert-warning">
                            <i class="fas fa-exclamation-triangle me-2"></i>
                            No hay imágenes disponibles para esta carta. Por favor, asegúrese de que la carta tenga imágenes generadas.
                        </div>
                        <div class="text-center mt-3">
                            <button class="btn btn-outline-secondary btn-sm" onclick="window.slidesManager.handleControlChartSelection()">
                                <i class="fas fa-arrow-left me-1"></i> Volver a la lista
                            </button>
                        </div>
                    `;
                    return;
                }
                
                // Crear la estructura HTML similar a elements_manager.js
                const cardHTML = `
                    <div class="card h-100">
                        <div class="card-header">
                            <h6 class="card-title">${chart.name || chart.title || 'Carta sin nombre'}</h6>
                            <p class="card-text small text-muted mb-0">
                                KPI: ${chart.kpi || 'No especificado'}<br>
                                Creado: ${new Date(chart.created_at).toLocaleDateString()}
                            </p>
                        </div>
                        <div class="card-body p-0">
                            <div class="chart-previews">
                                ${Object.entries(images).map(([type, data]) => `
                                    <div class="preview-container" data-type="${type}">
                                        <div class="preview-thumbnail">
                                            <img src="${data.image.startsWith('data:') ? data.image : `data:image/png;base64,${data.image}`}" 
                                                 alt="${data.title}"
                                                 title="${data.title}">
                                        </div>
                                        <div class="preview-info">
                                            <small class="text-muted">${data.title}</small>
                                        </div>
                                        <div class="card-footer bg-transparent text-center">
                                            <button class="btn btn-sm btn-primary add-chart-btn" data-type="${type}">
                                                <i class="fas fa-plus me-1"></i> Agregar
                                            </button>
                                        </div>
                                    </div>
                                `).join('')}
                            </div>
                        </div>
                    </div>
                    <div class="text-center mt-3">
                        <button class="btn btn-outline-secondary btn-sm" onclick="window.slidesManager.handleControlChartSelection()">
                            <i class="fas fa-arrow-left me-1"></i> Volver a la lista
                        </button>
                    </div>
                `;
                
                // Actualizar el contenedor
                imagesContainer.innerHTML = cardHTML;
                
                // Agregar eventos a los botones
                imagesContainer.querySelectorAll('.add-chart-btn').forEach(btn => {
                    btn.addEventListener('click', () => {
                        const type = btn.dataset.type;
                        this.insertVisualization('control_chart', chartId, type);
                    });
                });
                
                // Hacer que los contenedores de imágenes sean clickeables
                imagesContainer.querySelectorAll('.preview-container').forEach(container => {
                    container.addEventListener('click', (e) => {
                        // Solo activar si no se hizo clic en el botón
                        if (!e.target.closest('button')) {
                            const type = container.dataset.type;
                            this.insertVisualization('control_chart', chartId, type);
                        }
                    });
                });

            } catch (error) {
                console.error('Error al cargar imágenes:', error);
                
                // Si es un error de tiempo de espera o de red, intentar nuevamente
                if ((error.name === 'AbortError' || error.message.includes('agotado') || 
                     error.message.includes('network') || error.message.includes('timeout')) && 
                    attempts < maxAttempts) {
                    
                    console.log(`Reintentando carga de imágenes (${attempts}/${maxAttempts})...`);
                    imagesContainer.innerHTML = `
                        <div class="text-center p-3">
                            <div class="spinner-border text-primary" role="status">
                                <span class="visually-hidden">Cargando...</span>
                            </div>
                            <p class="mt-2">Reintentando cargar imágenes (${attempts}/${maxAttempts})...</p>
                        </div>
                    `;
                    
                    // Esperar un momento antes de reintentar
                    await new Promise(resolve => setTimeout(resolve, 1000));
                    return await loadImages();
                }
                
                // Mostrar mensaje de error
                let errorMessage = 'Error al cargar las imágenes';
                if (error.name === 'AbortError' || error.message.includes('agotado')) {
                    errorMessage = 'La carga de imágenes tomó demasiado tiempo';
                } else if (error.message.includes('404') || error.message.includes('NOT FOUND')) {
                    errorMessage = 'La carta de control no existe o ha sido eliminada';
                }
                
                imagesContainer.innerHTML = `
                    <div class="alert alert-danger">
                        <i class="fas fa-exclamation-triangle me-2"></i>
                        ${errorMessage}: ${error.message}
                    </div>
                    <div class="text-center mt-3">
                        <button class="btn btn-outline-secondary btn-sm me-2" onclick="window.slidesManager.handleControlChartSelection()">
                            <i class="fas fa-arrow-left me-1"></i> Volver a la lista
                        </button>
                        <button class="btn btn-outline-primary btn-sm" onclick="window.slidesManager.loadChartImages('${chartId}')">
                            <i class="fas fa-sync-alt me-1"></i> Reintentar
                        </button>
                    </div>
                `;
            }
        };
        
        await loadImages();
    }

    // Método auxiliar para formatear los tipos de gráficos
    formatChartType(type) {
        const typeMap = {
            'periodoA': 'Periodo A',
            'periodoB': 'Periodo B',
            'distribucion': 'Distribución',
            'estadisticas': 'Estadísticas',
            'main': 'Vista Principal',
            'histogram': 'Histograma',
            'boxplot': 'Diagrama de Caja',
            'scatter': 'Dispersión',
            'line': 'Línea',
            'bar': 'Barras'
        };
        
        return typeMap[type] || type.charAt(0).toUpperCase() + type.slice(1);
    }

    async loadVisualizations(type) {
        try {
            // Verificar que el modal existe
            const modalElement = document.getElementById('selectVisualizationModal');
            if (!modalElement) {
                throw new Error('No se encontró el modal de visualizaciones');
            }
            
            // Verificar que la lista existe
            const list = document.getElementById('visualizationsList');
            if (!list) {
                throw new Error('No se encontró el elemento de la lista de visualizaciones');
            }
            
            // Limpiar la lista antes de cargar
            list.innerHTML = '';
            
            // Mostrar indicador de carga
            list.innerHTML = `
                <div class="text-center p-3">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">Cargando...</span>
                    </div>
                    <p class="mt-2">Cargando visualizaciones...</p>
                </div>
            `;

            // Realizar la petición con manejo de timeout
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 15000); // 15 segundos de timeout

            const response = await fetch('/api/control-charts/list', {
                signal: controller.signal,
                headers: {
                    'Accept': 'application/json',
                    'Cache-Control': 'no-cache, no-store, must-revalidate',
                    'Pragma': 'no-cache',
                    'Expires': '0'
                }
            });

            clearTimeout(timeoutId);

            if (!response.ok) {
                throw new Error(`Error HTTP: ${response.status} ${response.statusText}`);
            }

            const visualizations = await response.json();
            
            // Limpiar la lista antes de agregar elementos
            list.innerHTML = '';
            
            if (visualizations.length === 0) {
                list.innerHTML = `
                    <div class="text-center p-3">
                        <i class="fas fa-chart-bar fa-3x text-muted mb-3"></i>
                        <p>No hay visualizaciones disponibles</p>
                    </div>
                `;
                return;
            }
            
            // Función para formatear el período
            const formatPeriod = (period) => {
                if (!period) return 'No especificado';
                
                try {
                    // Intentar parsear el período
                    const parts = period.split('-');
                    if (parts.length !== 2) return period;
                    
                    const start = new Date(parts[0]);
                    const end = new Date(parts[1]);
                    
                    // Formatear las fechas
                    const formatDate = (date) => {
                        return date.toLocaleDateString('es-ES', {
                            day: '2-digit',
                            month: '2-digit',
                            year: 'numeric'
                        });
                    };
                    
                    return `${formatDate(start)} al ${formatDate(end)}`;
                } catch (e) {
                    console.warn('Error al formatear período:', e);
                    return period;
                }
            };
            
            // Crear fragmento para mejor rendimiento
            const fragment = document.createDocumentFragment();
            
            // Agregar cada visualización a la lista
            visualizations.forEach(viz => {
                const listItem = document.createElement('a');
                listItem.href = '#';
                listItem.className = 'list-group-item list-group-item-action';
                listItem.dataset.vizId = viz.id;
                
                // Obtener la imagen principal si existe
                let mainImage = null;
                if (viz.chart_image) {
                    mainImage = viz.chart_image;
                } else if (viz.charts && viz.charts.periodoA && viz.charts.periodoA.image) {
                    mainImage = viz.charts.periodoA.image;
                }
                
                // Crear el contenido del elemento
                listItem.innerHTML = `
                    <div class="d-flex align-items-center">
                        <div style="width: 60px; height: 40px; overflow: hidden; margin-right: 10px; background: #f8f9fa; display: flex; align-items: center; justify-content: center;">
                            ${mainImage 
                                ? `<img src="${mainImage.startsWith('data:') ? mainImage : `data:image/png;base64,${mainImage}`}" 
                                       alt="${viz.name}" style="max-width: 100%; max-height: 100%; object-fit: contain;">` 
                                : `<i class="fas fa-chart-bar text-muted"></i>`}
                        </div>
                        <div>
                            <h6 class="mb-0">${viz.name || 'Visualización sin nombre'}</h6>
                            <small class="text-muted">${viz.kpi || 'Sin KPI'}</small>
                        </div>
                    </div>
                `;
                
                // Agregar evento click
                listItem.addEventListener('click', () => {
                    // Marcar como seleccionado
                    document.querySelectorAll('#visualizationsList .list-group-item').forEach(item => {
                        item.classList.remove('active');
                    });
                    listItem.classList.add('active');
                    
                    // Cargar las imágenes
                    this.loadChartImages(viz.id);
                });
                
                fragment.appendChild(listItem);
            });
            
            // Agregar todos los elementos a la lista
            list.appendChild(fragment);
            
        } catch (error) {
            console.error('Error al cargar visualizaciones:', error);
            
            // Mostrar mensaje de error en la lista
            const list = document.getElementById('visualizationsList');
            if (list) {
                list.innerHTML = `
                    <div class="alert alert-danger">
                        <i class="fas fa-exclamation-triangle me-2"></i>
                        Error al cargar visualizaciones: ${error.message}
                    </div>
                    <div class="text-center mt-3">
                        <button class="btn btn-outline-primary btn-sm" onclick="window.slidesManager.loadVisualizations('${type}')">
                            <i class="fas fa-sync-alt me-1"></i> Reintentar
                        </button>
                    </div>
                `;
            }
        }
    }

    async insertVisualization(type, vizId, imageType) {
        // Mostrar indicador de carga
        Swal.fire({
            title: 'Cargando...',
            text: 'Agregando carta de control a la presentación',
            allowOutsideClick: false,
            didOpen: () => {
                Swal.showLoading();
            }
        });

        // Contador de intentos
        let attempts = 0;
        const maxAttempts = 2;
        
        const tryFetch = async () => {
            attempts++;
            
            try {
                // Usar AbortController para limitar el tiempo de espera
                const controller = new AbortController();
                const timeoutId = setTimeout(() => controller.abort(), 15000); // 15 segundos de timeout
                
                console.log(`Insertando visualización: tipo=${type}, id=${vizId}, imageType=${imageType}`);
                
                // Intentar primero con el endpoint de control-charts
                let response = await fetch(`/api/control-charts/${vizId}`, {
                    signal: controller.signal,
                    headers: {
                        'Accept': 'application/json',
                        'Cache-Control': 'no-cache, no-store, must-revalidate',
                        'Pragma': 'no-cache',
                        'Expires': '0'
                    }
                });
                
                // Si falla, intentar con el endpoint de saved-control-charts
                if (!response.ok && response.status === 404) {
                    console.log('Carta no encontrada en /api/control-charts, intentando con /api/slides/saved-control-charts');
                    response = await fetch(`/api/slides/saved-control-charts/${vizId}`, {
                        signal: controller.signal,
                        headers: {
                            'Accept': 'application/json',
                            'Cache-Control': 'no-cache, no-store, must-revalidate',
                            'Pragma': 'no-cache',
                            'Expires': '0'
                        }
                    });
                }
                
                clearTimeout(timeoutId);
                
                // Verificar si la respuesta es exitosa
                if (!response.ok) {
                    // Intentar obtener el mensaje de error del servidor
                    let errorMessage = `Error ${response.status}: ${response.statusText}`;
                    try {
                        const errorData = await response.json();
                        errorMessage = errorData.error || errorMessage;
                    } catch (e) {
                        // Si no se puede parsear como JSON, intentar obtener el texto
                        try {
                            const errorText = await response.text();
                            if (errorText) errorMessage += `. ${errorText}`;
                        } catch (e2) {
                            // Ignorar error al leer el texto
                        }
                    }
                    
                    throw new Error(errorMessage);
                }
                
                const visualization = await response.json();
                console.log('Datos de la visualización:', visualization);

                // Obtener la imagen y título según el tipo
                let chartImage = null;
                let chartTitle = '';

                // Para cualquier tipo de vista, si solo hay chart_image, usamos esa
                if (visualization.chart_image) {
                    chartImage = visualization.chart_image;
                    
                    // Asignar título según el tipo de vista solicitado
                    if (imageType === 'main') {
                        chartTitle = 'Vista Principal';
                    } else if (imageType === 'periodoA') {
                        chartTitle = 'Periodo A';
                    } else if (imageType === 'periodoB') {
                        chartTitle = 'Periodo B';
                    } else if (imageType === 'distribucion') {
                        chartTitle = 'Distribución';
                    } else {
                        chartTitle = this.formatChartType(imageType);
                    }
                }

                // Buscar en la estructura de imágenes si existe
                if (!chartImage && visualization.images && visualization.images[imageType]) {
                    chartImage = visualization.images[imageType].image;
                    chartTitle = visualization.images[imageType].title || this.formatChartType(imageType);
                }

                // Buscar en la estructura de charts si existe
                if (!chartImage && visualization.charts && visualization.charts[imageType]) {
                    chartImage = visualization.charts[imageType].image;
                    chartTitle = visualization.charts[imageType].title || this.formatChartType(imageType);
                }

                if (!chartImage) {
                    throw new Error(`No se encontró la imagen de tipo "${imageType}" en la carta de control`);
                }

                // Verificar que la imagen tenga datos válidos
                if (typeof chartImage !== 'string' || chartImage.trim() === '') {
                    throw new Error('La imagen de la carta está vacía o no es válida');
                }

                // Asegurarse de que hay un slide activo
                if (!this.presentation.slides || this.presentation.slides.length === 0) {
                    this.addSlide();
                }

                const currentSlide = this.presentation.slides[this.presentation.currentSlide];
                if (!currentSlide.components) {
                    currentSlide.components = [];
                }

                // Crear el componente
                const component = {
                    id: Date.now(),
                    type: type,
                    content: {
                        chart_image: chartImage,
                        title: chartTitle,
                        kpi: visualization.kpi || visualization.name,
                        config: visualization.config || {}
                    },
                    position: { x: 50, y: 50 },
                    size: { width: 600, height: 400 }
                };

                // Cerrar el indicador de carga
                Swal.close();

                // Agregar el componente y actualizar
                currentSlide.components.push(component);
                this.updateUI();
                await this.savePresentation();

                // Cerrar el modal después de insertar
                const modalElement = document.getElementById('selectControlChartModal');
                if (modalElement) {
                    const modal = bootstrap.Modal.getInstance(modalElement);
                    if (modal) modal.hide();
                }

                // Mostrar mensaje de éxito
                this.showSuccess('Carta de control agregada correctamente');

                return component;
            } catch (error) {
                console.error(`Intento ${attempts} fallido:`, error);
                
                // Si es un error de tiempo de espera o de red, intentar nuevamente
                if ((error.name === 'AbortError' || error.message.includes('network') || 
                     error.message.includes('timeout')) && attempts < maxAttempts) {
                    console.log(`Reintentando (${attempts}/${maxAttempts})...`);
                    return await tryFetch();
                }
                
                // Cerrar el indicador de carga
                Swal.close();
                
                // Determinar el mensaje de error apropiado
                let userMessage = 'No se pudo agregar la carta de control';
                
                if (error.message.includes('no encontrada') || error.message.includes('NOT FOUND')) {
                    userMessage = 'La carta de control solicitada no existe o ha sido eliminada';
                } else if (error.message.includes('No se encontró la imagen')) {
                    userMessage = `No se encontró la imagen seleccionada (${imageType}) en esta carta de control`;
                } else if (error.name === 'AbortError') {
                    userMessage = 'La operación tomó demasiado tiempo. Por favor, intente nuevamente';
                }
                
                // Mostrar mensaje de error más descriptivo
                Swal.fire({
                    icon: 'error',
                    title: 'Error',
                    text: userMessage,
                    confirmButtonText: 'Aceptar',
                    footer: '<a href="#" onclick="window.slidesManager.handleControlChartSelection()">Seleccionar otra carta</a>'
                });
                
                throw error;
            }
        };
        
        return await tryFetch();
    }

    // Reemplazar el método savePresentation con una versión que actualice las miniaturas
    savePresentation(immediate = false) {
        // Verificar que la presentación existe
        if (!this.presentation) {
            console.error('No hay presentación para guardar');
            return;
        }
        
        // Actualizar la fecha de modificación
        this.presentation.updated_at = new Date().toISOString();
        
        // Verificar que todos los componentes tienen posición y tamaño válidos
        this.presentation.slides.forEach(slide => {
            slide.components.forEach(component => {
                if (!component.position) {
                    component.position = { x: 0, y: 0 };
                }
                if (!component.size) {
                    component.size = { width: 300, height: 200 };
                }
            });
        });
        
        // Actualizar las miniaturas para reflejar los cambios
        this.updateThumbnails();
        
        // Si hay un guardado pendiente, cancelarlo
        if (this.saveTimeout) {
            clearTimeout(this.saveTimeout);
        }
        
        // Si es inmediato, guardar ahora, de lo contrario programar
        if (immediate) {
            this.performSave();
        } else {
            this.saveTimeout = setTimeout(() => {
                this.performSave();
            }, this.saveDelay);
        }
    }

    // Método para realizar el guardado real
    performSave() {
        // Mostrar indicador de guardado (opcional)
        const savingIndicator = document.createElement('div');
        savingIndicator.className = 'saving-indicator';
        savingIndicator.innerHTML = '<i class="fas fa-save"></i> Guardando...';
        document.body.appendChild(savingIndicator);
        
        // Guardar en el servidor
        fetch('/api/slides/save', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(this.presentation)
        })
        .then(response => {
            if (!response.ok) {
                throw new Error('Error al guardar la presentación');
            }
            return response.json();
        })
        .then(data => {
            console.log('Presentación guardada correctamente', data);
            // Actualizar el ID si es una nueva presentación
            if (!this.presentation.id && data.id) {
                this.presentation.id = data.id;
                // Actualizar la URL si es necesario
                if (history.pushState) {
                    const newurl = window.location.protocol + "//" + window.location.host + 
                                   window.location.pathname + '?id=' + data.id;
                    window.history.pushState({path: newurl}, '', newurl);
                }
            }
            
            // Mostrar indicador de éxito brevemente
            savingIndicator.innerHTML = '<i class="fas fa-check"></i> Guardado';
            savingIndicator.classList.add('success');
            setTimeout(() => {
                savingIndicator.remove();
            }, 1500);
        })
        .catch(error => {
            console.error('Error al guardar:', error);
            // Mostrar mensaje de error al usuario
            savingIndicator.innerHTML = '<i class="fas fa-exclamation-triangle"></i> Error al guardar';
            savingIndicator.classList.add('error');
            setTimeout(() => {
                savingIndicator.remove();
            }, 3000);
        });
    }

    async openPresentation() {
        try {
            const response = await fetch('/api/slides/list');
            const presentations = await response.json();
            
            // Crear y mostrar modal de selección
            const modalHtml = `
                <div class="modal fade" id="openPresentationModal" tabindex="-1">
                    <div class="modal-dialog modal-lg">
                        <div class="modal-content">
                            <div class="modal-header">
                                <h5 class="modal-title">Abrir Presentación</h5>
                                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                            </div>
                            <div class="modal-body">
                                <div class="list-group">
                                    ${presentations.map(p => `
                                        <a href="#" class="list-group-item list-group-item-action" data-id="${p.id}">
                                            <div class="d-flex w-100 justify-content-between">
                                                <h6 class="mb-1">${p.title}</h6>
                                                <small>${new Date(p.updated_at).toLocaleDateString()}</small>
                                            </div>
                                            <small class="text-muted">Slides: ${p.slides.length}</small>
                                        </a>
                                    `).join('')}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            `;

            // Agregar modal al DOM
            const modalContainer = document.createElement('div');
            modalContainer.innerHTML = modalHtml;
            document.body.appendChild(modalContainer);

            // Configurar event listeners
            const modal = new bootstrap.Modal(document.getElementById('openPresentationModal'));
            const listItems = document.querySelectorAll('#openPresentationModal .list-group-item');
            
            listItems.forEach(item => {
                item.addEventListener('click', async (e) => {
                    e.preventDefault();
                    const presentationId = item.dataset.id;
                    modal.hide();
                    await this.loadPresentation(presentationId);
                    modalContainer.remove();
                });
            });

            modal.show();
            
            // Limpiar modal al cerrar
            document.getElementById('openPresentationModal').addEventListener('hidden.bs.modal', () => {
                modalContainer.remove();
            });

        } catch (error) {
            console.error('Error:', error);
            this.showError('Error al cargar las presentaciones');
        }
    }

    startPresentation() {
        // Limpiar cualquier modal o backdrop existente
        document.querySelectorAll('.modal-backdrop').forEach(el => el.remove());
        document.body.classList.remove('modal-open');
        document.body.style.overflow = '';
        document.body.style.paddingRight = '';
        
        // Crear el contenedor de presentación
        const presentationContainer = document.createElement('div');
        presentationContainer.className = 'presentation-mode';
        presentationContainer.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: #000;
            z-index: 9999;
            display: flex;
            align-items: center;
            justify-content: center;
        `;

        // Crear controles de navegación
        const controls = document.createElement('div');
        controls.className = 'presentation-controls';
        controls.style.cssText = `
            position: fixed;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            display: flex;
            gap: 10px;
            padding: 10px;
            background: rgba(0,0,0,0.5);
            border-radius: 20px;
            z-index: 10000;
        `;

        // Botones de control
        const prevButton = document.createElement('button');
        prevButton.className = 'btn btn-outline-light btn-sm';
        prevButton.innerHTML = '<i class="fas fa-chevron-left"></i>';
        
        const nextButton = document.createElement('button');
        nextButton.className = 'btn btn-outline-light btn-sm';
        nextButton.innerHTML = '<i class="fas fa-chevron-right"></i>';
        
        const exitButton = document.createElement('button');
        exitButton.className = 'btn btn-outline-danger btn-sm';
        exitButton.innerHTML = '<i class="fas fa-times"></i>';

        controls.appendChild(prevButton);
        controls.appendChild(exitButton);
        controls.appendChild(nextButton);

        // Contenedor del slide actual
        const slideContainer = document.createElement('div');
        slideContainer.className = 'presentation-slide';
        slideContainer.style.cssText = `
            width: 100vw;
            height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 40px;
        `;

        presentationContainer.appendChild(slideContainer);
        presentationContainer.appendChild(controls);
        document.body.appendChild(presentationContainer);

        // Estado de la presentación
        let currentSlideIndex = this.presentation.currentSlide;

        // Función para renderizar el slide actual
        const renderCurrentSlide = () => {
            const slide = this.presentation.slides[currentSlideIndex];
            if (!slide) return;
            
            // Usar el método renderPresentationSlide para renderizar la diapositiva
            this.renderPresentationSlide(slide, slideContainer);
        };

        // Event listeners
        prevButton.addEventListener('click', () => {
            if (currentSlideIndex > 0) {
                currentSlideIndex--;
                renderCurrentSlide();
            }
        });

        nextButton.addEventListener('click', () => {
            if (currentSlideIndex < this.presentation.slides.length - 1) {
                currentSlideIndex++;
                renderCurrentSlide();
            }
        });

        exitButton.addEventListener('click', () => {
            document.removeEventListener('keydown', handleKeyPress);
            presentationContainer.remove();
            document.body.style.overflow = '';
        });

        // Navegación con teclado
        const handleKeyPress = (e) => {
            switch (e.key) {
                case 'ArrowLeft':
                    prevButton.click();
                    break;
                case 'ArrowRight':
                case 'Space':
                    nextButton.click();
                    break;
                case 'Escape':
                    exitButton.click();
                    break;
            }
        };

        document.addEventListener('keydown', handleKeyPress);

        // Renderizar el primer slide
        renderCurrentSlide();
    }

    showError(message) {
        // Implementar notificación de error usando SweetAlert2
        Swal.fire({
            icon: 'error',
            title: 'Error',
            text: message,
            toast: true,
            position: 'top-end',
            showConfirmButton: false,
            timer: 3000,
            timerProgressBar: true
        });
        console.error(message);
    }

    showSuccess(message) {
        // Implementar notificación de éxito usando SweetAlert2
        Swal.fire({
            icon: 'success',
            title: 'Éxito',
            text: message,
            toast: true,
            position: 'top-end',
            showConfirmButton: false,
            timer: 3000,
            timerProgressBar: true
        });
        console.log(message);
    }

    async handleImageUpload(component = null) {
        // Crear input de archivo oculto
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = 'image/*';
        
        input.onchange = async (e) => {
            const file = e.target.files[0];
            if (!file) return;
            
            try {
                // Convertir imagen a base64
                const base64 = await this.readFileAsDataURL(file);
                
                // Usar el componente existente o crear uno nuevo
                const imageComponent = component || {
                    id: Date.now(),
                    type: 'image',
                    position: { x: 50, y: 50 },
                    size: { width: 400, height: 300 }
                };
                
                imageComponent.content = {
                    url: base64
                };
                
                this.addComponentToSlide(imageComponent);
                
            } catch (error) {
                console.error('Error al cargar imagen:', error);
                this.showError('Error al cargar la imagen');
            }
        };
        
        input.click();
    }

    async handleControlChartSelection() {
        try {
            // Mostrar un indicador de carga inmediatamente
            Swal.fire({
                title: 'Cargando...',
                text: 'Preparando cartas de control',
                allowOutsideClick: false,
                didOpen: () => {
                    Swal.showLoading();
                }
            });
            
            try {
                // Usar AbortController para limitar el tiempo de espera
                const controller = new AbortController();
                const timeoutId = setTimeout(() => controller.abort(), 15000); // 15 segundos de timeout
                
                const response = await fetch('/api/control-charts/list', {
                    signal: controller.signal,
                    headers: {
                        'Accept': 'application/json',
                        'Cache-Control': 'no-cache, no-store, must-revalidate',
                        'Pragma': 'no-cache',
                        'Expires': '0'
                    }
                });
                
                clearTimeout(timeoutId);
                
                if (!response.ok) {
                    throw new Error(`Error al cargar cartas de control: ${response.status} ${response.statusText}`);
                }
                
                const charts = await response.json();
                
                // Cerrar el indicador de carga
                Swal.close();
                
                // Verificar si hay cartas disponibles
                if (!charts || charts.length === 0) {
                    Swal.fire({
                        icon: 'info',
                        title: 'Sin cartas disponibles',
                        text: 'No hay cartas de control guardadas. Cree una carta desde el menú de análisis.',
                        confirmButtonText: 'Aceptar'
                    });
                    return;
                }

                // Crear el modal de forma más eficiente
                this.createControlChartModal(charts);
                
            } catch (error) {
                console.error('Error al cargar cartas de control:', error);
                
                // Cerrar el indicador de carga
                Swal.close();
                
                // Mostrar mensaje de error específico
                let errorMessage = 'No se pudieron cargar las cartas de control';
                if (error.name === 'AbortError') {
                    errorMessage = 'La carga de cartas de control tomó demasiado tiempo. Por favor, intente nuevamente.';
                }
                
                Swal.fire({
                    icon: 'error',
                    title: 'Error',
                    text: errorMessage,
                    confirmButtonText: 'Reintentar',
                    showCancelButton: true,
                    cancelButtonText: 'Cancelar'
                }).then((result) => {
                    if (result.isConfirmed) {
                        // Reintentar la carga
                        this.handleControlChartSelection();
                    }
                });
            }
        } catch (error) {
            Swal.close();
            console.error('Error al cargar cartas de control:', error);
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'Ocurrió un error inesperado. Por favor, intente nuevamente.',
                confirmButtonText: 'Aceptar'
            });
        }
    }

    // Método para crear el modal de forma más eficiente
    createControlChartModal(charts) {
        // Primero, verificar si ya existe el modal y eliminarlo
        let existingModal = document.getElementById('selectControlChartModal');
        if (existingModal) {
            existingModal.remove();
        }
        
        // Crear el modal desde cero
        const modalHtml = `
            <div class="modal fade" id="selectControlChartModal" tabindex="-1" aria-labelledby="selectControlChartModalLabel" aria-hidden="true">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title" id="selectControlChartModalLabel">Seleccionar Carta de Control</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
                        </div>
                        <div class="modal-body">
                            <div class="row">
                                <div class="col-md-4">
                                    <div class="list-group" id="controlChartsList">
                                        <!-- Lista de cartas de control -->
                                    </div>
                                </div>
                                <div class="col-md-8 d-none" id="controlChartPreview">
                                    <h5 class="mb-3">Vista previa</h5>
                                    <div id="controlChartImages" class="chart-images-grid">
                                        <!-- Imágenes de la carta seleccionada -->
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // Agregar el modal al DOM
        const modalContainer = document.createElement('div');
        modalContainer.innerHTML = modalHtml;
        document.body.appendChild(modalContainer);
        
        // Obtener el elemento modal recién creado
        const modalElement = document.getElementById('selectControlChartModal');
        
        // Verificar que el modal se haya creado correctamente
        if (!modalElement) {
            console.error('Error: No se pudo crear el modal de cartas de control');
            this.showError('Error al crear el modal de cartas de control');
            return;
        }
        
        // Configurar el modal para que se elimine al cerrarse
        modalElement.addEventListener('hidden.bs.modal', () => {
            modalElement.remove();
        });
        
        // Poblar el modal con las cartas
        this.populateControlChartModal(charts, modalElement);
    }

    // Método para llenar el contenido del modal de forma eficiente
    populateControlChartModal(charts, modalElement) {
        // Verificar que el modal existe
        if (!modalElement) {
            console.error('Error: Modal element is null');
            this.showError('Error al mostrar el modal de cartas de control');
            return;
        }
        
        // Obtener los contenedores
        const chartsList = modalElement.querySelector('#controlChartsList');
        const chartPreview = modalElement.querySelector('#controlChartPreview');
        
        // Verificar que los contenedores existen
        if (!chartsList) {
            console.error('Error: No se encontró el contenedor de la lista de cartas');
            this.showError('Error en la interfaz: No se encontró el contenedor de la lista de cartas');
            return;
        }
        
        if (!chartPreview) {
            console.error('Error: No se encontró el contenedor de la vista previa');
            this.showError('Error en la interfaz: No se encontró el contenedor de la vista previa');
            return;
        }
        
        // Limpiar contenedores
        chartsList.innerHTML = '';
        
        // Crear estilos específicos para las miniaturas
        const styleElement = document.createElement('style');
        styleElement.textContent = `
            #controlChartsList .list-group-item {
                cursor: pointer;
                transition: all 0.2s ease;
                border-left: 3px solid transparent;
            }
            
            #controlChartsList .list-group-item:hover {
                background-color: #f8f9fa;
                border-left-color: #6c757d;
            }
            
            #controlChartsList .list-group-item.active {
                background-color: #f0f7ff;
                border-left-color: #0d6efd;
            }
            
            .preview-container {
                flex: 1 1 calc(50% - 10px);
                min-width: 200px;
                border: 1px solid #e5e7eb;
                border-radius: 6px;
                overflow: hidden;
                background: white;
                transition: transform 0.2s ease;
                margin-bottom: 10px;
            }

            .preview-container:hover {
                transform: translateY(-2px);
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            }

            .preview-thumbnail {
                height: 150px;
                display: flex;
                align-items: center;
                justify-content: center;
                background: #f8fafc;
                overflow: hidden;
            }

            .preview-thumbnail img {
                max-width: 100%;
                max-height: 100%;
                object-fit: contain;
            }

            .preview-info {
                padding: 8px;
                text-align: center;
                border-top: 1px solid #e5e7eb;
                background: #f8fafc;
            }

            .no-image-placeholder {
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                width: 100%;
                height: 100%;
                background: #f1f5f9;
                color: #94a3b8;
            }

            .no-image-placeholder i {
                font-size: 2rem;
                margin-bottom: 0.5rem;
            }
            
            .chart-previews {
                display: flex;
                flex-wrap: wrap;
                gap: 10px;
                padding: 10px;
                background: #f8fafc;
            }
        `;
        document.head.appendChild(styleElement);
        
        // Limpiar estilos cuando se cierre el modal
        modalElement.addEventListener('hidden.bs.modal', () => {
            styleElement.remove();
        });
        
        // Renderizar la lista de cartas en lotes para mejor rendimiento
        const batchSize = 10;
        const renderBatch = (startIndex) => {
            const endIndex = Math.min(startIndex + batchSize, charts.length);
            const fragment = document.createDocumentFragment();
            
            for (let i = startIndex; i < endIndex; i++) {
                const chart = charts[i];
                
                // Crear elemento de lista para la carta
                const listItem = document.createElement('a');
                listItem.href = '#';
                listItem.className = 'list-group-item list-group-item-action';
                listItem.dataset.chartId = chart.id;
                
                // Obtener el título y descripción
                const title = chart.name || chart.title || 'Carta sin nombre';
                const description = chart.description || chart.kpi || '';
                
                // Crear el contenido del elemento de lista
                listItem.innerHTML = `
                    <div class="d-flex align-items-center">
                        <div>
                            <h6 class="mb-0">${title}</h6>
                            <small class="text-muted">${description}</small>
                        </div>
                    </div>
                `;
                
                // Agregar evento click para mostrar la vista previa
                listItem.addEventListener('click', (e) => {
                    e.preventDefault();
                    
                    // Marcar como activo
                    document.querySelectorAll('#controlChartsList .list-group-item').forEach(item => {
                        item.classList.remove('active');
                    });
                    listItem.classList.add('active');
                    
                    // Mostrar la vista previa
                    chartPreview.classList.remove('d-none');
                    
                    // Cargar las imágenes de la carta
                    this.loadChartImages(chart.id);
                });
                
                fragment.appendChild(listItem);
            }
            
            chartsList.appendChild(fragment);
            
            // Si hay más cartas, renderizar el siguiente lote
            if (endIndex < charts.length) {
                setTimeout(() => renderBatch(endIndex), 10);
            }
        };
        
        // Iniciar el renderizado por lotes
        if (charts.length > 0) {
            renderBatch(0);
        } else {
            chartsList.innerHTML = '<div class="text-center p-3">No hay cartas de control disponibles</div>';
        }
        
        // Mostrar el modal
        const modal = new bootstrap.Modal(modalElement);
        modal.show();
    }

    // Añadir método para ajustar el tamaño del slide
    adjustSlideSize() {
        const slideContainer = document.querySelector('.slide-container');
        const currentSlide = document.querySelector('.slide-content');
        
        if (!slideContainer || !currentSlide) return;

        // Establecer un tamaño base para las slides (proporción 16:9)
        const containerWidth = slideContainer.clientWidth;
        const containerHeight = slideContainer.clientHeight;
        
        // Calcular el tamaño manteniendo la proporción 16:9
        let slideWidth = containerWidth * 0.8; // 80% del contenedor
        let slideHeight = slideWidth * (9/16);
        
        // Si la altura excede el contenedor, ajustar basado en la altura
        if (slideHeight > containerHeight * 0.8) {
            slideHeight = containerHeight * 0.8;
            slideWidth = slideHeight * (16/9);
        }
        
        // Aplicar los tamaños
        currentSlide.style.width = `${slideWidth}px`;
        currentSlide.style.height = `${slideHeight}px`;
        
        // Centrar la slide
        currentSlide.style.position = 'absolute';
        currentSlide.style.left = `${(containerWidth - slideWidth) / 2}px`;
        currentSlide.style.top = `${(containerHeight - slideHeight) / 2}px`;
    }

    // Método para añadir un componente a la slide actual (para compatibilidad)
    addComponentToSlide(component) {
        // Añadir el componente a la slide actual
        const currentSlide = this.presentation.slides[this.presentation.currentSlide];
        if (!currentSlide) {
            throw new Error('No hay slide seleccionada');
        }
        
        // Asegurar que el componente tenga un ID
        if (!component.id) {
            component.id = Date.now();
        }
        
        currentSlide.components.push(component);
        
        // Renderizar el componente en el DOM
        const componentEl = this.createComponentElement(component);
        this.elements.currentSlide.appendChild(componentEl);
        
        // Actualizar miniaturas y guardar
        this.updateThumbnails();
        this.savePresentation();
    }

    // Método para precargar datos comunes en segundo plano
    async preloadCommonData() {
        try {
            // Precargar series de tiempo en segundo plano
            this.fetchTimeSeriesInBackground();
            
            // Precargar datos de streaming en segundo plano
            this.fetchTrueDataInBackground();
        } catch (error) {
            console.warn('Error en precarga de datos:', error);
            // No mostrar error al usuario ya que es precarga en segundo plano
        }
    }
    
    // Cargar series de tiempo en segundo plano
    async fetchTimeSeriesInBackground() {
        try {
            if (!this.cache.timeSeries) {
                const controller = new AbortController();
                const timeoutId = setTimeout(() => controller.abort(), 15000); // Aumentado a 15 segundos
                
                try {
                    const response = await fetch('/api/time-series/list', {
                        signal: controller.signal,
                        headers: {
                            'Accept': 'application/json',
                            'Cache-Control': 'no-cache'
                        }
                    });
                    
                    clearTimeout(timeoutId);
                    
            if (response.ok) {
                        this.cache.timeSeries = await response.json();
                        console.log('Series de tiempo precargadas en caché:', this.cache.timeSeries.length);
            }
        } catch (error) {
            console.warn('Error precargando series de tiempo:', error);
                    // No mostrar error al usuario ya que es precarga en segundo plano
                }
            }
        } catch (error) {
            console.warn('Error precargando series de tiempo:', error);
            // No mostrar error al usuario ya que es precarga en segundo plano
        }
    }
    
    async fetchTrueDataInBackground() {
        try {
            const response = await fetch('/api/true-data/list');
            if (response.ok) {
                this.cachedTrueData = await response.json();
                console.log('Datos de streaming precargados:', this.cachedTrueData.length);
            }
        } catch (error) {
            console.warn('Error precargando datos de streaming:', error);
        }
    }

    insertText() {
        // Crear un componente de texto
        const textComponent = {
            id: Date.now(),
            type: 'text',
            content: {
                text: 'Haga clic para editar este texto',
                fontSize: '16',
                color: '#000000',
                align: 'left'
            },
            position: { x: 50, y: 50 },
            size: { width: 300, height: 100 }
        };
        
        // Añadir el componente a la slide actual
        this.addComponentToSlide(textComponent);
        
        // Seleccionar el componente para edición inmediata
        setTimeout(() => {
            const componentEl = document.getElementById(`component-${textComponent.id}`);
            if (componentEl) {
                const contentEl = componentEl.querySelector('.component-content');
                if (contentEl) {
                    // Seleccionar todo el texto
                    const range = document.createRange();
                    range.selectNodeContents(contentEl);
                    const selection = window.getSelection();
                    selection.removeAllRanges();
                    selection.addRange(range);
                    
                    // Enfocar el elemento
                    contentEl.focus();
                }
            }
        }, 100);
    }

    // Añadir este método para manejar la edición de texto
    handleTextEdit(componentEl) {
        const contentEl = componentEl.querySelector('.component-content');
        const componentId = componentEl.id.replace('component-', '');
        const currentSlide = this.presentation.slides[this.presentation.currentSlide];
        const component = currentSlide.components.find(c => c.id.toString() === componentId);
        
        if (!component) return;
        
        // Crear barra de formato flotante
        const formatBar = document.createElement('div');
        formatBar.className = 'text-format-toolbar';
        formatBar.style.display = 'flex';
        formatBar.innerHTML = `
            <div class="format-group">
                <select class="font-size-select">
                    <option value="12">12px</option>
                    <option value="14">14px</option>
                    <option value="16">16px</option>
                    <option value="18">18px</option>
                    <option value="20">20px</option>
                    <option value="24">24px</option>
                    <option value="28">28px</option>
                    <option value="32">32px</option>
                    <option value="36">36px</option>
                    <option value="48">48px</option>
                </select>
            </div>
            <div class="format-group">
                <input type="color" class="text-color-picker" value="${component.content.color || '#000000'}" title="Color de texto">
            </div>
            <div class="format-group">
                <input type="color" class="bg-color-picker" value="${component.content.backgroundColor || 'rgba(255, 255, 255, 0.7)'}" title="Color de fondo">
            </div>
            <div class="format-group">
                <button class="align-btn" data-align="left"><i class="fas fa-align-left"></i></button>
                <button class="align-btn" data-align="center"><i class="fas fa-align-center"></i></button>
                <button class="align-btn" data-align="right"><i class="fas fa-align-right"></i></button>
            </div>
        `;
        
        // Posicionar la barra de formato
        const rect = componentEl.getBoundingClientRect();
        formatBar.style.position = 'absolute';
        formatBar.style.top = `${rect.top - 40}px`;
        formatBar.style.left = `${rect.left}px`;
        document.body.appendChild(formatBar);
        
        // Seleccionar el tamaño de fuente actual
        const fontSizeSelect = formatBar.querySelector('.font-size-select');
        fontSizeSelect.value = component.content.fontSize || '16';
        
        // Marcar el botón de alineación activo
        const alignButtons = formatBar.querySelectorAll('.align-btn');
        alignButtons.forEach(btn => {
            if (btn.dataset.align === (component.content.align || 'left')) {
                btn.classList.add('active');
            }
        });
        
        // Manejar cambio de tamaño de fuente
        fontSizeSelect.addEventListener('change', () => {
            component.content.fontSize = fontSizeSelect.value;
            contentEl.style.fontSize = `${fontSizeSelect.value}px`;
            this.savePresentation();
        });
        
        // Manejar cambio de color de texto
        const colorPicker = formatBar.querySelector('.text-color-picker');
        colorPicker.addEventListener('input', () => {
            component.content.color = colorPicker.value;
            contentEl.style.color = colorPicker.value;
            this.savePresentation();
        });
        
        // Manejar cambio de color de fondo
        const bgColorPicker = formatBar.querySelector('.bg-color-picker');
        bgColorPicker.addEventListener('input', () => {
            component.content.backgroundColor = bgColorPicker.value;
            contentEl.style.backgroundColor = bgColorPicker.value;
            this.savePresentation();
        });
        
        // Manejar cambio de alineación
        alignButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                alignButtons.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                component.content.align = btn.dataset.align;
                contentEl.style.textAlign = btn.dataset.align;
                this.savePresentation();
            });
        });
        
        // Ocultar la barra cuando se pierde el foco
        const hideFormatBar = () => {
            if (formatBar && formatBar.parentNode) {
                formatBar.parentNode.removeChild(formatBar);
            }
            document.removeEventListener('click', handleOutsideClick);
        };
        
        const handleOutsideClick = (e) => {
            if (!formatBar.contains(e.target) && !componentEl.contains(e.target)) {
                hideFormatBar();
            }
        };
        
        // Agregar evento después de un pequeño retraso para evitar que se active inmediatamente
        setTimeout(() => {
            document.addEventListener('click', handleOutsideClick);
        }, 100);
    }

    // Modificar el método que renderiza las diapositivas en modo presentación
    renderPresentationSlide(slide, container) {
        // Limpiar el contenedor
        container.innerHTML = '';
        
        // Crear el contenido del slide
        const slideContent = document.createElement('div');
        slideContent.className = 'slide-content presentation-slide';
        slideContent.style.width = `${this.slideWidth}px`;
        slideContent.style.height = `${this.slideHeight}px`;
        slideContent.style.position = 'relative';
        slideContent.style.transformOrigin = 'center';
        slideContent.style.overflow = 'hidden';
        
        // Aplicar fondo a la diapositiva
        this.applySlideBackground(slide, slideContent);
        
        // Renderizar cada componente
        slide.components.forEach(component => {
            // Verificar que component.position existe y tiene valores válidos
            if (!component.position) {
                component.position = { x: 0, y: 0 };
                console.warn('Componente sin posición detectado, asignando posición por defecto');
            }
            
            const componentEl = document.createElement('div');
            componentEl.className = 'presentation-component';
            
            // Posicionar correctamente el componente
            componentEl.style.position = 'absolute';
            componentEl.style.left = `${component.position.x}px`;
            componentEl.style.top = `${component.position.y}px`;
            
            // Verificar que component.size existe y tiene valores válidos
            if (!component.size) {
                component.size = { width: 300, height: 200 };
                console.warn('Componente sin tamaño detectado, asignando tamaño por defecto');
            }
            
            componentEl.style.width = `${component.size.width}px`;
            componentEl.style.height = `${component.size.height}px`;
            componentEl.style.border = 'none';
            componentEl.style.boxShadow = 'none';
            componentEl.style.overflow = 'hidden';
            
            // Renderizar según el tipo de componente
            switch (component.type) {
                case 'text':
                    componentEl.innerHTML = `
                        <div style="
                            font-size: ${component.content.fontSize || 16}px;
                            color: ${component.content.color || '#000000'};
                            text-align: ${component.content.align || 'left'};
                            width: 100%;
                            height: 100%;
                            overflow: auto;
                            padding: 8px;
                            background-color: ${component.content.backgroundColor || 'rgba(255, 255, 255, 0.7)'};
                            border-radius: 4px;
                        ">${component.content.text || ''}</div>
                    `;
                    break;
                    
                case 'image':
                    componentEl.innerHTML = `
                        <img src="${component.content.url}" 
                             style="width: 100%; height: 100%; object-fit: contain;">
                    `;
                    break;
                    
                case 'control_chart':
                case 'time_series':
                    if (component.content.chart_image) {
                        componentEl.innerHTML = `
                            <img src="data:image/png;base64,${component.content.chart_image}" 
                                 style="width: 100%; height: 100%; object-fit: contain;">
                        `;
                    }
                    break;
                    
                case 'value_tree':
                    if (component.content.image) {
                        componentEl.innerHTML = `
                            <img src="data:image/png;base64,${component.content.image}" 
                                 style="width: 100%; height: 100%; object-fit: contain;">
                        `;
                    }
                    break;
                    
                case 'true_data':
                    if (component.content.chart_image) {
                        componentEl.innerHTML = `
                            <img src="data:image/png;base64,${component.content.chart_image}" 
                                 style="width: 100%; height: 100%; object-fit: contain;">
                        `;
                    } else {
                        console.warn('Componente true_data sin imagen detectado');
                        componentEl.innerHTML = `
                            <div style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; background: #f8fafc;">
                                <i class="fas fa-chart-line fa-3x text-muted"></i>
                                <p class="text-muted ms-2">Imagen no disponible</p>
                            </div>
                        `;
                    }
                    break;
                    
                case 'true_data_metrics':
                    // Crear un contenedor para las métricas combinadas
                    const metricsContainer = document.createElement('div');
                    metricsContainer.style.width = '100%';
                    metricsContainer.style.height = '100%';
                    metricsContainer.style.display = 'flex';
                    metricsContainer.style.flexDirection = 'column';
                    
                    // Título
                    const metricsTitle = document.createElement('div');
                    metricsTitle.style.textAlign = 'center';
                    metricsTitle.style.fontWeight = 'bold';
                    metricsTitle.style.marginBottom = '10px';
                    metricsTitle.textContent = component.content.title || 'Métricas';
                    metricsContainer.appendChild(metricsTitle);
                    
                    // Contenedor para las imágenes
                    const imagesContainer = document.createElement('div');
                    imagesContainer.style.display = 'flex';
                    imagesContainer.style.flex = '1';
                    imagesContainer.style.width = '100%';
                    
                    // Histograma
                    const histContainer = document.createElement('div');
                    histContainer.style.flex = '1';
                    histContainer.style.marginRight = '5px';
                    
                    const histTitle = document.createElement('div');
                    histTitle.style.textAlign = 'center';
                    histTitle.style.fontSize = '0.9em';
                    histTitle.style.marginBottom = '5px';
                    histTitle.textContent = component.content.histogram.title || 'Histograma';
                    histContainer.appendChild(histTitle);
                    
                    const histImg = document.createElement('img');
                    histImg.src = `data:image/png;base64,${component.content.histogram.image}`;
                    histImg.alt = 'Histograma';
                    histImg.style.width = '100%';
                    histImg.style.height = 'calc(100% - 20px)';
                    histImg.style.objectFit = 'contain';
                    histContainer.appendChild(histImg);
                    
                    // Boxplot
                    const boxContainer = document.createElement('div');
                    boxContainer.style.flex = '1';
                    boxContainer.style.marginLeft = '5px';
                    
                    const boxTitle = document.createElement('div');
                    boxTitle.style.textAlign = 'center';
                    boxTitle.style.fontSize = '0.9em';
                    boxTitle.style.marginBottom = '5px';
                    boxTitle.textContent = component.content.boxplot.title || 'Boxplot';
                    boxContainer.appendChild(boxTitle);
                    
                    const boxImg = document.createElement('img');
                    boxImg.src = `data:image/png;base64,${component.content.boxplot.image}`;
                    boxImg.alt = 'Boxplot';
                    boxImg.style.width = '100%';
                    boxImg.style.height = 'calc(100% - 20px)';
                    boxImg.style.objectFit = 'contain';
                    boxContainer.appendChild(boxImg);
                    
                    imagesContainer.appendChild(histContainer);
                    imagesContainer.appendChild(boxContainer);
                    metricsContainer.appendChild(imagesContainer);
                    
                    componentEl.appendChild(metricsContainer);
                    break;
            }
            
            slideContent.appendChild(componentEl);
        });
        
        // Crear un contenedor para centrar el slide
        const wrapper = document.createElement('div');
        wrapper.className = 'presentation-slide-wrapper';
        wrapper.style.width = '100%';
        wrapper.style.height = '100%';
        wrapper.style.display = 'flex';
        wrapper.style.justifyContent = 'center';
        wrapper.style.alignItems = 'center';
        wrapper.style.overflow = 'hidden';
        wrapper.style.background = '#000'; // Fondo negro para la presentación
        
        wrapper.appendChild(slideContent);
        container.appendChild(wrapper);
        
        // Ajustar la escala para que se vea exactamente igual que en el editor
        this.adjustPresentationScale(wrapper, slideContent);
    }

    // Método para ajustar la escala de la presentación de manera consistente con el editor
    adjustPresentationScale(wrapper, slideContent) {
        // Obtener dimensiones del contenedor
        const containerWidth = wrapper.clientWidth;
        const containerHeight = wrapper.clientHeight;
        
        // Dimensiones base del slide
        const slideWidth = this.slideWidth || 1280;
        const slideHeight = this.slideHeight || 720;
        
        // Establecer dimensiones base
        slideContent.style.width = `${slideWidth}px`;
        slideContent.style.height = `${slideHeight}px`;
        
        // Calcular la escala para maximizar el tamaño manteniendo la proporción
        const scaleX = containerWidth / slideWidth;
        const scaleY = containerHeight / slideHeight;
        const scale = Math.min(scaleX, scaleY) * 0.995; // Usar 99.5% del espacio disponible
        
        // Aplicar la escala directamente al contenedor
        slideContent.style.transform = `scale(${scale})`;
        slideContent.style.transformOrigin = 'center';
        
        // Calcular dimensiones escaladas
        const scaledWidth = slideWidth * scale;
        const scaledHeight = slideHeight * scale;
        
        // Centrar el contenido
        const leftPosition = (containerWidth - scaledWidth) / 2;
        const topPosition = (containerHeight - scaledHeight) / 2;
        
        // Aplicar posición
        slideContent.style.position = 'absolute';
        slideContent.style.left = `${leftPosition}px`;
        slideContent.style.top = `${topPosition}px`;
    }

    // Modificar el método generateThumbnail para corregir la escala y posicionamiento
    generateThumbnail(slide, index) {
        const thumbnailContainer = document.createElement('div');
        thumbnailContainer.className = 'slide-thumbnail';
        thumbnailContainer.dataset.index = index;
        
        // Crear la miniatura
        const thumbnail = document.createElement('div');
        thumbnail.className = 'thumbnail-content';
        
        // Definir dimensiones de la miniatura manteniendo proporción 16:9
        const thumbnailWidth = 240; // Ancho fijo de la miniatura
        const thumbnailHeight = thumbnailWidth * (9/16); // Altura proporcional (16:9)
        
        thumbnail.style.width = `100%`;
        thumbnail.style.height = `${thumbnailHeight}px`;
        thumbnail.style.position = 'relative';
        thumbnail.style.overflow = 'hidden';
        
        // Aplicar fondo a la miniatura
        this.applySlideBackground(slide, thumbnail);
        
        // Calcular la escala para la miniatura (basada en el ancho real del contenedor)
        const actualWidth = thumbnailContainer.clientWidth || thumbnailWidth;
        const scale = actualWidth / this.slideWidth;
        
        // Crear un contenedor interno para los componentes que mantenga la proporción
        const innerContainer = document.createElement('div');
        innerContainer.style.position = 'absolute';
        innerContainer.style.width = '100%';
        innerContainer.style.height = '100%';
        innerContainer.style.overflow = 'hidden';
        
        // Renderizar componentes en miniatura
        slide.components.forEach(component => {
            // Verificar que component.position existe y tiene valores válidos
            if (!component.position) {
                component.position = { x: 0, y: 0 };
            }
            
            // Verificar que component.size existe y tiene valores válidos
            if (!component.size) {
                component.size = { width: 300, height: 200 };
            }
            
            const componentEl = document.createElement('div');
            componentEl.className = 'thumbnail-component';
            componentEl.style.position = 'absolute';
            componentEl.style.left = `${component.position.x * scale}px`;
            componentEl.style.top = `${component.position.y * scale}px`;
            componentEl.style.width = `${component.size.width * scale}px`;
            componentEl.style.height = `${component.size.height * scale}px`;
            componentEl.style.border = 'none';
            componentEl.style.boxShadow = 'none';
            componentEl.style.overflow = 'hidden';
            
            // Renderizar según el tipo
            switch (component.type) {
                case 'text':
                    componentEl.innerHTML = `
                        <div style="
                            font-size: ${Math.max(8, (component.content.fontSize || 16) * scale)}px;
                            color: ${component.content.color || '#000000'};
                            text-align: ${component.content.align || 'left'};
                            width: 100%;
                            height: 100%;
                            overflow: hidden;
                            text-overflow: ellipsis;
                            padding: 2px;
                            background-color: ${component.content.backgroundColor || 'rgba(255, 255, 255, 0.7)'};
                        ">${component.content.text || ''}</div>
                    `;
                    break;
                    
                case 'image':
                    componentEl.innerHTML = `
                        <img src="${component.content.url}" 
                             style="width: 100%; height: 100%; object-fit: contain;">
                    `;
                    break;
                    
                case 'control_chart':
                case 'time_series':
                    if (component.content.chart_image) {
                        componentEl.innerHTML = `
                            <img src="data:image/png;base64,${component.content.chart_image}" 
                                 style="width: 100%; height: 100%; object-fit: contain;">
                        `;
                    }
                    break;
                    
                case 'value_tree':
                    if (component.content.image) {
                        componentEl.innerHTML = `
                            <img src="data:image/png;base64,${component.content.image}" 
                                 style="width: 100%; height: 100%; object-fit: contain;">
                        `;
                    }
                    break;
                    
                case 'true_data':
                    if (component.content.chart_image) {
                        componentEl.innerHTML = `
                            <img src="data:image/png;base64,${component.content.chart_image}" 
                                 style="width: 100%; height: 100%; object-fit: contain;">
                        `;
                    }
                    break;
                    
                case 'true_data_metrics':
                    // Crear un contenedor para las métricas combinadas
                    const metricsContainer = document.createElement('div');
                    metricsContainer.style.width = '100%';
                    metricsContainer.style.height = '100%';
                    metricsContainer.style.display = 'flex';
                    metricsContainer.style.flexDirection = 'column';
                    
                    // Título
                    const metricsTitle = document.createElement('div');
                    metricsTitle.style.textAlign = 'center';
                    metricsTitle.style.fontWeight = 'bold';
                    metricsTitle.style.marginBottom = '10px';
                    metricsTitle.textContent = component.content.title || 'Métricas';
                    metricsContainer.appendChild(metricsTitle);
                    
                    // Contenedor para las imágenes
                    const imagesContainer = document.createElement('div');
                    imagesContainer.style.display = 'flex';
                    imagesContainer.style.flex = '1';
                    imagesContainer.style.width = '100%';
                    
                    // Histograma
                    const histContainer = document.createElement('div');
                    histContainer.style.flex = '1';
                    histContainer.style.marginRight = '5px';
                    
                    const histTitle = document.createElement('div');
                    histTitle.style.textAlign = 'center';
                    histTitle.style.fontSize = '0.9em';
                    histTitle.style.marginBottom = '5px';
                    histTitle.textContent = component.content.histogram.title || 'Histograma';
                    histContainer.appendChild(histTitle);
                    
                    const histImg = document.createElement('img');
                    histImg.src = `data:image/png;base64,${component.content.histogram.image}`;
                    histImg.alt = 'Histograma';
                    histImg.style.width = '100%';
                    histImg.style.height = 'calc(100% - 20px)';
                    histImg.style.objectFit = 'contain';
                    histContainer.appendChild(histImg);
                    
                    // Boxplot
                    const boxContainer = document.createElement('div');
                    boxContainer.style.flex = '1';
                    boxContainer.style.marginLeft = '5px';
                    
                    const boxTitle = document.createElement('div');
                    boxTitle.style.textAlign = 'center';
                    boxTitle.style.fontSize = '0.9em';
                    boxTitle.style.marginBottom = '5px';
                    boxTitle.textContent = component.content.boxplot.title || 'Boxplot';
                    boxContainer.appendChild(boxTitle);
                    
                    const boxImg = document.createElement('img');
                    boxImg.src = `data:image/png;base64,${component.content.boxplot.image}`;
                    boxImg.alt = 'Boxplot';
                    boxImg.style.width = '100%';
                    boxImg.style.height = 'calc(100% - 20px)';
                    boxImg.style.objectFit = 'contain';
                    boxContainer.appendChild(boxImg);
                    
                    imagesContainer.appendChild(histContainer);
                    imagesContainer.appendChild(boxContainer);
                    metricsContainer.appendChild(imagesContainer);
                    
                    componentEl.appendChild(metricsContainer);
                    break;
            }
            
            innerContainer.appendChild(componentEl);
        });
        
        // Si no hay componentes, mostrar un mensaje
        if (slide.components.length === 0) {
            const emptyMessage = document.createElement('div');
            emptyMessage.className = 'empty-slide-message';
            emptyMessage.textContent = 'Slide vacío';
            emptyMessage.style.display = 'flex';
            emptyMessage.style.justifyContent = 'center';
            emptyMessage.style.alignItems = 'center';
            emptyMessage.style.width = '100%';
            emptyMessage.style.height = '100%';
            emptyMessage.style.color = '#9ca3af';
            innerContainer.appendChild(emptyMessage);
        }
        
        thumbnail.appendChild(innerContainer);
        thumbnailContainer.appendChild(thumbnail);
        
        // Añadir número de slide
        const slideNumber = document.createElement('div');
        slideNumber.className = 'slide-number';
        slideNumber.textContent = index + 1;
        thumbnailContainer.appendChild(slideNumber);
        
        // Añadir botón de eliminar
        const deleteBtn = document.createElement('button');
        deleteBtn.className = 'slide-delete-btn';
        deleteBtn.innerHTML = '<i class="fas fa-times"></i>';
        deleteBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            this.deleteSlide(index);
        });
        thumbnailContainer.appendChild(deleteBtn);
        
        // Calcular la escala correcta después de que el elemento esté en el DOM
        setTimeout(() => {
            const actualWidth = thumbnailContainer.clientWidth;
            if (actualWidth > 0) {
                const newScale = actualWidth / this.slideWidth;
                
                // Actualizar la escala de todos los componentes
                thumbnailContainer.querySelectorAll('.thumbnail-component').forEach(comp => {
                    const originalLeft = parseFloat(comp.style.left) / scale;
                    const originalTop = parseFloat(comp.style.top) / scale;
                    const originalWidth = parseFloat(comp.style.width) / scale;
                    const originalHeight = parseFloat(comp.style.height) / scale;
                    
                    comp.style.left = `${originalLeft * newScale}px`;
                    comp.style.top = `${originalTop * newScale}px`;
                    comp.style.width = `${originalWidth * newScale}px`;
                    comp.style.height = `${originalHeight * newScale}px`;
                    
                    // Actualizar el tamaño de fuente si es un componente de texto
                    const textDiv = comp.querySelector('div');
                    if (textDiv) {
                        const fontSize = parseFloat(textDiv.style.fontSize);
                        if (!isNaN(fontSize)) {
                            const originalFontSize = fontSize / scale;
                            textDiv.style.fontSize = `${Math.max(8, originalFontSize * newScale)}px`;
                        }
                    }
                });
            }
        }, 0);
        
        return thumbnailContainer;
    }

    // Añadir este método para manejar el escalado del lienzo
    handleCanvasScaling() {
        const slideContainer = document.querySelector('.slide-container');
        const slideContent = document.querySelector('.slide-content');
        
        if (!slideContainer || !slideContent) {
            console.error('No se encontraron los elementos necesarios para el escalado');
            return;
        }
        
        // Definir dimensiones base (proporción 16:9)
        this.slideWidth = 1280;
        this.slideHeight = 720;
        
        const updateScale = () => {
            // Obtener dimensiones del contenedor
            const containerWidth = slideContainer.clientWidth;
            const containerHeight = slideContainer.clientHeight;
            
            // Establecer dimensiones base del slide
            slideContent.style.width = `${this.slideWidth}px`;
            slideContent.style.height = `${this.slideHeight}px`;
            
            // Calcular la escala para maximizar el tamaño manteniendo la proporción 16:9
            const scaleX = containerWidth / this.slideWidth;
            const scaleY = containerHeight / this.slideHeight;
            
            // Usar el 100% del espacio disponible sin reducción
            const scale = Math.min(scaleX, scaleY);
            
            // Aplicar la escala directamente al contenedor
            slideContent.style.transform = `scale(${scale})`;
            slideContent.style.transformOrigin = 'center';
            
            // Calcular dimensiones escaladas
            const scaledWidth = this.slideWidth * scale;
            const scaledHeight = this.slideHeight * scale;
            
            // Centrar el contenido perfectamente
            const leftPosition = Math.round((containerWidth - scaledWidth) / 2);
            const topPosition = Math.round((containerHeight - scaledHeight) / 2);
            
            // Aplicar posición
            slideContent.style.position = 'absolute';
            slideContent.style.left = `${leftPosition}px`;
            slideContent.style.top = `${topPosition}px`;
            
            // Asegurar que el contenedor también esté centrado
            slideContainer.style.display = 'flex';
            slideContainer.style.alignItems = 'center';
            slideContainer.style.justifyContent = 'center';
            

        };
        
        // Actualizar la escala inicialmente
        updateScale();
        
        // Actualizar cuando cambie el tamaño de la ventana
        window.addEventListener('resize', updateScale);
        
        // Actualizar también cuando se cargue completamente la página
        window.addEventListener('load', updateScale);
        
        // Eliminar las múltiples actualizaciones que pueden causar el achicamiento progresivo
        // Solo mantener una actualización después de un breve retraso
        setTimeout(updateScale, 500);
    }

    async handleValueTreeSelection() {
        try {
            // Mostrar un indicador de carga inmediatamente
            Swal.fire({
                title: 'Cargando...',
                text: 'Preparando árboles de valor',
                allowOutsideClick: false,
                didOpen: () => {
                    Swal.showLoading();
                }
            });
            
            // Cargar los árboles de valor guardados
            const response = await fetch('/api/slides/saved-value-trees');
            if (!response.ok) {
                throw new Error('Error al cargar árboles de valor');
            }
            
            const trees = await response.json();
            
            // Cerrar el indicador de carga
            Swal.close();
            
            if (trees.length === 0) {
                Swal.fire({
                    icon: 'info',
                    title: 'Sin árboles guardados',
                    text: 'No hay árboles de valor guardados. Puedes crear y guardar árboles desde la sección "Árboles de Valor".',
                    confirmButtonText: 'Entendido'
                });
                return;
            }
            
            // Crear y mostrar el modal de selección
            this.createValueTreeModal(trees);
            
        } catch (error) {
            console.error('Error al cargar árboles de valor:', error);
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'No se pudieron cargar los árboles de valor',
                confirmButtonText: 'Aceptar'
            });
        }
    }
    
    createValueTreeModal(trees) {
        // Crear el modal si no existe
        let modalElement = document.getElementById('selectValueTreeModal');
        if (!modalElement) {
            const modalHTML = `
                <div class="modal fade" id="selectValueTreeModal" tabindex="-1">
                    <div class="modal-dialog modal-lg">
                        <div class="modal-content">
                            <div class="modal-header">
                                <h5 class="modal-title">Seleccionar Árbol de Valor</h5>
                                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                            </div>
                            <div class="modal-body">
                                <div class="row">
                                    <div class="col-md-4">
                                        <div class="list-group" id="valueTreesList">
                                            <!-- Lista de árboles de valor -->
                                        </div>
                                    </div>
                                    <div class="col-md-8 d-none" id="valueTreePreview">
                                        <h5 class="mb-3">Vista previa</h5>
                                        <div id="valueTreeImage" class="chart-images-grid">
                                            <!-- Imagen del árbol seleccionado -->
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            `;
            
            document.body.insertAdjacentHTML('beforeend', modalHTML);
            modalElement = document.getElementById('selectValueTreeModal');
        }
        
        // Llenar el modal con los árboles de valor
        this.populateValueTreeModal(trees, modalElement);
        
        // Mostrar el modal
        const modal = new bootstrap.Modal(modalElement);
        modal.show();
    }
    
    populateValueTreeModal(trees, modalElement) {
        const treesList = modalElement.querySelector('#valueTreesList');
        const treePreview = modalElement.querySelector('#valueTreePreview');
        const treeImage = modalElement.querySelector('#valueTreeImage');
        
        // Limpiar contenido previo
        treesList.innerHTML = '';
        treeImage.innerHTML = '';
        
        // Función para renderizar por lotes
        const renderBatch = (startIndex) => {
            const batchSize = 10;
            const endIndex = Math.min(startIndex + batchSize, trees.length);
            
            for (let i = startIndex; i < endIndex; i++) {
                const tree = trees[i];
                const listItem = document.createElement('a');
                listItem.href = '#';
                listItem.className = 'list-group-item list-group-item-action';
                listItem.dataset.treeId = tree.id;
                
                listItem.innerHTML = `
                    <div class="d-flex w-100 justify-content-between">
                        <h6 class="mb-1">${tree.title}</h6>
                        <small>${new Date(tree.created_at).toLocaleDateString()}</small>
                    </div>
                    <p class="mb-1">${tree.description || 'Sin descripción'}</p>
                `;
                
                // Evento para mostrar la vista previa al hacer clic
                listItem.addEventListener('click', (e) => {
                    e.preventDefault();
                    
                    // Remover clase active de todos los elementos
                    treesList.querySelectorAll('.list-group-item').forEach(item => {
                        item.classList.remove('active');
                    });
                    
                    // Añadir clase active al elemento seleccionado
                    listItem.classList.add('active');
                    
                    // Mostrar vista previa
                    treePreview.classList.remove('d-none');
                    
                    // Mostrar imagen del árbol
                    treeImage.innerHTML = `
                        <div class="preview-card">
                            <img src="data:image/png;base64,${tree.image}" 
                                 class="img-fluid" 
                                 alt="${tree.title}">
                            <div class="mt-3 text-center">
                                <button class="btn btn-primary insert-tree-btn" data-tree-id="${tree.id}">
                                    Insertar Árbol
                                </button>
                            </div>
                        </div>
                    `;
                    
                    // Evento para insertar el árbol
                    treeImage.querySelector('.insert-tree-btn').addEventListener('click', () => {
                        this.insertValueTree(tree.id);
                        modal.hide();
                    });
                });
                
                treesList.appendChild(listItem);
            }
            
            // Si hay más elementos, seguir renderizando
            if (endIndex < trees.length) {
                setTimeout(() => renderBatch(endIndex), 0);
            }
        };
        
        // Iniciar renderizado por lotes
        renderBatch(0);
        
        // Guardar referencia al modal
        const modal = bootstrap.Modal.getInstance(modalElement);
    }
    
    async insertValueTree(treeId) {
        try {
            // Mostrar indicador de carga
            Swal.fire({
                title: 'Insertando...',
                text: 'Añadiendo árbol de valor a la diapositiva',
                allowOutsideClick: false,
                didOpen: () => {
                    Swal.showLoading();
                }
            });
            
            // Obtener datos del árbol
            const response = await fetch(`/api/slides/saved-value-trees/${treeId}`);
            if (!response.ok) {
                throw new Error('Error al obtener datos del árbol');
            }
            
            const tree = await response.json();
            
            // Crear componente
            const component = {
                id: `component-${Date.now()}`,
                type: 'value_tree',
                position: {
                    x: 100,
                    y: 100
                },
                size: {
                    width: 600,
                    height: 400
                },
                content: {
                    tree_id: tree.id,
                    title: tree.title,
                    image: tree.image
                }
            };
            
            // Añadir componente a la diapositiva actual
            this.addComponentToSlide(component);
            
            // Cerrar indicador de carga
            Swal.close();
            
            // Mostrar mensaje de éxito
            Swal.fire({
                icon: 'success',
                title: 'Árbol insertado',
                text: 'El árbol de valor se ha insertado correctamente',
                timer: 1500,
                showConfirmButton: false
            });
            
        } catch (error) {
            console.error('Error al insertar árbol de valor:', error);
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'No se pudo insertar el árbol de valor',
                confirmButtonText: 'Aceptar'
            });
        }
    }

    // Método para cambiar el fondo de la diapositiva actual
    changeSlideBackground(type, value) {
        const currentSlide = this.presentation.slides[this.presentation.currentSlide];
        if (!currentSlide) return;
        
        // Actualizar el fondo en el modelo de datos
        currentSlide.background = { type, value };
        
        // Mostrar indicador de carga para imágenes
        if (type === 'image' && !value.startsWith('data:')) {
            // Es una URL de imagen, mostrar indicador de carga
            const loadingIndicator = document.createElement('div');
            loadingIndicator.className = 'loading-indicator';
            loadingIndicator.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Cargando fondo...';
            document.body.appendChild(loadingIndicator);
            
            // Precargar la imagen para asegurar que se cargue correctamente
            const img = new Image();
            img.onload = () => {
                // Imagen cargada, actualizar UI y eliminar indicador
                this.updateUI();
                document.body.removeChild(loadingIndicator);
            };
            img.onerror = () => {
                // Error al cargar la imagen, mostrar mensaje y eliminar indicador
                console.error('Error al cargar la imagen de fondo:', value);
                this.showError('No se pudo cargar la imagen de fondo');
                document.body.removeChild(loadingIndicator);
            };
            img.src = value;
        } else {
            // Actualizar la visualización inmediatamente para otros tipos
            this.updateUI();
        }
        
        // Guardar los cambios
        this.savePresentation();
    }

    // Método para seleccionar una imagen de fondo
    async selectBackgroundImage() {
        // Crear input de archivo oculto
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = 'image/*';
        
        input.onchange = async (e) => {
            const file = e.target.files[0];
            if (!file) return;
            
            try {
                // Mostrar indicador de carga
                Swal.fire({
                    title: 'Cargando...',
                    text: 'Procesando imagen de fondo',
                    allowOutsideClick: false,
                    didOpen: () => {
                        Swal.showLoading();
                    }
                });
                
                // Convertir imagen a base64
                const base64 = await this.readFileAsDataURL(file);
                
                // Cambiar el fondo
                this.changeSlideBackground('image', base64);
                
                // Cerrar indicador de carga
                Swal.close();
                
            } catch (error) {
                console.error('Error al cargar imagen de fondo:', error);
                Swal.fire({
                    icon: 'error',
                    title: 'Error',
                    text: 'No se pudo cargar la imagen de fondo',
                    confirmButtonText: 'Aceptar'
                });
            }
        };
        
        input.click();
    }

    // Modificar el método updateCurrentSlide para manejar correctamente los componentes
    updateCurrentSlide() {
        if (!this.elements.currentSlide) return;

        // Obtener el slide actual
        const currentSlide = this.presentation.slides[this.presentation.currentSlide];
        if (!currentSlide) return;

        // Limpiar y preparar el contenedor
        this.elements.currentSlide.innerHTML = '';
        this.elements.currentSlide.className = 'slide-content';

        // Aplicar fondo a la diapositiva
        this.applySlideBackground(currentSlide, this.elements.currentSlide);

        // Crear un contenedor interno para los componentes
        // Esto evita que la transformación del lienzo afecte a los componentes
        const componentsContainer = document.createElement('div');
        componentsContainer.className = 'components-container';
        componentsContainer.style.position = 'absolute';
        componentsContainer.style.top = '0';
        componentsContainer.style.left = '0';
        componentsContainer.style.width = '100%';
        componentsContainer.style.height = '100%';
        componentsContainer.style.overflow = 'hidden';
        componentsContainer.style.transformOrigin = 'top left';

        // Renderizar componentes dentro del contenedor interno
        currentSlide.components.forEach(component => {
            const componentEl = this.createComponentElement(component);
            componentsContainer.appendChild(componentEl);
        });

        // Añadir el contenedor de componentes al slide
        this.elements.currentSlide.appendChild(componentsContainer);

        // Ajustar tamaño del slide
        this.adjustSlideSize();
    }

    async handleTrueDataSelection() {
        try {
            // Mostrar indicador de carga
            Swal.fire({
                title: 'Cargando...',
                text: 'Preparando datos de streaming',
                allowOutsideClick: false,
                didOpen: () => {
                    Swal.showLoading();
                }
            });
            
            // Usar datos en caché si están disponibles
            let trueDataItems = this.cachedTrueData;
            
            // Si no hay datos en caché, cargarlos
            if (!trueDataItems) {
                try {
                    // Usar Promise con timeout para evitar esperas infinitas
                    const controller = new AbortController();
                    const timeoutId = setTimeout(() => controller.abort(), 5000);
                    
                    const response = await fetch('/api/true-data/list', {
                        signal: controller.signal,
                        headers: {
                            'Accept': 'application/json',
                            'Cache-Control': 'no-cache'
                        }
                    });
                    
                    clearTimeout(timeoutId);
                    
                    if (!response.ok) {
                        throw new Error(`Error HTTP: ${response.status} ${response.statusText}`);
                    }
                    
                    // Guardar en caché para futuras consultas
                    trueDataItems = await response.json();
                    this.cachedTrueData = trueDataItems;
                    console.log('Datos de streaming precargados en caché:', trueDataItems.length);
                } catch (error) {
                    Swal.close();
                    console.error('Error al cargar datos de streaming:', error);
                    this.showError('No se pudieron cargar los datos de streaming. Intente nuevamente más tarde.');
                    return;
                }
            }
            
            // Cerrar indicador de carga
            Swal.close();
            
            // Verificar si hay datos disponibles
            if (!trueDataItems || trueDataItems.length === 0) {
                this.showError('No hay datos de streaming disponibles. Por favor, guarde algunos datos primero.');
                return;
            }

            // Crear y mostrar el modal
            const modalElement = document.createElement('div');
            modalElement.innerHTML = `
                <div class="modal fade" id="selectTrueDataModal" tabindex="-1">
                    <div class="modal-dialog modal-lg">
                        <div class="modal-content">
                            <div class="modal-header">
                                <h5 class="modal-title">Seleccionar Datos de Streaming</h5>
                                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                            </div>
                            <div class="modal-body">
                                <div class="row">
                                    <div class="col-md-4">
                                        <div class="list-group" id="trueDataList">
                                            <!-- Lista de datos de streaming -->
                                        </div>
                                    </div>
                                    <div class="col-md-8 d-none" id="trueDataPreview">
                                        <h5 class="mb-3">Vista previa</h5>
                                        <div id="trueDataImages" class="chart-images-grid">
                                            <!-- Imágenes de los datos seleccionados -->
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            `;
            
            document.body.appendChild(modalElement);
            
            // Poblar el modal con los datos
            const trueDataList = modalElement.querySelector('#trueDataList');
            const trueDataPreview = modalElement.querySelector('#trueDataPreview');
            
            // Renderizar la lista de elementos en lotes para mejor rendimiento
            const renderBatch = (startIndex) => {
                const batchSize = 10;
                const endIndex = Math.min(startIndex + batchSize, trueDataItems.length);
                
                const fragment = document.createDocumentFragment();
                
                for (let i = startIndex; i < endIndex; i++) {
                    const item = trueDataItems[i];
                    const listItem = document.createElement('a');
                    listItem.href = '#';
                    listItem.className = 'list-group-item list-group-item-action';
                    listItem.dataset.trueDataId = item.id;
                    
                    // Formatear la fecha
                    const createdDate = new Date(item.created_at);
                    const formattedDate = createdDate.toLocaleDateString('es-ES', {
                        day: '2-digit',
                        month: '2-digit',
                        year: 'numeric'
                    });
                    
                    listItem.innerHTML = `
                        <h6 class="mb-1">${item.title}</h6>
                        <p class="mb-1">${item.kpis ? `KPIs: ${item.kpis.join(', ')}` : 'Sin KPIs'}</p>
                        <small>Creado: ${formattedDate}</small>
                    `;
                    
                    // Evento para mostrar la vista previa
                    listItem.addEventListener('click', async (e) => {
                        e.preventDefault();
                        
                        // Quitar selección anterior
                        trueDataList.querySelectorAll('.active').forEach(el => el.classList.remove('active'));
                        
                        // Marcar como seleccionado
                        listItem.classList.add('active');
                        
                        // Mostrar vista previa
                        await this.showTrueDataPreview(item, modalElement);
                        
                        // Mostrar el panel de vista previa
                        trueDataPreview.classList.remove('d-none');
                    });
                    
                    fragment.appendChild(listItem);
                }
                
                trueDataList.appendChild(fragment);
                
                // Si hay más elementos, renderizar el siguiente lote
                if (endIndex < trueDataItems.length) {
                    setTimeout(() => renderBatch(endIndex), 10);
                }
            };
            
            // Iniciar el renderizado por lotes
            renderBatch(0);
            
            // Mostrar el modal
            const modal = new bootstrap.Modal(modalElement.querySelector('.modal'));
            modal.show();
            
            // Limpiar el modal cuando se cierre
            modalElement.querySelector('.modal').addEventListener('hidden.bs.modal', () => {
                modalElement.remove();
            });
            
        } catch (error) {
            console.error('Error al cargar datos de streaming:', error);
            this.showError('Error al cargar datos de streaming');
        }
    }
    
    async showTrueDataPreview(trueData, modalElement) {
        try {
            const trueDataImages = modalElement.querySelector('#trueDataImages');
            trueDataImages.innerHTML = '';
            
            // Mostrar las imágenes disponibles
            if (trueData.charts && Object.keys(trueData.charts).length > 0) {
                // Agrupar las imágenes por tipo y por KPI
                const chartsByType = {};
                const kpiGroups = {};
                
                // Clasificar las imágenes
                for (const [key, data] of Object.entries(trueData.charts)) {
                    if (key === 'overview') {
                        // Vista general
                        chartsByType.overview = chartsByType.overview || [];
                        chartsByType.overview.push({key, data});
                    } else if (key.startsWith('histogram_')) {
                        // Histogramas
                        const kpiId = key.replace('histogram_', '');
                        chartsByType.histograms = chartsByType.histograms || [];
                        chartsByType.histograms.push({key, data, kpiId});
                        
                        // Agrupar por KPI
                        kpiGroups[kpiId] = kpiGroups[kpiId] || {};
                        kpiGroups[kpiId].histogram = {key, data};
                    } else if (key.startsWith('boxplot_')) {
                        // Boxplots
                        const kpiId = key.replace('boxplot_', '');
                        chartsByType.boxplots = chartsByType.boxplots || [];
                        chartsByType.boxplots.push({key, data, kpiId});
                        
                        // Agrupar por KPI
                        kpiGroups[kpiId] = kpiGroups[kpiId] || {};
                        kpiGroups[kpiId].boxplot = {key, data};
                    } else {
                        // Otros tipos
                        chartsByType.others = chartsByType.others || [];
                        chartsByType.others.push({key, data});
                    }
                }
                
                // Crear sección para vista general
                if (chartsByType.overview) {
                    const sectionTitle = document.createElement('h6');
                    sectionTitle.className = 'mt-3 mb-2';
                    sectionTitle.textContent = 'Vista General';
                    trueDataImages.appendChild(sectionTitle);
                    
                    chartsByType.overview.forEach(({key, data}) => {
                        this.createChartPreviewCard(trueData.id, key, data, trueDataImages, modalElement);
                    });
                }
                
                
                // Crear secciones individuales para histogramas y boxplots
                if (chartsByType.histograms) {
                    const sectionTitle = document.createElement('h6');
                    sectionTitle.className = 'mt-4 mb-2';
                    sectionTitle.textContent = 'Histogramas';
                    trueDataImages.appendChild(sectionTitle);
                    
                    chartsByType.histograms.forEach(({key, data}) => {
                        this.createChartPreviewCard(trueData.id, key, data, trueDataImages, modalElement);
                    });
                }
                
                if (chartsByType.boxplots) {
                    const sectionTitle = document.createElement('h6');
                    sectionTitle.className = 'mt-4 mb-2';
                    sectionTitle.textContent = 'Boxplots';
                    trueDataImages.appendChild(sectionTitle);
                    
                    chartsByType.boxplots.forEach(({key, data}) => {
                        this.createChartPreviewCard(trueData.id, key, data, trueDataImages, modalElement);
                    });
                }
                
                if (chartsByType.others) {
                    const sectionTitle = document.createElement('h6');
                    sectionTitle.className = 'mt-4 mb-2';
                    sectionTitle.textContent = 'Otros Gráficos';
                    trueDataImages.appendChild(sectionTitle);
                    
                    chartsByType.others.forEach(({key, data}) => {
                        this.createChartPreviewCard(trueData.id, key, data, trueDataImages, modalElement);
                    });
                }
            } else {
                trueDataImages.innerHTML = `
                    <div class="alert alert-info">
                        No hay imágenes disponibles para estos datos de streaming.
                    </div>
                `;
            }
        } catch (error) {
            console.error('Error al mostrar vista previa de datos de streaming:', error);
            this.showError('Error al mostrar vista previa');
        }
    }
    
    createChartPreviewCard(trueDataId, imageType, data, container, modalElement) {
        const card = document.createElement('div');
        card.className = 'chart-preview-card';
        card.innerHTML = `
            <img src="data:image/png;base64,${data.image}" class="chart-preview-image" alt="${data.title || imageType}">
            <div class="chart-preview-title">${data.title || imageType}</div>
            <div class="text-center mt-2">
                <button class="btn btn-sm btn-primary insert-true-data-btn" data-true-data-id="${trueDataId}" data-image-type="${imageType}">
                    Insertar
                </button>
            </div>
        `;
        
        // Evento para insertar la imagen
        card.querySelector('.insert-true-data-btn').addEventListener('click', async (e) => {
            const trueDataId = e.target.dataset.trueDataId;
            const imageType = e.target.dataset.imageType;
            
            // Cerrar el modal
            bootstrap.Modal.getInstance(modalElement.querySelector('.modal')).hide();
            
            // Insertar la imagen
            await this.insertTrueData(trueDataId, imageType);
        });
        
        container.appendChild(card);
    }
    
    createCombinedMetricsCard(trueDataId, kpiId, histogramData, boxplotData, container, modalElement) {
        const card = document.createElement('div');
        card.className = 'chart-preview-card combined-metrics-card';
        card.innerHTML = `
            <div class="chart-preview-title">Métricas para ${kpiId}</div>
            <div class="d-flex justify-content-between mb-2">
                <div class="w-50 pe-1">
                    <img src="data:image/png;base64,${histogramData.data.image}" class="preview-image" alt="Histograma">
                </div>
                <div class="w-50 ps-1">
                    <img src="data:image/png;base64,${boxplotData.data.image}" class="preview-image" alt="Boxplot">
                </div>
            </div>
            <div class="text-center mt-2">
                <button class="btn btn-sm btn-primary insert-combined-metrics-btn" 
                    data-true-data-id="${trueDataId}" 
                    data-kpi-id="${kpiId}"
                    data-histogram-type="${histogramData.type}"
                    data-boxplot-type="${boxplotData.type}">
                    Insertar
                </button>
            </div>
        `;
        
        card.querySelector('.insert-combined-metrics-btn').addEventListener('click', async (e) => {
            const trueDataId = e.target.dataset.trueDataId;
            const kpiId = e.target.dataset.kpiId;
            const histogramType = e.target.dataset.histogramType;
            const boxplotType = e.target.dataset.boxplotType;
            
            // Cerrar el modal
            bootstrap.Modal.getInstance(modalElement.querySelector('.modal')).hide();
            
            // Insertar las métricas combinadas
            await this.insertCombinedMetrics(trueDataId, kpiId, histogramType, boxplotType);
        });
        
        container.appendChild(card);
    }
    
    // Añadir la función insertTrueData que falta
    async insertTrueData(trueDataId, imageType) {
        try {
            // Mostrar indicador de carga
            Swal.fire({
                title: 'Insertando...',
                text: 'Añadiendo gráfico a la diapositiva',
                allowOutsideClick: false,
                didOpen: () => {
                    Swal.showLoading();
                }
            });
            
            // Obtener los datos completos
            const response = await fetch(`/api/true-data/${trueDataId}`);
            if (!response.ok) {
                throw new Error(`Error al obtener datos de streaming: ${response.status} ${response.statusText}`);
            }
            
            const trueData = await response.json();
            
            // Verificar que la imagen existe
            if (!trueData.charts || !trueData.charts[imageType]) {
                throw new Error('Imagen de gráfico no encontrada');
            }
            
            // Verificar que la imagen tiene datos
            if (!trueData.charts[imageType].image) {
                throw new Error('La imagen del gráfico está vacía');
            }
            
            console.log('Insertando imagen de True Data:', {
                trueDataId,
                imageType,
                imageLength: trueData.charts[imageType].image.length
            });
            
            // Crear el componente
            const component = {
                id: `component-${Date.now()}`,
                type: 'true_data',
                position: {
                    x: 100,
                    y: 100
                },
                size: {
                    width: 600,
                    height: 350
                },
                content: {
                    true_data_id: trueDataId,
                    chart_type: imageType,
                    chart_image: trueData.charts[imageType].image,
                    title: trueData.charts[imageType].title || 'Gráfico de datos',
                    description: trueData.description || ''
                }
            };
            
            // Cerrar indicador de carga
            Swal.close();
            
            // Añadir el componente al slide actual
            this.addComponentToSlide(component);
            
            // Actualizar la UI
            this.updateUI();
            
            this.showSuccess('Gráfico insertado correctamente');
            
        } catch (error) {
            Swal.close();
            console.error('Error al insertar gráfico:', error);
            this.showError(`Error al insertar gráfico: ${error.message}`);
        }
    }
    
    async insertCombinedMetrics(trueDataId, kpiId, histogramType, boxplotType) {
        try {
            // Mostrar indicador de carga
            Swal.fire({
                title: 'Insertando...',
                text: 'Añadiendo métricas combinadas a la diapositiva',
                allowOutsideClick: false,
                didOpen: () => {
                    Swal.showLoading();
                }
            });
            
            // Obtener los datos completos
            const response = await fetch(`/api/true-data/${trueDataId}`);
            if (!response.ok) {
                throw new Error(`Error al obtener datos de streaming: ${response.status} ${response.statusText}`);
            }
            
            const trueData = await response.json();
            
            // Verificar que las imágenes existen
            if (!trueData.charts || !trueData.charts[histogramType] || !trueData.charts[boxplotType]) {
                throw new Error('Imágenes de métricas no encontradas');
            }
            
            // Crear un contenedor para ambas métricas
            const containerComponent = {
                id: `component-${Date.now()}`,
                type: 'true_data_metrics',
                position: {
                    x: 100,
                    y: 100
                },
                size: {
                    width: 800,
                    height: 350
                },
                content: {
                    true_data_id: trueDataId,
                    kpi_id: kpiId,
                    title: `Métricas para ${kpiId}`,
                    description: trueData.description || '',
                    histogram: {
                        type: histogramType,
                        image: trueData.charts[histogramType].image,
                        title: trueData.charts[histogramType].title || 'Histograma'
                    },
                    boxplot: {
                        type: boxplotType,
                        image: trueData.charts[boxplotType].image,
                        title: trueData.charts[boxplotType].title || 'Boxplot'
                    }
                }
            };
            
            // Cerrar indicador de carga
            Swal.close();
            
            // Añadir el componente al slide actual
            this.addComponentToSlide(containerComponent);
            
            // Actualizar la UI
            this.updateUI();
            
            this.showSuccess('Métricas combinadas insertadas correctamente');
            
        } catch (error) {
            Swal.close();
            console.error('Error al insertar métricas combinadas:', error);
            this.showError(`Error al insertar métricas combinadas: ${error.message}`);
        }
    }

    renderComponent(component) {
        const componentEl = document.createElement('div');
        componentEl.className = 'component';
        componentEl.id = component.id;
        componentEl.dataset.id = component.id;
        componentEl.dataset.type = component.type;
        
        // Aplicar posición y tamaño
        componentEl.style.left = `${component.position.x}px`;
        componentEl.style.top = `${component.position.y}px`;
        componentEl.style.width = `${component.size.width}px`;
        componentEl.style.height = `${component.size.height}px`;
        
        // Crear el contenido según el tipo
        const contentEl = document.createElement('div');
        contentEl.className = 'component-content';
        
        switch (component.type) {
            case 'text':
                contentEl.innerHTML = component.content.text || '';
                contentEl.style.fontSize = `${component.content.fontSize || 16}px`;
                contentEl.style.color = component.content.color || '#000000';
                contentEl.style.backgroundColor = component.content.backgroundColor || 'transparent';
                contentEl.style.textAlign = component.content.align || 'left';
                contentEl.style.fontWeight = component.content.bold ? 'bold' : 'normal';
                contentEl.style.fontStyle = component.content.italic ? 'italic' : 'normal';
                contentEl.style.textDecoration = component.content.underline ? 'underline' : 'none';
                contentEl.contentEditable = 'true';
                contentEl.addEventListener('click', () => this.handleTextEdit(componentEl));
                break;
                
            case 'image':
                const img = document.createElement('img');
                img.src = component.content.url;
                img.alt = 'Imagen';
                img.style.width = '100%';
                img.style.height = '100%';
                img.style.objectFit = 'contain';
                contentEl.appendChild(img);
                break;
                
            case 'control_chart':
                this.renderVisualization(component, contentEl);
                break;
                
            case 'time_series':
                this.renderVisualization(component, contentEl);
                break;
                
            case 'value_tree':
                this.renderVisualization(component, contentEl);
                break;
                
            case 'true_data':
                if (component.content.chart_image) {
                    const img = document.createElement('img');
                    img.src = `data:image/png;base64,${component.content.chart_image}`;
                    img.alt = component.content.title || 'Datos de Streaming';
                    img.style.width = '100%';
                    img.style.height = '100%';
                    img.style.objectFit = 'contain';
                    contentEl.appendChild(img);
                } else {
                    contentEl.innerHTML = `
                        <div class="chart-placeholder">
                            <i class="fas fa-stream"></i>
                            <span>Datos de Streaming no disponibles</span>
                        </div>
                    `;
                }
                break;
                
            case 'true_data_metrics':
                // Crear un contenedor para las métricas combinadas
                const metricsContainer = document.createElement('div');
                metricsContainer.style.width = '100%';
                metricsContainer.style.height = '100%';
                metricsContainer.style.display = 'flex';
                metricsContainer.style.flexDirection = 'column';
                
                // Título
                const metricsTitle = document.createElement('div');
                metricsTitle.style.textAlign = 'center';
                metricsTitle.style.fontWeight = 'bold';
                metricsTitle.style.marginBottom = '10px';
                metricsTitle.textContent = component.content.title || 'Métricas';
                metricsContainer.appendChild(metricsTitle);
                
                // Contenedor para las imágenes
                const imagesContainer = document.createElement('div');
                imagesContainer.style.display = 'flex';
                imagesContainer.style.flex = '1';
                imagesContainer.style.width = '100%';
                
                // Histograma
                const histContainer = document.createElement('div');
                histContainer.style.flex = '1';
                histContainer.style.marginRight = '5px';
                
                const histTitle = document.createElement('div');
                histTitle.style.textAlign = 'center';
                histTitle.style.fontSize = '0.9em';
                histTitle.style.marginBottom = '5px';
                histTitle.textContent = component.content.histogram.title || 'Histograma';
                histContainer.appendChild(histTitle);
                
                const histImg = document.createElement('img');
                histImg.src = `data:image/png;base64,${component.content.histogram.image}`;
                histImg.alt = 'Histograma';
                histImg.style.width = '100%';
                histImg.style.height = 'calc(100% - 20px)';
                histImg.style.objectFit = 'contain';
                histContainer.appendChild(histImg);
                
                // Boxplot
                const boxContainer = document.createElement('div');
                boxContainer.style.flex = '1';
                boxContainer.style.marginLeft = '5px';
                
                const boxTitle = document.createElement('div');
                boxTitle.style.textAlign = 'center';
                boxTitle.style.fontSize = '0.9em';
                boxTitle.style.marginBottom = '5px';
                boxTitle.textContent = component.content.boxplot.title || 'Boxplot';
                boxContainer.appendChild(boxTitle);
                
                const boxImg = document.createElement('img');
                boxImg.src = `data:image/png;base64,${component.content.boxplot.image}`;
                boxImg.alt = 'Boxplot';
                boxImg.style.width = '100%';
                boxImg.style.height = 'calc(100% - 20px)';
                boxImg.style.objectFit = 'contain';
                boxContainer.appendChild(boxImg);
                
                imagesContainer.appendChild(histContainer);
                imagesContainer.appendChild(boxContainer);
                metricsContainer.appendChild(imagesContainer);
                
                contentEl.appendChild(metricsContainer);
                break;
        }
        
        componentEl.appendChild(contentEl);
        
        // Añadir controles
        const handleEl = document.createElement('div');
        handleEl.className = 'component-handle';
        handleEl.innerHTML = `
            <span class="handle-button" data-action="edit"><i class="fas fa-edit"></i></span>
            <span class="handle-button" data-action="delete"><i class="fas fa-trash"></i></span>
        `;
        componentEl.appendChild(handleEl);
        
        // Eventos para los controles
        handleEl.querySelector('[data-action="edit"]').addEventListener('click', () => {
            this.editComponent(component);
        });
        
        handleEl.querySelector('[data-action="delete"]').addEventListener('click', () => {
            this.deleteComponent(component);
        });
        
        return componentEl;
    }

    deleteSlide(index) {
        // Confirmar antes de eliminar
        Swal.fire({
            title: '¿Eliminar diapositiva?',
            text: 'Esta acción no se puede deshacer',
            icon: 'warning',
            showCancelButton: true,
            confirmButtonColor: '#dc3545',
            cancelButtonColor: '#6c757d',
            confirmButtonText: 'Eliminar',
            cancelButtonText: 'Cancelar'
        }).then((result) => {
            if (result.isConfirmed) {
                // No permitir eliminar si es la única diapositiva
                if (this.presentation.slides.length === 1) {
                    Swal.fire({
                        icon: 'error',
                        title: 'No se puede eliminar',
                        text: 'Debe haber al menos una diapositiva en la presentación',
                        confirmButtonText: 'Entendido'
                    });
                    return;
                }

                // Eliminar la diapositiva
                this.presentation.slides.splice(index, 1);

                // Si la diapositiva eliminada era la actual o una anterior, ajustar el índice actual
                if (index <= this.presentation.currentSlide) {
                    this.presentation.currentSlide = Math.max(0, this.presentation.currentSlide - 1);
                }

                // Actualizar la UI y guardar
                this.updateUI();
                this.savePresentation();

                // Mostrar mensaje de éxito
                this.showSuccess('Diapositiva eliminada correctamente');
            }
        });
    }
} 
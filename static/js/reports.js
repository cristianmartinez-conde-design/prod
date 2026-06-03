document.addEventListener('DOMContentLoaded', function () {
    // Inicializar lazy loading
    initializeLazyLoading();

    // Inicializar favoritos (solo una vez)
    initializeFavorites();
    
    // Inicializar navegación de tarjetas
    initializeCardNavigation();
});

// ==================== CONTROL DE FAVORITOS ====================
let favoritesInitialized = false;

function initializeFavorites() {
    if (favoritesInitialized) return;
    
    const container = document.querySelector('.reports-container');
    if (container) {
        container.addEventListener('click', function(e) {
            const button = e.target.closest('.favorite-btn');
            if (button) {
                e.preventDefault();
                e.stopPropagation();
                handleFavoriteClick(e);
            }
        });
        favoritesInitialized = true;
        console.log('Favorites initialized');
    }
}

function handleFavoriteClick(e) {
    const button = e.target.closest('.favorite-btn');
    if (!button) return;
    
    e.preventDefault();
    e.stopPropagation();
    
    const reportId = button.getAttribute('data-report-id');
    // LEER el estado ACTUAL del botón
    const isCurrentlyFavorite = button.getAttribute('data-favorite') === 'true';
    const willBeFavorite = !isCurrentlyFavorite;
    
    console.log('Click favorito:', { 
        reportId, 
        isCurrentlyFavorite, 
        willBeFavorite 
    });
    
    // Guardar estado original para restaurar en caso de error
    const icon = button.querySelector('i');
    const originalIconClass = icon.className;
    
    // Mostrar loading
    icon.className = 'bi bi-hourglass-split';
    button.disabled = true;
    
    // Llamar API con el NUEVO estado
    toggleFavoriteAPI(reportId, willBeFavorite)
        .then(response => {
            if (response.success) {
                console.log('API éxito:', response);
                // Actualizar UI con el estado devuelto por el servidor
                updateAllFavoriteButtons(reportId, response.is_favorite);
                updateFavoritesCounter(response.favorites_count);
                
                // Actualizar la sección de favoritos
                if (!response.is_favorite) {
                    removeFromFavoritesSection(reportId);
                } else {
                    addToFavoritesSection(reportId);
                }
            } else {
                throw new Error(response.error || 'Error en el servidor');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            // Restaurar estado original
            icon.className = originalIconClass;
            showErrorMessage('Error al actualizar favorito');
        })
        .finally(() => {
            button.disabled = false;
        });
}

function toggleFavoriteAPI(reportId, isFavorite) {
    const startTime = performance.now();
    console.log(`⏱️ [API START] ${reportId} -> isFavorite=${isFavorite} at ${new Date().toISOString()}`);
    
    return fetch('/api/reports/favorites', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCSRFToken()
        },
        body: JSON.stringify({
            report_id: reportId
        })
    })
    .then(response => {
        const duration = Math.round(performance.now() - startTime);
        console.log(`⏱️ [API RESPONSE] ${duration}ms - Status: ${response.status}`);
        return response.json();
    })
    .then(data => {
        const duration = Math.round(performance.now() - startTime);
        console.log(`⏱️ [API COMPLETE] ${duration}ms - Data:`, data);
        return data;
    })
    .catch(error => {
        const duration = Math.round(performance.now() - startTime);
        console.error(`⏱️ [API ERROR] ${duration}ms - Error:`, error);
        throw error;
    });
}

function updateAllFavoriteButtons(reportId, isFavorite) {
    console.log('Actualizando todos los botones:', reportId, 'a favorito=', isFavorite);
    
    const allButtons = document.querySelectorAll(`.favorite-btn[data-report-id="${reportId}"]`);
    console.log(`Encontrados ${allButtons.length} botones`);
    
    allButtons.forEach(button => {
        const icon = button.querySelector('i');
        if (isFavorite) {
            icon.className = 'bi bi-star-fill favorite-active';
            button.setAttribute('data-favorite', 'true');
        } else {
            icon.className = 'bi bi-star favorite-inactive';
            button.setAttribute('data-favorite', 'false');
        }
    });
}

function updateFavoritesCounter(count) {
    const counter = document.getElementById('favorites-counter');
    if (counter) {
        counter.textContent = `${count} reportes guardados`;
    }
}

function removeFromFavoritesSection(reportId) {
    console.log('Removiendo de sección favoritos:', reportId);
    
    const favoritesContainer = document.getElementById('favoritesContent');
    if (!favoritesContainer) return;
    
    // Buscar y eliminar la tarjeta
    const cardToRemove = favoritesContainer.querySelector(`[data-report-id="${reportId}"]`);
    if (cardToRemove) {
        const cardElement = cardToRemove.closest('.card, .simple-card');
        if (cardElement) {
            cardElement.style.animation = 'fadeOut 0.3s ease';
            setTimeout(() => {
                cardElement.remove();
                
                // Verificar si quedan favoritos
                const remainingCards = favoritesContainer.querySelectorAll('.card, .simple-card');
                if (remainingCards.length === 0) {
                    showEmptyFavoritesMessage();
                }
            }, 300);
        }
    } else {
        console.log('No se encontró la tarjeta en favoritos');
    }
}

function addToFavoritesSection(reportId) {
    console.log('Agregando a sección favoritos:', reportId);
    
    const favoritesContainer = document.getElementById('favoritesContent');
    if (!favoritesContainer) return;
    
    // VERIFICAR si ya existe ANTES de agregar
    const existingCard = favoritesContainer.querySelector(`[data-report-id="${reportId}"]`);
    if (existingCard) {
        console.log('El reporte YA existe en favoritos, no se duplica');
        return;
    }
    
    // Eliminar mensaje vacío si existe
    const emptyMessage = document.getElementById('empty-favorites-message');
    if (emptyMessage) {
        emptyMessage.remove();
    }
    
    const reportData = findReportData(reportId);
    if (!reportData) {
        console.error('No se encontraron datos del reporte:', reportId);
        return;
    }
    
    let favoritesList = document.getElementById('favorites-list');
    if (!favoritesList) {
        favoritesList = document.createElement('div');
        favoritesList.id = 'favorites-list';
        favoritesList.className = 'card-list';
        favoritesContainer.appendChild(favoritesList);
    }
    
    // Verificar nuevamente dentro de favoritesList
    if (favoritesList.querySelector(`[data-report-id="${reportId}"]`)) {
        console.log('El reporte YA existe en favorites-list');
        return;
    }
    
    const favoriteCard = createFavoriteCardHTML(reportData);
    const tempDiv = document.createElement('div');
    tempDiv.innerHTML = favoriteCard;
    const newCard = tempDiv.firstElementChild;
    
    newCard.setAttribute('data-report-id', reportId);
    newCard.style.opacity = '0';
    newCard.style.transform = 'translateY(-10px)';
    favoritesList.appendChild(newCard);
    
    reinitializeLazyLoading();
    
    setTimeout(() => {
        newCard.style.transition = 'all 0.3s ease';
        newCard.style.opacity = '1';
        newCard.style.transform = 'translateY(0)';
    }, 50);
}

function showEmptyFavoritesMessage() {
    const favoritesContainer = document.getElementById('favoritesContent');
    if (!favoritesContainer) return;
    
    const favoritesList = document.getElementById('favorites-list');
    if (favoritesList) {
        favoritesList.remove();
    }
    
    if (!document.getElementById('empty-favorites-message')) {
        const emptyMessage = document.createElement('div');
        emptyMessage.id = 'empty-favorites-message';
        emptyMessage.innerHTML = `
            <div class="category-empty-content">
                <div class="empty-icon-bg">
                    <i class="bi bi-graph-up" style="font-size:1.7rem;color:#8ca3b6;"></i>
                </div>
                <div class="empty-message">No hay contenido en esta categoría</div>
            </div>
        `;
        favoritesContainer.appendChild(emptyMessage);
    }
}

function getReportsData() {
    if (!window.reportsData) {
        const dataScript = document.getElementById('reports-data');
        if (dataScript) {
            try {
                window.reportsData = JSON.parse(dataScript.textContent);
            } catch (e) {
                console.error('Error parsing reports data:', e);
                window.reportsData = [];
            }
        }
    }
    return window.reportsData;
}

function findReportData(reportId) {
    const reportsData = getReportsData();
    if (!reportsData || reportsData.length === 0) {
        return null;
    }
    
    const report = reportsData.find(r => r.name_id === reportId);
    if (report) {
        return {
            name_id: report.name_id,
            title: report.title,
            description: report.description || '',
            icon: report.icon || 'bi bi-file-earmark',
            periodicity: report.periodicity || 'Diario',
            update_time: report.update_time || 'Reciente',
            kpi_number: report.kpi_number,
            indicators: report.indicators || [],
            url_img: report.url_img,
            url: report.url,
            open_mode: report.open_mode || 'internal'
        };
    }
    return null;
}

function getReportUrlFromDOM(reportId) {
    const button = document.querySelector(`.favorite-btn[data-report-id="${reportId}"]`);
    if (button) {
        const card = button.closest('.card-clickable');
        if (card) {
            return card.getAttribute('data-report-url');
        }
    }
    return null;
}

function createFavoriteCardHTML(reportData) {
    const getBadgeClass = (periodicity) => {
        const badgeClasses = {
            'Diario': 'badge-daily',
            'Semanal': 'badge-weekly', 
            'Mensual': 'badge-monthly'
        };
        return badgeClasses[periodicity] || 'badge-monthly';
    };
    
    const formatPercentage = (value) => `${value}%`;
    
    let kpisSection = '';
    if (reportData.kpi_number && reportData.kpi_number > 0) {
        kpisSection = `
            <div class="d-flex align-items-center gap-1">
                <span class="simple-card-kpi">${reportData.kpi_number}</span>
                <span class="simple-card-label">KPIs</span>
            </div>
        `;
    }
    
    let indicatorsSection = '';
    if (reportData.indicators && reportData.indicators.length > 0) {
        const indicatorBadges = reportData.indicators.map(ind => {
            const value = ind.percentage ? formatPercentage(ind.value) : ind.value;
            return `<span class="badge badge-${ind.color}">${value} • ${ind.name}</span>`;
        }).join('');
        
        indicatorsSection = `
            <div class="d-flex flex-wrap gap-1 align-items-start">
                ${indicatorBadges}
            </div>
        `;
    }
    
    let contentSection = '';
    if (kpisSection || indicatorsSection) {
        contentSection = `
            <div class="d-flex align-items-center gap-2 mb-3 flex-wrap" style="min-height: 50px;">
                ${kpisSection}
                ${indicatorsSection}
            </div>
        `;
    } else {
        contentSection = `<div class="d-flex align-items-center gap-2 mb-3 flex-wrap" style="min-height: 50px;"></div>`;
    }

    let imageSection = '';
    if (reportData.url_img) {
        imageSection = `
            <div style="height: 10px;"></div>
            <div class="card-img-container">
                <img data-src="/static/${reportData.url_img}" class="card-img-table lazy-load" alt="Imagen Preview" />
                <div class="image-placeholder">
                    <i class="bi bi-graph-up" style="font-size: 1.5rem; color: #b0bfc7;"></i>
                </div>
            </div>
        `;
    }
    
    const reportUrl = getReportUrlFromDOM(reportData.name_id) || reportData.url;
    
    return `
        <div class="card card-custom p-3 card-clickable d-flex flex-column" 
             data-report-url="${reportUrl}" 
             data-report-id="${reportData.name_id}"
             data-open-mode="${reportData.open_mode}"
             style="cursor: pointer;">
            <div class="d-flex justify-content-between align-items-center mb-3">
                <div class="d-flex align-items-center gap-1">
                    <span class="card-title-info">${reportData.title}</span>
                    <span data-bs-toggle="tooltip" title="${reportData.description}" style="cursor:pointer;">
                        <i class="bi bi-info-circle" style="color:#8ca3b6;"></i>
                    </span>
                </div>
                <div class="d-flex align-items-center gap-1">
                    <button type="button" class="btn p-0 icon-bg favorite-btn" style="background:#fff4d1; border:none;" 
                            data-report-id="${reportData.name_id}" 
                            data-favorite="true">
                        <i class="bi bi-star-fill" style="font-size:1.2rem; color:#b58a44;"></i>
                    </button>
                    <span class="icon-bg" style="background:#eaf6f1;">
                        <i class="${reportData.icon}" style="font-size:1.3rem; color:#86c1b5;"></i>
                    </span>
                </div>
            </div>
            ${contentSection}
            ${imageSection}
            <div class="d-flex justify-content-between align-items-center mt-2">
                <span class="badge ${getBadgeClass(reportData.periodicity)}">${reportData.periodicity}</span>
                <span class="card-updated">Actualizado ${reportData.update_time}</span>
            </div>
        </div>
    `;
}

function showErrorMessage(message) {
    console.error(message);
    // Puedes cambiar esto por un toast notification más elegante
    alert(message);
}

function getCSRFToken() {
    const token = document.querySelector('meta[name="csrf-token"]');
    return token ? token.getAttribute('content') : null;
}

// ==================== LAZY LOADING ====================
function initializeLazyLoading() {
    const lazyImages = document.querySelectorAll('img.lazy-load');
    
    function loadImage(img) {
        const src = img.getAttribute('data-src');
        if (src) {
            img.src = src;
            img.addEventListener('load', function() {
                img.classList.add('loaded');
                img.removeAttribute('data-src');
            });
            img.addEventListener('error', function() {
                console.warn('Error loading image:', src);
            });
        }
    }

    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    loadImage(entry.target);
                    observer.unobserve(entry.target);
                }
            });
        }, { rootMargin: '100px' });

        lazyImages.forEach(img => imageObserver.observe(img));
    } else {
        lazyImages.forEach(img => loadImage(img));
    }
}

function reinitializeLazyLoading() {
    const newLazyImages = document.querySelectorAll('img.lazy-load[data-src]');
    
    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    const src = img.getAttribute('data-src');
                    if (src) {
                        img.src = src;
                        img.classList.add('loaded');
                        img.removeAttribute('data-src');
                    }
                    observer.unobserve(img);
                }
            });
        }, { rootMargin: '100px' });

        newLazyImages.forEach(img => imageObserver.observe(img));
    } else {
        newLazyImages.forEach(img => {
            const src = img.getAttribute('data-src');
            if (src) {
                img.src = src;
                img.classList.add('loaded');
                img.removeAttribute('data-src');
            }
        });
    }
}

// ==================== NAVEGACIÓN DE TARJETAS ====================
function initializeCardNavigation() {
    document.addEventListener('click', handleCardClick);
}

function handleCardClick(e) {
    const card = e.target.closest('.card-clickable');
    if (!card) return;

    if (e.target.closest('.favorite-btn')) return;
    if (e.target.closest('[data-bs-toggle="tooltip"]')) return;
    
    const url = card.getAttribute('data-report-url');
    const openMode = card.getAttribute('data-open-mode') || 'internal';
    
    if (url) {
        if (openMode === 'tab' || openMode === 'external') {
            window.open(url, '_blank');
        } else {
            window.location.href = url;
        }
    }
}
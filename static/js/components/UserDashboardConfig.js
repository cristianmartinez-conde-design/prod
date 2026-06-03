// app/static/js/components/UserDashboardConfig.js

class UserDashboardConfig {
    constructor() {
        this.selectedKpis = [];
        this.allAvailableKpis = [];
        this.maxKpis = 4;
        this.init();
    }

    init() {
        this.loadAvailableKpis();
        this.bindEvents();
        this.loadUserConfig();
    }

	async loadAvailableKpis() {
		try {
		  const res = await fetch('/api/user-dashboard/available-kpis');
		  const data = await res.json();
		  if (data.success) {
			this.allAvailableKpis = (data.kpis || []).filter(k => k.cia === 'AMSA'); // 👈 solo AMSA
			this.renderFullKpiList();
		  }
		} catch (e) { console.error('Error loading available KPIs:', e); }
	  }

    async loadUserConfig() {
        try {
            const response = await fetch('/api/user-dashboard/config');
            const data = await response.json();
            if (data.success) {
                this.selectedKpis = data.kpis || [];
                this.renderSelectedKpis();
                this.updateSelectedCount();
                this.updateFullKpiListCheckboxes();
            }
        } catch (error) {
            console.error('Error loading user config:', error);
        }
    }

    bindEvents() {
        // Search Input
        document.getElementById('kpiSearchInput').addEventListener('input', (e) => {
            this.handleSearchInput(e.target.value);
        });

        // Apply Button
        document.getElementById('applyKpiConfigBtn').addEventListener('click', () => {
            this.saveUserConfig();
        });

        // Modal shown
        document.getElementById('userDashboardConfigModal').addEventListener('shown.bs.modal', () => {
            document.getElementById('kpiSearchInput').focus();
        });
    }

    handleSearchInput(query) {
        const resultsContainer = document.getElementById('kpiSearchResults');
        if (!query.trim()) {
            resultsContainer.style.display = 'none';
            return;
        }

        const filteredKpis = this.allAvailableKpis.filter(kpi => 
            kpi.name.toLowerCase().includes(query.toLowerCase()) ||
            kpi.cia.toLowerCase().includes(query.toLowerCase()) ||
            kpi.category.toLowerCase().includes(query.toLowerCase())
        );

        this.renderSearchResults(filteredKpis);
    }

    renderSearchResults(kpis) {
        const resultsContainer = document.getElementById('kpiSearchResults');
        resultsContainer.innerHTML = '';

        if (kpis.length === 0) {
            resultsContainer.style.display = 'none';
            return;
        }

        kpis.forEach(kpi => {
            // Evitar mostrar KPIs ya seleccionados
            if (this.selectedKpis.some(selected => selected.kpi_id === kpi.id)) {
                return;
            }

            // Evitar mostrar si ya se alcanzó el máximo
            if (this.selectedKpis.length >= this.maxKpis) {
                return;
            }

            const item = document.createElement('a');
            item.href = '#';
            item.className = 'list-group-item list-group-item-action';
            item.innerHTML = `
                <div class="d-flex w-100 justify-content-between">
                    <h6 class="mb-1">${kpi.name}</h6>
                    <small>${kpi.cia} - ${kpi.category}</small>
                </div>
            `;
            item.addEventListener('click', (e) => {
                e.preventDefault();
                this.addSelectedKpi(kpi);
                resultsContainer.style.display = 'none';
                document.getElementById('kpiSearchInput').value = '';
            });
            resultsContainer.appendChild(item);
        });

        resultsContainer.style.display = 'block';
    }

	enableDragSort() {
		const container = document.getElementById('selectedKpisContainer');
		let dragIndex = null;
	  
		container.addEventListener('dragstart', (e) => {
		  const item = e.target.closest('[data-kpi-id]');
		  if (!item) return;
		  dragIndex = Array.from(container.children).indexOf(item);
		  e.dataTransfer.effectAllowed = 'move';
		});
	  
		container.addEventListener('dragover', (e) => {
		  e.preventDefault();
		  const over = e.target.closest('[data-kpi-id]');
		  if (!over) return;
		  const rect = over.getBoundingClientRect();
		  const after = (e.clientX - rect.left) / rect.width > 0.5;
		  over.style.borderLeft  = after ? '' : '2px dashed #0d6efd';
		  over.style.borderRight = after ? '2px dashed #0d6efd' : '';
		});
	  
		container.addEventListener('dragleave', (e) => {
		  const over = e.target.closest('[data-kpi-id]');
		  if (over) { over.style.borderLeft = over.style.borderRight = ''; }
		});
	  
		container.addEventListener('drop', (e) => {
		  e.preventDefault();
		  const over = e.target.closest('[data-kpi-id]');
		  Array.from(container.children).forEach(el => el.style.borderLeft = el.style.borderRight = '');
		  if (!over || dragIndex === null) return;
	  
		  const from = dragIndex;
		  const to = Array.from(container.children).indexOf(over);
		  if (from === to) return;
	  
		  const item = this.selectedKpis.splice(from, 1)[0];
		  this.selectedKpis.splice(to, 0, item);
		  this.renderSelectedKpis();   // re-render y vuelve a habilitar drag
		  this.updateSelectedCount();
		  this.updateFullKpiListCheckboxes();
		});
	}
	  


    renderFullKpiList() {
        const container = document.getElementById('fullKpiList');
        container.innerHTML = '';

        this.allAvailableKpis.forEach(kpi => {
            const listItem = document.createElement('label');
            listItem.className = 'list-group-item d-flex align-items-center';
            listItem.innerHTML = `
                <input type="checkbox" class="form-check-input me-2 kpi-checkbox" data-kpi-id="${kpi.id}" data-kpi-name="${kpi.name}" data-kpi-cia="${kpi.cia}">
                <div class="ms-2">
                    <h6 class="mb-0">${kpi.name}</h6>
                    <small class="text-muted">${kpi.cia} - ${kpi.category}</small>
                </div>
            `;
            container.appendChild(listItem);

            // Agregar evento al checkbox
            const checkbox = listItem.querySelector('.kpi-checkbox');
            checkbox.addEventListener('change', (e) => {
                if (e.target.checked) {
                    this.addSelectedKpi({
                        id: e.target.getAttribute('data-kpi-id'),
                        name: e.target.getAttribute('data-kpi-name'),
                        cia: e.target.getAttribute('data-kpi-cia')
                    });
                } else {
                    this.removeSelectedKpi(e.target.getAttribute('data-kpi-id'));
                }
            });
        });
    }

    updateFullKpiListCheckboxes() {
        // Actualizar el estado de los checkboxes en la lista completa
        document.querySelectorAll('.kpi-checkbox').forEach(checkbox => {
            const kpiId = checkbox.getAttribute('data-kpi-id');
            const isChecked = this.selectedKpis.some(selected => selected.kpi_id === kpiId);
            checkbox.checked = isChecked;
        });
    }

    addSelectedKpi(kpi) {
        if (this.selectedKpis.length >= this.maxKpis) {
            return;
        }

        this.selectedKpis.push({
            kpi_id: kpi.id,
            title_override: kpi.name,
            cia: kpi.cia,
            icon: 'chart-bar',
            color: 'primary'
        });

        this.renderSelectedKpis();
        this.updateSelectedCount();
        this.updateFullKpiListCheckboxes();
    }

    removeSelectedKpi(kpiId) {
        this.selectedKpis = this.selectedKpis.filter(kpi => kpi.kpi_id !== kpiId);
        this.renderSelectedKpis();
        this.updateSelectedCount();
        this.updateFullKpiListCheckboxes();
    }

	renderSelectedKpis() {
		const container = document.getElementById('selectedKpisContainer');
		container.innerHTML = '';
	  
		this.selectedKpis.forEach(kpi => {
		  const badge = document.createElement('span');
		  badge.className = 'badge bg-primary text-white d-flex align-items-center me-2 mb-2';
		  badge.style = 'padding: 0.5rem; font-size: 0.9rem; cursor: grab;';
		  badge.setAttribute('draggable', 'true');
		  badge.setAttribute('data-kpi-id', kpi.kpi_id);
		  badge.innerHTML = `
			<i class="fa-solid fa-grip-vertical me-2" title="Arrastra para reordenar"></i>
			${kpi.title_override}
			<button type="button" class="btn-close btn-close-white ms-2" style="font-size: 0.7rem;"></button>
		  `;
		  badge.querySelector('.btn-close').addEventListener('click', () => {
			this.removeSelectedKpi(kpi.kpi_id);
		  });
		  container.appendChild(badge);
		});
	  
		this.enableDragSort();
	}

    updateSelectedCount() {
        const countBadge = document.getElementById('selectedKpiCount');
        const alert = document.getElementById('maxKpisAlert');
        
        countBadge.textContent = `${this.selectedKpis.length}/${this.maxKpis}`;
        
        if (this.selectedKpis.length >= this.maxKpis) {
            alert.classList.remove('d-none');
        } else {
            alert.classList.add('d-none');
        }
    }

    async saveUserConfig() {
        try {
            const response = await fetch('/api/user-dashboard/config', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ kpis: this.selectedKpis })
            });

            const data = await response.json();
            if (data.success) {
                // Recargar la página para aplicar los cambios
                location.reload();
            } else {
                alert('Error al guardar la configuración: ' + data.error);
            }
        } catch (error) {
            console.error('Error saving user config:', error);
            alert('Error al guardar la configuración.');
        }
    }
}

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    window.UserDashboardConfig = new UserDashboardConfig();
});
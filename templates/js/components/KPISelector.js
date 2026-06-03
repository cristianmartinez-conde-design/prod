App.Components.KPISelector = class {
    constructor(options = {}) {
        console.log('KPISelector - Iniciando constructor');
        
        // Opciones por defecto
        this.options = {
            procesoSelectId: 'proceso-select',
            subprocesoSelectId: 'subproceso-select',
            kpiSelectId: 'kpi-select',
            isMultiple: false,
            ...options
        };

        console.log('KPISelector - Opciones configuradas:', this.options);

        // Elementos del DOM
        this.procesoSelect = document.getElementById(this.options.procesoSelectId);
        this.subprocesoSelect = document.getElementById(this.options.subprocesoSelectId);
        this.kpiSelect = document.getElementById(this.options.kpiSelectId);

        // Validar elementos requeridos
        if (!this.procesoSelect || !this.subprocesoSelect || !this.kpiSelect) {
            console.error('KPISelector - No se encontraron elementos necesarios del DOM', {
                proceso: this.procesoSelect,
                subproceso: this.subprocesoSelect,
                kpi: this.kpiSelect
            });
            return;
        }

        // Verificar que kpiData está disponible
        if (typeof kpiData === 'undefined') {
            console.error('KPISelector - kpiData no está definido');
            return;
        }

        console.log('KPISelector - Elementos del DOM encontrados');
        
        // Inicializar
        this.init();
    }

    init() {
        console.log('KPISelector - Iniciando inicialización');
        
        this.loadProcesos();
        this.procesoSelect.addEventListener('change', () => this.handleProcesoChange());
        this.subprocesoSelect.addEventListener('change', () => this.filterKPIs());
        
        if (window.jQuery && window.jQuery.fn.select2) {
            console.log('KPISelector - Select2 disponible, inicializando');
            this.initializeSelect2();
        } else {
            console.warn('KPISelector - Select2 no está disponible');
        }

        this.filterKPIs();
    }

    loadProcesos() {
        console.log('KPISelector - Cargando procesos');
        
        const procesos = [...new Set(kpiData
            .filter(k => k.proceso)
            .map(k => k.proceso))]
            .sort();

        console.log('KPISelector - Procesos encontrados:', procesos);

        this.procesoSelect.innerHTML = '<option value="">Todos</option>' + 
            procesos.map(p => `<option value="${p}">${p}</option>`).join('');
    }

    handleProcesoChange() {
        const selectedProceso = this.procesoSelect.value;
        console.log('KPISelector - Proceso seleccionado:', selectedProceso);
        
        // Actualizar subprocesos
        const subprocesos = [...new Set(kpiData
            .filter(k => k.proceso === selectedProceso && k.sub_proceso)
            .map(k => k.sub_proceso))]
            .sort();

        console.log('KPISelector - Subprocesos encontrados:', subprocesos);

        this.subprocesoSelect.innerHTML = '<option value="">Todos</option>' + 
            subprocesos.map(sp => `<option value="${sp}">${sp}</option>`).join('');

        this.filterKPIs();
    }

    filterKPIs() {
        console.log('KPISelector - Filtrando KPIs');
        
        const selectedProceso = this.procesoSelect.value;
        const selectedSubproceso = this.subprocesoSelect.value;

        console.log('KPISelector - Filtros actuales:', { proceso: selectedProceso, subproceso: selectedSubproceso });

        const filteredKPIs = kpiData.filter(kpi => {
            if (!kpi.id_kpi_visualizacion) return false;
            if (selectedProceso && kpi.proceso !== selectedProceso) return false;
            if (selectedSubproceso && kpi.sub_proceso !== selectedSubproceso) return false;
            return true;
        });

        console.log('KPISelector - KPIs filtrados:', filteredKPIs);

        if (this.options.isMultiple) {
            const selectedKPIs = $(this.kpiSelect).val() || [];
            console.log('KPISelector - KPIs seleccionados actuales:', selectedKPIs);
            this.updateKPIOptions(filteredKPIs, selectedKPIs);
        } else {
            this.updateKPIOptions(filteredKPIs);
        }
    }

    updateKPIOptions(kpis, selectedValues = []) {
        console.log('KPISelector - Actualizando opciones de KPI', {
            total: kpis.length,
            seleccionados: selectedValues.length
        });
    
        const currentOrder = this._selectedOrder || [];
        
        const currentValues = this.options.isMultiple ? $(this.kpiSelect).val() || [] : [];
        const selectedKPIs = selectedValues.length > 0 ? selectedValues : currentValues;
    
        this._selectedOrder = currentOrder;
    
        let options = '';
        if (!this.options.isMultiple) {
            options += '<option value="">Seleccione un KPI</option>';
        }
    
        kpis.forEach(kpi => {
            if (!selectedKPIs.includes(kpi.id_kpi)) {
                options += `<option value="${kpi.id_kpi}">${kpi.id_kpi_visualizacion}</option>`;
            }
        });
    
        this._selectedOrder.forEach(kpiId => {
            const kpi = kpis.find(k => k.id_kpi === kpiId);
            if (kpi) {
                options += `<option value="${kpi.id_kpi}" selected>${kpi.id_kpi_visualizacion}</option>`;
            }
        });
    
        this.kpiSelect.innerHTML = options;
    
        if (window.jQuery && $(this.kpiSelect).data('select2')) {
            $(this.kpiSelect).trigger('change');
        }
    }

    _reorderSelectedOptions() {
        const $select = $(this.kpiSelect);
        const selectedOptions = $select.find('option:selected').get();
        
        selectedOptions.sort((a, b) => {
            const aIndex = this._selectedOrder.indexOf(a.value);
            const bIndex = this._selectedOrder.indexOf(b.value);
            return aIndex - bIndex;
        });
    
        selectedOptions.forEach(option => {
            $(option).detach().appendTo($select);
        });
    
        $select.trigger('change');
    }
    
    initializeSelect2() {
        const select2Options = {
            placeholder: 'Seleccione KPI(s)',
            allowClear: true,
            width: '100%',
            multiple: this.options.isMultiple,
            templateSelection: (data, container) => {
                return data.text;
            },
        };
    
        if (this.options.isMultiple) {
            this.kpiSelect.setAttribute('multiple', 'multiple');
        }
    
        console.log('KPISelector - Inicializando Select2 con opciones:', select2Options);
        $(this.kpiSelect).select2(select2Options);
    
        if (this.options.isMultiple) {
            this._selectedOrder = [];
    
            $(this.kpiSelect).on('select2:select', (e) => {
                const id = e.params.data.id;
                if (!this._selectedOrder.includes(id)) {
                    this._selectedOrder.push(id);
                }
                this._reorderSelectedOptions();
            });
    
            $(this.kpiSelect).on('select2:unselect', (e) => {
                const id = e.params.data.id;
                this._selectedOrder = this._selectedOrder.filter(item => item !== id);
            });
        }
    }

    // Método para obtener los KPIs seleccionados
    getSelectedKPIs() {
        const selectedKPIs = this.options.isMultiple ? 
            $(this.kpiSelect).val() || [] : 
            (this.kpiSelect.value ? [this.kpiSelect.value] : []);
            
        console.log('KPISelector - KPIs seleccionados:', selectedKPIs);
        return selectedKPIs;
    }
}; 
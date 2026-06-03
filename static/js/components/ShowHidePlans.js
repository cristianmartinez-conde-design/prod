document.addEventListener('DOMContentLoaded', async function() {

    const tableName = 'plans'; // tabla que manejamos
    const colMap = {
        'F3+9': [13, 21],
        'O6+6': [14, 22]
    };

	// helper: ¿está visible (no display:none y no dentro de .d-none)?
	function isVisibleTable(tbl) {
		if (!tbl) return false;
		if (tbl.offsetParent === null) return false;         // display:none
		if (tbl.closest('.d-none')) return false;            // oculto por clase
		return true;
	}

	// --- Recalcular colspans de los headers de grupo (DAY/WTD/MTD/YTD) ---
	function updateGroupColspans(targetTable = null) {
		const tables = targetTable ? [targetTable] : Array.from(document.querySelectorAll("table.data-table"));
		tables.forEach(table => {
			if (!isVisibleTable(table)) return;

			const thead = table.tHead;
			if (!thead || !thead.rows || !thead.rows.length) return;

			const rows = Array.from(thead.rows);
			const groupRow = rows[0];                        // 1ª fila: DAY/WTD/MTD/YTD
			const headerRow = rows[rows.length - 1];          // última fila: PM, R, BG, F3+9, ...
			const nestedRow = rows.length > 2 ? rows[1] : null; // fila de fechas (si existe)
			const headerCells = Array.from(headerRow.cells);

			// Snapshot por tabla (una sola vez)
			if (!groupRow.hasAttribute("data-colspan-snapshot")) {
				let start = 0;
				Array.from(groupRow.cells).forEach(th => {
					const span = th.colSpan || 1;
					th.dataset.startIndex = String(start);
					th.dataset.endIndex = String(start + span); // [start, end)
					th.dataset.originalColspan = String(span);
					start += span;
				});
				groupRow.setAttribute("data-colspan-snapshot", "1");

				if (nestedRow && nestedRow.cells.length === groupRow.cells.length) {
					let start2 = 0;
					Array.from(nestedRow.cells).forEach(th => {
						const span = th.colSpan || 1;
						th.dataset.startIndex = String(start2);
						th.dataset.endIndex = String(start2 + span);
						th.dataset.originalColspan = String(span);
						start2 += span;
					});
					nestedRow.setAttribute("data-colspan-snapshot", "1");
				}
			}

			const countVisibleInRange = (start, end) => {
				let n = 0;
				for (let i = start; i < end; i++) {
					const cell = headerCells[i];
					if (!cell) continue;
					const hidden = cell.style.display === "none" || cell.classList.contains("d-none");
					if (!hidden) n++;
				}
				return n;
			};

			const applyForRow = (row) => {
				if (!row) return;
				Array.from(row.cells).forEach(th => {
					const start = parseInt(th.dataset.startIndex ?? "0", 10);
					const end = parseInt(th.dataset.endIndex ?? "0", 10);
					const visible = countVisibleInRange(start, end);

					if (visible <= 0) {
						th.style.display = "none";
						th.colSpan = 1;
					} else {
						th.style.display = "";
						th.colSpan = visible;
					}
				});
			};

			// aplicar a la fila de grupos y (si corresponde) a la de fechas
			applyForRow(groupRow);
			if (nestedRow && nestedRow.cells.length === groupRow.cells.length) {
				applyForRow(nestedRow);
			}

			// 🔎 DEBUG
			// console.log("[Plans] updateGroupColspans aplicado a:", table.id || table.getAttribute('id') || '(sin id)');
		});
	}



    async function fetchColumnConfig() {
        try {
            const res = await fetch(`/api/columns/${tableName}`);
            if (!res.ok) throw new Error('No se pudo obtener la configuración');
            const data = await res.json();
            return data; // { 'F3+9': true, 'O6+6': false }
        } catch (e) {
            console.warn(e);
            return {};
        }
    }

    async function saveColumnConfig(columns) {
        try {
            await fetch(`/api/columns/${tableName}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(columns)
            });
        } catch (e) {
            console.warn("Error guardando configuración:", e);
        }
    }

    function applyColumnVisibility(config) {
        Object.keys(config).forEach(colName => {
            const indices = colMap[colName];
            if (!indices) return;
            const isVisible = config[colName];
            // Icon
            const icon = document.querySelector(`.col-toggle[data-col="${colName}"] .eye-icon`);
            if(icon) icon.classList.toggle('hidden', !isVisible);
            // Columns
            document.querySelectorAll('table.data-table tr').forEach(row => {
                indices.forEach(idx => {
                    const cell = row.children[idx];
                    if(cell) cell.style.display = isVisible ? '' : 'none';
                });
            });
        });
		updateGroupColspans();
    }

    function toggleColumn(colName) {
        const indices = colMap[colName];
        if (!indices) return;
        const icon = document.querySelector(`.col-toggle[data-col="${colName}"] .eye-icon`);
        const currentlyVisible = !icon.classList.contains('hidden');
        icon.classList.toggle('hidden', currentlyVisible);
        document.querySelectorAll('table.data-table tr').forEach(row => {
            indices.forEach(idx => {
                const cell = row.children[idx];
                if(cell) cell.style.display = currentlyVisible ? 'none' : '';
            });
        });
        // Guardar cambios en backend
        columnConfig[colName] = !currentlyVisible;
        saveColumnConfig(columnConfig);
		updateGroupColspans();
    }

    // --- Inicialización ---
    let columnConfig = await fetchColumnConfig();
    applyColumnVisibility(columnConfig);

    // Click en los ojos
    document.querySelectorAll('.col-toggle').forEach(toggle => {
        toggle.addEventListener('click', function() {
            const colName = this.getAttribute('data-col');
            toggleColumn(colName);
        });
    });

    // --- Aplicar estado global guardado (para cuando cambias de scope) ---
    function applyGlobalState() {
        document.querySelectorAll('.col-toggle').forEach(toggle => {
            const colName = toggle.getAttribute('data-col');
            const icon = toggle.querySelector('.eye-icon');
            const isVisible = !icon.classList.contains('hidden');
            // Si ya está oculto, vuelve a aplicar el ocultamiento
            if (!isVisible) {
                toggleColumn(colName);
            }
        });
    }

    // Ejemplo: cuando cambias de scope
	document.addEventListener('scopeChanged', (ev) => {
		requestAnimationFrame(() => {
		  applyColumnVisibility(columnConfig);
		  const sel = ev?.detail?.visibleTableSelector;
		  const tbl = sel ? document.querySelector(sel) : null;
		  updateGroupColspans(tbl || undefined);
		});
	  });
	  
    // --- Resto de tu código draggable modal ---
    const modal = document.getElementById('editPlansModal');
    const dialog = modal.querySelector('.modal-dialog');
    let isDragging = false, offsetX, offsetY, draggableEnabled=false;
    let initialWidth = null;

    modal.addEventListener('shown.bs.modal', function () {
        initialWidth = dialog.offsetWidth + "px";
    });

    dialog.addEventListener('mousedown', function (e) {
        if(e.target.tagName==='BUTTON'|| e.target.closest('button') || e.target.classList.contains('eye-icon')) return;
        if(!draggableEnabled){
            const rect = dialog.getBoundingClientRect();
            dialog.style.position = 'absolute';
            dialog.style.left = rect.left + 'px';
            dialog.style.top = rect.top + 'px';
            dialog.style.width = initialWidth;
            draggableEnabled = true;
        }
        isDragging = true;
        offsetX = e.clientX - dialog.getBoundingClientRect().left;
        offsetY = e.clientY - dialog.getBoundingClientRect().top;
        dialog.style.cursor = 'move';
    });

    document.addEventListener('mousemove', function (e) {
        if(!isDragging) return;
        dialog.style.left = `${e.clientX - offsetX}px`;
        dialog.style.top = `${e.clientY - offsetY}px`;
    });

    document.addEventListener('mouseup', function() {
        isDragging=false;
        dialog.style.cursor='default';
    });

});

// Variables globales
let editUserModal;

document.addEventListener('DOMContentLoaded', function() {
    // Inicializar el modal solo si existe el elemento
    const editUserModalElement = document.getElementById('editUserModal');
    if (editUserModalElement) {
        editUserModal = new bootstrap.Modal(editUserModalElement);
    }
    
    // Inicializar selectAll checkbox
    const selectAll = document.getElementById('selectAll');
    if (selectAll) {
        selectAll.addEventListener('change', function() {
            document.querySelectorAll('.user-checkbox').forEach(checkbox => {
                checkbox.checked = selectAll.checked;
            });
        });
    }

    // Inicializar formulario de filtros
    const filterForm = document.getElementById('filterForm');
    if (filterForm) {
        filterForm.addEventListener('submit', function(e) {
            e.preventDefault();
            applyFilters();
        });
    }
});

// Funciones de filtrado
function applyFilters() {
    const formData = new FormData(document.getElementById('filterForm'));
    const params = new URLSearchParams(formData);
    
    fetch(`/admin/users/filter?${params.toString()}`)
        .then(response => response.json())
        .then(data => {
            updateUsersTable(data.users);
        })
        .catch(error => {
            console.error('Error:', error);
            showToast('Error al aplicar filtros', 'error');
        });
}

function resetFilters() {
    document.getElementById('filterForm').reset();
    applyFilters();
}

// Funciones de la tabla
function refreshTable() {
    const button = event.target.closest('button');
    const icon = button.querySelector('i');
    
    icon.classList.add('fa-spin');
    button.disabled = true;
    
    setTimeout(() => {
        location.reload();
    }, 500);
}

function exportToExcel() {
    const table = document.querySelector('table');
    const wb = XLSX.utils.table_to_book(table, {sheet: "Usuarios"});
    XLSX.writeFile(wb, "usuarios.xlsx");
}

// Funciones de edición de rol
function toggleRoleEdit(button) {
    const cell = button.closest('td');
    const displayDiv = cell.querySelector('.role-display');
    const editDiv = cell.querySelector('.role-edit');
    const select = editDiv.querySelector('select');
    
    if (displayDiv.style.display !== 'none') {
        console.log('Mostrando editor de rol');
        displayDiv.style.display = 'none';
        editDiv.style.display = 'block';
        
        const badge = displayDiv.querySelector('.badge');
        if (badge.classList.contains('bg-danger')) select.value = 'admin';
        else if (badge.classList.contains('bg-primary')) select.value = 'user';
        else if (badge.classList.contains('bg-secondary')) select.value = 'guest';
        else select.value = '';
    } else {
        console.log('Ocultando editor de rol');
        displayDiv.style.display = 'flex';
        editDiv.style.display = 'none';
        editDiv.querySelector('.apply-role-btn').style.display = 'none';
    }
}

function handleRoleChange(select, userId) {
    const applyBtn = select.closest('.role-edit').querySelector('.apply-role-btn');
    const currentRole = select.closest('td')
                             .querySelector('.role-display .badge')
                             .textContent.trim().toLowerCase();
    
    let currentValue;
    switch (currentRole) {
        case 'administrador': currentValue = 'admin'; break;
        case 'usuario': currentValue = 'user'; break;
        case 'invitado': currentValue = 'guest'; break;
        default: currentValue = '';
    }
    
    console.log(`Cambio de rol - Usuario: ${userId}`);
    console.log(`Rol actual: ${currentRole} (${currentValue})`);
    console.log(`Nuevo rol seleccionado: ${select.value}`);
    
    applyBtn.style.display = select.value !== currentValue ? 'inline-block' : 'none';
}

function updateUserRole(userId, newRole) {
    if (!newRole) {
        showToast('Por favor selecciona un rol', 'warning');
        return;
    }
    
    console.log(`Iniciando actualización de rol - Usuario: ${userId}`);
    console.log(`Nuevo rol: ${newRole}`);
    
    const formData = new FormData();
    formData.append('role', newRole);
    
    fetch(`/admin/users/${userId}`, {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            throw new Error(data.error);
        }
        console.log('Respuesta del servidor:', data);
        
        // Actualizar la UI sin recargar
        const userRow = document.querySelector(`tr[data-user-id="${userId}"]`);
        if (userRow) {
            const roleCell = userRow.querySelector('.role-display');
            const badge = roleCell.querySelector('.badge');
            
            // Actualizar el badge según el nuevo rol
            badge.className = 'badge';
            switch(newRole) {
                case 'admin':
                    badge.classList.add('bg-danger');
                    badge.textContent = 'Administrador';
                    break;
                case 'user':
                    badge.classList.add('bg-primary');
                    badge.textContent = 'Usuario';
                    break;
                case 'guest':
                    badge.classList.add('bg-secondary');
                    badge.textContent = 'Invitado';
                    break;
            }
            
            // Ocultar el editor
            roleCell.style.display = 'flex';
            roleCell.nextElementSibling.style.display = 'none';
        }
        
        showToast(data.message || 'Rol actualizado exitosamente', 'success');
    })
    .catch(error => {
        console.error('Error:', error);
        showToast('Error al actualizar el rol: ' + error.message, 'error');
    });
}

// Función para guardar cambios del usuario
function saveUserChanges() {
    const userId = document.getElementById('editUserId').value;
    
    if (!userId || userId === 'null' || userId === 'undefined') {
        console.error('ID de usuario no válido:', userId);
        Swal.fire({
            icon: 'error',
            title: 'Error',
            text: 'ID de usuario no válido'
        });
        return;
    }

    // Mostrar indicador de carga
    const saveButton = document.querySelector('#editUserModal .btn-primary');
    const originalText = saveButton.innerHTML;
    saveButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Guardando...';
    saveButton.disabled = true;

    // Crear FormData con los valores directamente
    const formData = new FormData();
    const newRole = document.getElementById('editUserRole').value;
    
    // Debug para verificar los valores antes de enviar
    console.log('Valores a enviar:', {
        userId,
        name: document.getElementById('editUserName').value,
        role: newRole,
        group: document.getElementById('editUserGroup').value,
        area: document.getElementById('editUserArea').value
    });

    // Añadir los campos al FormData
    formData.append('name', document.getElementById('editUserName').value);
    formData.append('role', newRole);
    formData.append('group', document.getElementById('editUserGroup').value);
    formData.append('area', document.getElementById('editUserArea').value);

    // Validar campos requeridos
    if (!formData.get('name') || !formData.get('role')) {
        Swal.fire({
            icon: 'warning',
            title: 'Campos requeridos',
            text: 'Por favor complete los campos nombre y rol'
        });
        saveButton.innerHTML = originalText;
        saveButton.disabled = false;
        return;
    }

    // Confirmar cambio de rol si es a admin
    if (newRole === 'admin') {
        Swal.fire({
            title: '¿Estás seguro?',
            text: "Vas a dar permisos de administrador a este usuario",
            icon: 'warning',
            showCancelButton: true,
            confirmButtonColor: '#3085d6',
            cancelButtonColor: '#d33',
            confirmButtonText: 'Sí, continuar',
            cancelButtonText: 'Cancelar'
        }).then((result) => {
            if (result.isConfirmed) {
                performUpdate(userId, formData, saveButton, originalText);
            } else {
                saveButton.innerHTML = originalText;
                saveButton.disabled = false;
            }
        });
    } else {
        performUpdate(userId, formData, saveButton, originalText);
    }
}

// Función para editar usuario
function editUser(userId) {
    if (!userId || userId === 'null' || userId === 'undefined') {
        console.error('ID de usuario no válido:', userId);
        Swal.fire({
            icon: 'error',
            title: 'Error',
            text: 'ID de usuario no válido'
        });
        return;
    }

    fetch(`/admin/users/${userId}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`Error ${response.status}: ${response.statusText}`);
            }
            return response.json();
        })
        .then(user => {
            if (!user || !user.id) {
                throw new Error('Datos de usuario inválidos');
            }

            // Llenar los campos del formulario
            document.getElementById('editUserId').value = user.id;
            document.getElementById('editUserName').value = user.name || '';
            document.getElementById('editUserRole').value = user.role || '';
            document.getElementById('editUserGroup').value = user.settings?.group || '';
            document.getElementById('editUserArea').value = user.settings?.area || '';
            
            // Mostrar el modal
            editUserModal.show();
        })
        .catch(error => {
            console.error('Error:', error);
            Swal.fire({
                icon: 'error',
                title: 'Error',
                text: 'Error al cargar datos del usuario: ' + error.message
            });
        });
}

// Función auxiliar para realizar la actualización
function performUpdate(userId, formData, saveButton, originalText) {
    fetch(`/admin/users/${userId}`, {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            Swal.fire({
                icon: 'success',
                title: 'Éxito',
                text: 'Cambios guardados correctamente',
                timer: 1500,
                showConfirmButton: false
            }).then(() => {
                location.reload();
            });
        } else {
            throw new Error(data.error || 'Error desconocido');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        Swal.fire({
            icon: 'error',
            title: 'Error',
            text: 'Error al guardar los cambios: ' + error.message
        });
    })
    .finally(() => {
        saveButton.innerHTML = originalText;
        saveButton.disabled = false;
    });
}

// Funciones de eliminación
function confirmDelete(userId, userName) {
    if (confirm(`¿Estás seguro de que deseas eliminar al usuario ${userName}?`)) {
        deleteUser(userId);
    }
}

function deleteUser(userId) {
    fetch(`/admin/users/${userId}/delete`, {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) throw new Error(data.error);
        location.reload();
    })
    .catch(error => {
        console.error('Error:', error);
        showToast('Error al eliminar usuario: ' + error.message, 'error');
    });
}

// Función auxiliar para mostrar mensajes
function showToast(message, type = 'info') {
    const toast = new bootstrap.Toast(document.createElement('div'));
    toast._element.className = `toast align-items-center text-white bg-${type} border-0`;
    toast._element.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    document.body.appendChild(toast._element);
    toast.show();
    
    toast._element.addEventListener('hidden.bs.toast', function() {
        this.remove();
    });
} 


// Función para exportar logs
function exportLogsToExcel() {
    const formData = new FormData(document.getElementById('filterForm'));
    const params = new URLSearchParams(formData);

    Swal.fire({
        title: 'Exportar Logs',
        text: '¿Desea exportar los registros de actividad de los usuarios filtrados?',
        icon: 'question',
        showCancelButton: true,
        confirmButtonText: 'Exportar',
        cancelButtonText: 'Cancelar',
        showLoaderOnConfirm: true,
        preConfirm: () => {
            return fetch(`/admin/users/export-logs-data?${params.toString()}`)
                .then(response => {
                    if (!response.ok) throw new Error('Error en la exportación');
                    return response.json();
                })
                .catch(error => {
                    Swal.showValidationMessage(`Error: ${error.message}`);
                });
        }
    }).then((result) => {
        if (result.isConfirmed) {
            const logsData = result.value;

            if (!logsData || logsData.length === 0) {
                Swal.fire('Info', 'No hay registros para exportar', 'info');
                return;
            }

            const data = [
                ['Nombre', 'Email', 'Rol', 'Grupo', 'Área', 'Acción', 'Ruta', 'Fecha', 'Hora', 'Timestamp'],
                ...logsData.map(log => {
                    const utcDate = new Date(log.timestamp + 'Z');

                    const options = { timeZone: 'America/Santiago' };

                    const fecha = utcDate.toLocaleDateString('es-CL', {
                        ...options,
                        day: '2-digit',
                        month: '2-digit',
                        year: 'numeric'
                    });

                    const hora = utcDate.toLocaleTimeString('es-CL', {
                        ...options,
                        hour: '2-digit',
                        minute: '2-digit',
                        second: '2-digit',
                        hour12: true
                    });

                    // Construir manualmente el timestamp en zona horaria chilena
                    const tzDate = new Intl.DateTimeFormat('sv-SE', {
                        ...options,
                        year: 'numeric',
                        month: '2-digit',
                        day: '2-digit',
                        hour: '2-digit',
                        minute: '2-digit',
                        second: '2-digit'
                    }).format(utcDate).replace(' ', 'T');

                    const chileIso = `${tzDate}.000`; // sin Z, es hora local

                    return [
                        log.name,
                        log.email,
                        log.role,
                        log.group || '',
                        log.area || '',
                        log.action,
                        log.route,
                        fecha,
                        hora,
                        chileIso
                    ];
                })
            ];

            const wb = XLSX.utils.book_new();
            const ws = XLSX.utils.aoa_to_sheet(data);

            ws['!cols'] = [
                { wch: 20 }, { wch: 25 }, { wch: 15 },
                { wch: 15 }, { wch: 15 }, { wch: 15 },
                { wch: 30 }, { wch: 15 }, { wch: 15 },
                { wch: 25 }
            ];

            XLSX.utils.book_append_sheet(wb, ws, "Logs Usuarios");
            XLSX.writeFile(wb, "logs_usuarios.xlsx");

            Swal.fire('Éxito', `Se exportaron ${logsData.length} registros`, 'success');
        }
    });
}
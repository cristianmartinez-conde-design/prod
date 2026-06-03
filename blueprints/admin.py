from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, make_response
from flask_login import login_required, current_user
from ..models.role import UserRole, Permission
from ..services.user_service import UserService
from ..services.role_service import RoleService
from app.utils.cosmos_helpers import get_tickets_container
from functools import wraps
from flask import current_app
from ..utils.decorators import role_required, permission_required
from app.models.ticket import Ticket
from datetime import datetime
import uuid
import io
from ..services.log_service import LogService

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
	@wraps(f)
	def decorated_function(*args, **kwargs):
		
		# 1. Comprobar si está autenticado
		if not current_user.is_authenticated:
			# Si es una petición AJAX (API), devolver JSON
			if request.is_xhr or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
				return jsonify({'error': 'Autenticación requerida', 'success': False}), 401
			
			# Si es una navegación normal, redirigir
			flash('Por favor inicia sesión primero.', 'warning')
			return redirect(url_for('auth.login'))
			
		# 2. Comprobar si es admin
		if not current_user.is_admin():
			# Si es una petición AJAX (API), devolver JSON
			if request.is_xhr or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
				return jsonify({'error': 'Acceso denegado. Se requieren privilegios de administrador.', 'success': False}), 403
			
			# Si es una navegación normal, redirigir
			flash('Acceso denegado. Se requieren privilegios de administrador.', 'error')
			return redirect(url_for('views.home'))
			
		return f(*args, **kwargs)
	return decorated_function

@admin_bp.route('/admin')
@login_required
@role_required('admin')  # Solo administradores
def admin_panel():
	try:
		user_service = UserService()
		role_service = RoleService()
		
		# Obtener usuarios y roles
		
		users = user_service.get_all_users()
		roles = role_service.get_all_roles()
		
		# Obtener tickets
		container = get_tickets_container()
		tickets = []
		query = "SELECT * FROM c WHERE c.type = 'ticket'"
		for item in container.query_items(query=query, enable_cross_partition_query=True):
			tickets.append(Ticket.from_dict(item))
		
		# Log para depuración
		current_app.logger.info(f"Total usuarios recuperados: {len(users)}")
		current_app.logger.info(f"Total tickets recuperados: {len(tickets)}")
		
		# Obtener grupos y áreas únicos de manera segura
		valid_users = [user for user in users if hasattr(user, 'settings') and user.settings]
		groups = sorted(list(set(
			user.settings.group 
			for user in valid_users 
			if user.settings.group
		)))
		areas = sorted(list(set(
			user.settings.area 
			for user in valid_users 
			if user.settings.area
		)))
		
		return render_template(
			'admin/panel.html',
			users=users,
			roles=roles,
			tickets=tickets,
			groups=groups,
			areas=areas,
			current_user=current_user
		)
							
	except Exception as e:
		current_app.logger.error(f"Error en admin panel: {str(e)}")
		current_app.logger.exception("Traceback completo:")
		flash('Error al cargar el panel de administración', 'error')
		return redirect(url_for('views.home'))

@admin_bp.route('/admin/users/<user_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin')  # Solo administradores
def manage_user(user_id):
	user_service = UserService()
	
	if request.method == 'GET':
		user = user_service.get_user_by_id(user_id)
		if user:
			return jsonify(user.to_dict())
		return jsonify({'error': 'Usuario no encontrado'}), 404
		
	elif request.method == 'POST':
		try:
			data = {}
			form_data = request.form
			
			if form_data.get('role'):
				data['role'] = form_data.get('role')

			# Obtener y validar datos del formulario
			if form_data.get('name'):
				data['name'] = form_data.get('name')
			if form_data.get('group'):
				if 'settings' not in data:
					data['settings'] = {}
				data['settings']['group'] = form_data.get('group')
			if form_data.get('area'):
				if 'settings' not in data:
					data['settings'] = {}
				data['settings']['area'] = form_data.get('area')
			
			current_app.logger.info(f"Actualizando usuario {user_id} con datos: {data}")
			
			# Obtener usuario actual para preservar configuraciones existentes
			current_user_data = user_service.get_user_by_id(user_id)
			if not current_user_data:
				return jsonify({'error': 'Usuario no encontrado'}), 404

			# Preservar configuraciones existentes
			if 'settings' in data:
				current_settings = current_user_data.settings.to_dict() if current_user_data.settings else {}
				current_settings.update(data['settings'])
				data['settings'] = current_settings

			result = user_service.update_user(user_id, data)
			if result:
				current_app.logger.info(f"Usuario actualizado exitosamente: {result.to_dict()}")
				return jsonify({
					'success': True,
					'message': 'Usuario actualizado correctamente',
					'user': result.to_dict()
				}), 200
			else:
				current_app.logger.error("Error al actualizar usuario: resultado nulo")
				return jsonify({'error': 'No se pudo actualizar el usuario'}), 400
				
		except Exception as e:
			current_app.logger.error(f"Error actualizando usuario: {str(e)}")
			return jsonify({'error': str(e)}), 500

@admin_bp.route('/admin/users/<user_id>/delete', methods=['POST'])
@login_required
@role_required('admin')  # Solo administradores
def delete_user(user_id):
	try:
		user_service = UserService()
		if user_service.delete_user(user_id):
			flash('Usuario eliminado exitosamente', 'success')
			return jsonify({'success': True}), 200
		else:
			flash('Error al eliminar usuario', 'error')
			return jsonify({'error': 'No se pudo eliminar el usuario'}), 400
	except Exception as e:
		current_app.logger.error(f"Error eliminando usuario: {str(e)}")
		return jsonify({'error': str(e)}), 500

@admin_bp.route('/admin/users/filter')
@login_required
@role_required('admin')  # Solo administradores
def filter_users():
	group = request.args.get('group')
	area = request.args.get('area')
	role = request.args.get('role')
	
	user_service = UserService()
	users = user_service.filter_users(group=group, area=area, role=role)
	
	return jsonify({'users': [user.to_dict() for user in users]})

@admin_bp.route('/admin/users/bulk-update', methods=['POST'])
@login_required
@role_required('admin')  # Solo administradores
def bulk_update_users():
	data = request.get_json()
	user_ids = data.get('users', [])
	role = data.get('role')
	group = data.get('group')
	
	user_service = UserService()
	success = user_service.bulk_update_users(user_ids, role=role, group=group)
	
	if success:
		return jsonify({'message': 'Users updated successfully'}), 200
	return jsonify({'error': 'Error updating users'}), 400

@admin_bp.route('/admin/roles', methods=['GET'])
@login_required
@permission_required(Permission.GESTIONAR_ROLES.value)
def manage_roles():
	"""Gestión de roles"""
	try:
		# Obtener todos los permisos disponibles
		all_permissions = [p.value for p in Permission]
		
		# Permisos para usuarios estándar (excluir permisos administrativos)
		user_permissions = [p.value for p in Permission if p not in [
			Permission.GESTIONAR_USUARIOS, 
			Permission.GESTIONAR_ROLES
		]]
		
		# Permisos básicos para invitados
		guest_permissions = [
			Permission.VER_DASHBOARD.value, 
			Permission.VER_REPORTES.value
		]
		
		return render_template(
			'admin/roles.html',
			all_permissions=all_permissions,
			user_permissions=user_permissions,
			guest_permissions=guest_permissions
		)
	except Exception as e:
		current_app.logger.error(f"Error en gestión de roles: {str(e)}")
		return render_template('error.html', error=str(e))

@admin_bp.route('/admin/roles', methods=['POST'])
@login_required
@role_required('admin')  # Solo administradores
def create_role():
	role_service = RoleService()
	data = request.get_json()
	
	try:
		role = role_service.create_role(data)
		return jsonify(role), 201
	except Exception as e:
		return jsonify({'error': str(e)}), 400

@admin_bp.route('/admin/roles/<role_id>', methods=['PUT'])
@login_required
@role_required('admin')  # Solo administradores
def update_role(role_id):
	role_service = RoleService()
	data = request.get_json()
	
	try:
		role = role_service.update_role(role_id, data)
		if role:
			return jsonify(role)
		return jsonify({'error': 'Role not found'}), 404
	except ValueError as e:
		return jsonify({'error': str(e)}), 400

@admin_bp.route('/admin/roles/<role_id>', methods=['DELETE'])
@login_required
@role_required('admin')  # Solo administradores
def delete_role(role_id):
	role_service = RoleService()
	try:
		if role_service.delete_role(role_id):
			return '', 204
		return jsonify({'error': 'Role not found'}), 404
	except ValueError as e:
		return jsonify({'error': str(e)}), 400

@admin_bp.route('/admin/roles/<role_id>', methods=['GET'])
@login_required
@role_required('admin')  # Solo administradores
def get_role(role_id):
	role_service = RoleService()
	role = role_service.get_role_by_id(role_id)
	if role:
		return jsonify(role.to_dict())
	return jsonify({'error': 'Role not found'}), 404

@admin_bp.route('/admin/users')
@login_required
@role_required('admin')  # Solo administradores
def users_panel():
	return render_template('admin/users_panel.html')

@admin_bp.route('/admin/settings')
@login_required
@role_required('admin')  # Solo administradores
def admin_settings():
	return render_template('admin/settings.html')

@admin_bp.route('/admin/logs')
@login_required
@role_required('admin')  # Solo administradores
def admin_logs():
	return render_template('admin/logs.html')

# Endpoint temporal para testing de roles (solo en desarrollo)
@admin_bp.route('/admin/test/switch-role/<user_id>/<role>')
@login_required
def test_switch_role(user_id, role):
	if not current_app.debug:
		return jsonify({'error': 'Este endpoint solo está disponible en modo desarrollo'}), 403
		
	try:
		user_service = UserService()
		current_app.logger.info(f"""
		Cambiando rol temporalmente:
		Usuario ID: {user_id}
		Rol actual: {current_user.role}
		Nuevo rol: {role}
		""")
		
		# Guardar rol actual para poder restaurarlo
		if not hasattr(current_app, '_original_roles'):
			current_app._original_roles = {}
		current_app._original_roles[user_id] = current_user.role
		
		# Actualizar rol
		result = user_service.update_user(user_id, {'role': role})
		if result:
			flash(f'Rol cambiado temporalmente a: {role}', 'success')
			return redirect(url_for('views.home'))
		else:
			flash('Error al cambiar rol', 'error')
			return redirect(url_for('admin.admin_panel'))
			
	except Exception as e:
		current_app.logger.error(f"Error en switch_role: {str(e)}")
		flash(f'Error: {str(e)}', 'error')
		return redirect(url_for('admin.admin_panel'))

# Endpoint para restaurar el rol original
@admin_bp.route('/admin/test/restore-role/<user_id>')
@login_required
def test_restore_role(user_id):
	if not current_app.debug:
		return jsonify({'error': 'Este endpoint solo está disponible en modo desarrollo'}), 403
		
	try:
		if hasattr(current_app, '_original_roles') and user_id in current_app._original_roles:
			original_role = current_app._original_roles[user_id]
			user_service = UserService()
			
			current_app.logger.info(f"""
			Restaurando rol original:
			Usuario ID: {user_id}
			Rol actual: {current_user.role}
			Rol original: {original_role}
			""")
			
			result = user_service.update_user(user_id, {'role': original_role})
			if result:
				del current_app._original_roles[user_id]
				flash(f'Rol restaurado a: {original_role}', 'success')
				return redirect(url_for('views.home'))
			else:
				flash('Error al restaurar rol', 'error')
		else:
			flash('No hay rol original guardado para restaurar', 'warning')
			
		return redirect(url_for('admin.admin_panel'))
			
	except Exception as e:
		current_app.logger.error(f"Error en restore_role: {str(e)}")
		flash(f'Error: {str(e)}', 'error')
		return redirect(url_for('admin.admin_panel'))

@admin_bp.route('/admin/tickets')
@login_required
def get_tickets():
	try:
		container = get_tickets_container()
		tickets = []
		
		# Aplicar filtros si existen
		tipo = request.args.get('tipo')
		estado = request.args.get('estado')
		
		query = "SELECT * FROM c WHERE c.type = 'ticket'"
		if tipo:
			query += f" AND c.tipo = '{tipo}'"
		if estado:
			resuelto = estado == 'resuelto'
			query += f" AND c.resuelto = {str(resuelto).lower()}"
		
		# Ordenar por fecha de creación (más recientes primero)
		query += " ORDER BY c.fecha_creacion DESC"
		
		for item in container.query_items(query=query, enable_cross_partition_query=True):
			tickets.append(Ticket.from_dict(item))
		
		if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
			# Si es una petición AJAX, devolver JSON
			return jsonify([ticket.to_dict() for ticket in tickets])
		else:
			# Si es una petición normal, devolver HTML
			return render_template('admin/tickets_panel.html', tickets=tickets)
			
	except Exception as e:
		current_app.logger.error(f"Error al obtener tickets: {str(e)}")
		return jsonify({'error': str(e)}), 500

@admin_bp.route('/admin/tickets/<ticket_id>/resolve', methods=['POST'])
@login_required
def resolve_ticket(ticket_id):
	try:
		container = get_tickets_container()
		
		# Buscar el ticket
		query = f"SELECT * FROM c WHERE c.type = 'ticket' AND c.id = '{ticket_id}'"
		tickets = list(container.query_items(query=query, enable_cross_partition_query=True))
		
		if not tickets:
			return jsonify({'error': 'Ticket no encontrado'}), 404
		
		ticket_data = tickets[0]
		ticket_data['resuelto'] = True
		ticket_data['fecha_resolucion'] = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
		
		# Actualizar el ticket
		container.upsert_item(body=ticket_data)
		
		return jsonify({'message': 'Ticket actualizado correctamente'})
	except Exception as e:
		current_app.logger.error(f"Error al resolver ticket: {str(e)}")
		return jsonify({'error': str(e)}), 500

@admin_bp.route('/admin/tickets/<ticket_id>', methods=['DELETE'])
@login_required
def delete_ticket(ticket_id):
	try:
		container = get_tickets_container()
		
		# Buscar el ticket
		query = f"SELECT * FROM c WHERE c.type = 'ticket' AND c.id = '{ticket_id}'"
		tickets = list(container.query_items(query=query, enable_cross_partition_query=True))
		
		if not tickets:
			return jsonify({'error': 'Ticket no encontrado'}), 404
		
		# Eliminar el ticket
		container.delete_item(item=tickets[0]['id'], partition_key=tickets[0]['id'])
		
		return jsonify({'message': 'Ticket eliminado correctamente'})
	except Exception as e:
		current_app.logger.error(f"Error al eliminar ticket: {str(e)}")
		return jsonify({'error': str(e)}), 500 
	

@admin_bp.route('/admin/users/export-logs-data')
@login_required
@role_required('admin')
def export_users_logs_data():
	try:
		# Obtener filtros
		group = request.args.get('group', None)
		area = request.args.get('area', None)
		role = request.args.get('role', None)
		
		# # Obtener usuarios filtrados
		# user_service = UserService()
		# users = user_service.filter_users(group=group, area=area, role=role)
		# user_emails = [user.email for user in users]

		# print(user_emails)
		
		# # Obtener logs
		# log_service = LogService()
		# logs = log_service.get_all_logs(filters={'email': user_emails} if user_emails else None)
		

		# Si todos los filtros están vacíos, obtener todos los logs
		if not any([group, area, role]):
			logs = LogService().get_all_logs()
		else:
			# Obtener usuarios filtrados (solo si hay filtros aplicados)
			user_service = UserService()
			users = user_service.filter_users(
				group=group if group else None,
				area=area if area else None,
				role=role if role else None
			)
			user_emails = [user.email for user in users]
			
			# Obtener logs de esos usuarios
			log_service = LogService()
			logs = log_service.get_all_logs(filters={'email': user_emails} if user_emails else None)

		# Preparar datos para JSON
		logs_data = [{
			'name': log.name,
			'email': log.email,
			'role': log.role,
			'group': log.group,
			'area': log.area,
			'action': log.action,
			'route': log.route,
			'timestamp': log.timestamp
		} for log in logs]
		
		return jsonify(logs_data)
		
	except Exception as e:
		current_app.logger.error(f"Error exporting user logs data: {str(e)}")
		return jsonify({'error': str(e)}), 500
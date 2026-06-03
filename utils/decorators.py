from functools import wraps
from flask import redirect, url_for, flash, current_app, request, jsonify
from flask_login import current_user
from ..models.role import Permission, SYSTEM_ROLES

def role_required(*roles):
	"""
	Decorador para proteger rutas basado en roles.
	"""
	def decorator(f):
		@wraps(f)
		def decorated_function(*args, **kwargs):
			
			if not current_user.is_authenticated:
				flash('Por favor inicia sesión primero.', 'warning')
				return redirect(url_for('login_manager_bp.login'))
			
			user_role = current_user.role
			
			if user_role not in roles:
				flash('No tienes permisos para acceder a esta página.', 'error')
				return redirect(url_for('views.home'))
				
			return f(*args, **kwargs)
		return decorated_function
	return decorator

def permission_required(permission):
	"""
	Decorador para verificar si el usuario tiene un permiso específico
	"""
	def decorator(f):
		@wraps(f)
		def decorated_function(*args, **kwargs):
			
			# 1. Comprobar si está autenticado
			if not current_user.is_authenticated:
				# 👇 LÍNEA CORREGIDA (eliminamos request.is_xhr)
				if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
					return jsonify({'error': 'Autenticación requerida', 'success': False}), 401
				# Si es una navegación normal, redirigir
				flash('Por favor inicia sesión primero.', 'warning')
				return redirect(url_for('login_manager_bp.login'))
			
			# 2. Comprobar si tiene el permiso
			# Usamos la propiedad pública .permissions
			if not current_user.has_permission(permission): 
				# 👇 LÍNEA CORREGIDA (eliminamos request.is_xhr)
				if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
					return jsonify({'error': 'Permiso denegado', 'success': False}), 403
				# Si es una navegación normal, redirigir
				flash('No tienes permiso para acceder a esta página.', 'error')
				return redirect(url_for('views.home'))
			
			return f(*args, **kwargs)
		return decorated_function
	return decorator

def has_permission(permission):
	"""
	Decorador para verificar si el usuario tiene un permiso específico
	Similar a permission_required pero con un nombre más semántico
	Uso: @has_permission('ver_analisis')
	"""
	def decorator(f):
		@wraps(f)
		def decorated_function(*args, **kwargs):
			if not current_user.is_authenticated:
				flash('Por favor inicia sesión primero.', 'warning')
				return redirect(url_for('login_manager_bp.login'))
			
			if permission not in current_user._permissions:
				flash('No tienes permiso para acceder a esta página.', 'error')
				return redirect(url_for('views.home'))
			
			return f(*args, **kwargs)
		return decorated_function
	return decorator 
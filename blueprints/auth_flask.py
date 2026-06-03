from flask import Blueprint, redirect, url_for, current_app, request, session, render_template
from flask_login import login_user, logout_user, login_required, current_user
from ..models.user import User
from ..services.user_service import UserService
from ..blueprints.auth import get_microsoft_user_info
from ..models.role import SYSTEM_ROLES
from datetime import datetime
from ..services.log_service import LogService

login_manager_bp = Blueprint('login_manager_bp', __name__)

@login_manager_bp.route('/login')
def login():
    return render_template('auth/login.html')

@login_manager_bp.route('/login/microsoft')
def microsoft_login():
    # Por ahora, simularemos el login
    user = User({
        'id': '1',
        'email': 'test@example.com',
        'name': 'Usuario de Prueba',
        'role': 'user'
    })
    login_user(user)
    return redirect(url_for('views.home'))

@login_manager_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('views.home'))

@login_manager_bp.before_app_request
def load_logged_in_user():
    # 1. Primero manejar la autenticación del usuario
    handle_user_authentication()
    
    # 2. Luego manejar el tracking de forma segura y no bloqueante
    track_user_activity()

# def handle_user_authentication():
#     """
#     MODIFICADO: Bypass de autenticación para entorno DEV.
#     Fuerza el login de un usuario ADMIN en cada petición.
#     """
#     from ..models.user import User
    
#     # Creamos un usuario dummy con rol ADMIN para tener acceso total
#     # y evitar los errores 401/403
#     bypass_user = User({
#         'id': 'bypass_dev_user',
#         'email': 'dev@bypass.local',
#         'name': 'Desarrollador (Modo Bypass)',
#         'role': 'admin',  # Importante: 'admin' para pasar @role_required
#         'is_active': True,
#         'permissions': [], # Al ser admin (rol de sistema), carga permisos automáticos
#         'settings': {
#             'theme': 'light'
#         }
#     })

#     # Forzamos el login de flask-login
#     login_user(bypass_user)
def handle_user_authentication():
    """Maneja la autenticación del usuario tanto en desarrollo como en producción"""
    if current_app.debug:
        handle_debug_user()
    else:
        handle_production_user()

def handle_debug_user():
    """Configura un usuario de prueba en entorno de desarrollo"""
    try:
        user_service = UserService()
        user_data = user_service.get_user_by_email('admin@local.dev')
        
        if not user_data:
            user_data = create_default_debug_user(user_service)
        
        if user_data:
            # Asegurar que pasamos un User válido a login_user
            user_obj = user_data if isinstance(user_data, User) else User(user_data.to_dict() if hasattr(user_data, 'to_dict') else user_data)
            login_user(user_obj)
    except Exception as e:
        current_app.logger.error(f"Error loading debug user: {str(e)}")

def create_default_debug_user(user_service):
    """Crea un usuario por defecto para entornos de desarrollo"""
    test_user = {
        'id': 'local-admin',
        'type': 'user',
        'email': 'admin@local.dev',
        'name': 'Admin Local',
        'role': 'admin',
        'settings': {
            'group': 'Desarrollo',
            'area': 'IT',
            'theme': 'dark',
            'language': 'es'
        },
        'permissions': list(SYSTEM_ROLES['admin'].permissions),
        'is_active': True,
        'created_at': datetime.utcnow().isoformat(),
        'last_login': datetime.utcnow().isoformat()
    }
    return user_service.create_user(test_user)

def handle_production_user():
    """Maneja la autenticación del usuario en producción"""
    user_email = request.headers.get('X-MS-CLIENT-PRINCIPAL-NAME')
    if user_email:
        try:
            user_service = UserService()
            user_name = get_microsoft_user_info()
            user_data = user_service.get_or_create_user(user_email, user_name)
            
            if user_data:
                user = User(user_data)
                login_user(user)
        except Exception as e:
            current_app.logger.error(f"Error loading production user: {str(e)}")

def track_user_activity():
    """Registra la actividad del usuario de forma segura"""
    try:
        if current_user.is_authenticated:
            included_routes = (
                '/',
                '/home',
                '/dashboard',
                '/analysis',
                '/reports',
                '/admin',
                '/download',
                '/settings'
            )
            
            if should_track_route(request.path, included_routes):
                log_service = LogService.get_instance()
                log_service.create_log(
                    user=current_user,
                    action='page_view',
                    route=request.path,
                    details={
                        'method': request.method,
                        'params': dict(request.args),
                        'ip': request.remote_addr,
                        'user_agent': request.user_agent.string
                    }
                )
    except Exception as e:
        current_app.logger.error(f"Error tracking user activity: {str(e)}")

def should_track_route(path, included_routes):
    """Determina si una ruta debe ser trackeada"""
    return (path in included_routes or 
            any(path.startswith(route) for route in included_routes if route != '/'))

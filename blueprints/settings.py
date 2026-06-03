from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from ..utils.decorators import permission_required
from ..models.role import Permission

settings_bp = Blueprint('settings', __name__)

@settings_bp.route('/settings')
@login_required
@permission_required(Permission.GESTIONAR_CONFIGURACION.value)
def settings():
    """Página de configuración"""
    return render_template('settings/settings.html', user=current_user)

@settings_bp.route('/settings/profile')
@login_required
@permission_required(Permission.GESTIONAR_CONFIGURACION.value)
def profile():
    return render_template('settings/profile.html', user=current_user)

@settings_bp.route('/api/settings', methods=['GET', 'POST'])
@login_required
@permission_required(Permission.GESTIONAR_CONFIGURACION.value)
def manage_settings():
    """Gestiona la configuración del sistema"""
    if request.method == 'POST':
        data = request.get_json()
        # Procesar cambios de configuración
        return jsonify({'status': 'success'})
    else:
        # Obtener configuración actual
        return jsonify({}) 
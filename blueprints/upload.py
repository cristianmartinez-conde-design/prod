from flask import Blueprint, render_template, make_response, request, jsonify
from flask_login import login_required, current_user
from app.databricks.services.upload_data_service import UploadDataService

upload_bp = Blueprint('upload', __name__)
upload_service = UploadDataService()

@upload_bp.route('/upload')
@login_required
def index():
    response = make_response(render_template('upload/upload_data.html'))
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@upload_bp.route('/api/get_reportes', methods=['GET'])
@login_required
def get_reportes():
    try:
        reportes = upload_service.get_reportes_disponibles()
        return jsonify(reportes), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@upload_bp.route('/api/get_secciones/<int:id_reporte>', methods=['GET'])
@login_required
def get_secciones(id_reporte):
    try:
        secciones = upload_service.get_secciones_por_reporte(id_reporte)
        return jsonify(secciones), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@upload_bp.route('/api/get_upload_data', methods=['POST'])
@login_required
def get_upload_data():
    try:
        data = request.get_json()
        id_reporte = data.get('id_reporte')
        seccion = data.get('seccion')
        lunes_semana = data.get('lunesSemana')
        
        if not all([id_reporte, seccion, lunes_semana]):
            return jsonify({'error': 'Debe seleccionar reporte, sección y fecha'}), 400

        # Obtener datos y configuración de la sección
        result = upload_service.get_weekly_data(id_reporte, seccion, lunes_semana)
        return jsonify(result), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@upload_bp.route('/api/save_upload_data', methods=['POST'])
@login_required
def save_upload_data():
    try:
        data = request.get_json()
        cambios = data.get('cambios', [])
        
        if not cambios:
            return jsonify({'error': 'No hay cambios para guardar'}), 400

        user = current_user.email if hasattr(current_user, 'email') else current_user.id

        upload_service.save_changes(cambios, user)

        return jsonify({
            'success': True,
            'message': 'Cambios guardados correctamente'
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500
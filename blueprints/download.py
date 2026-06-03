from flask import Blueprint, render_template, make_response, request, jsonify
import pandas as pd
from flask_login import login_required
from app.databricks.services.download_data_service import DownloadDataService


download_bp = Blueprint('download', __name__)

@download_bp.route('/download')
@login_required
def index():

    plan_options = ['CEN']
    level_options = ['Diario', 'Acumulado MTD', 'Acumulado YTD']
    download_options = ['.csv','.xlsx']
    
    response = make_response(render_template(
        'download/download_data.html',
        plan_options=plan_options,
        level_options=level_options,
        download_options=download_options
    ))
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@download_bp.route('/api/get_download_data', methods=['POST'])
@login_required
def get_download_data():
    try:
        data = request.get_json()

        selectedGrupo = data.get('selectedGrupo')
        selectedkpi = data.get('selectedkpi')
        selectedFechaDesde = data.get('selectedFechaDesde')
        selectedFechaHasta = data.get('selectedFechaHasta')

        print("selectedGrupo recibido:", selectedGrupo)  # Debugging line

        service = DownloadDataService()

        data = service.get_download_data(selectedGrupo,selectedkpi,selectedFechaDesde,selectedFechaHasta)

         # Formatear la columna fecha antes de enviar
        if not data.empty and 'fecha' in data.columns:
            data['fecha'] = pd.to_datetime(data['fecha']).dt.strftime('%Y-%m-%d')

        data_list = data.to_dict(orient='records')
        return jsonify(data_list), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500
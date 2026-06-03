from flask import Blueprint, request, jsonify, render_template, current_app
from flask_login import login_required
from app.databricks.services.pivot_table_service import PivotTableService
import logging

pivot_table_bp = Blueprint('pivot_table', __name__)
logger = logging.getLogger(__name__)

@pivot_table_bp.route('/analysis/pivot-table')
@login_required
def pivot_table():
    """Vista principal de la tabla dinámica"""
    return render_template('analysis/pivot_table.html')

@pivot_table_bp.route('/api/pivot-table/real-vs-plan', methods=['POST'])
@login_required
def get_real_vs_plan_data():
    """Endpoint para obtener datos Real vs Plan"""
    try:
        data = request.get_json()
        
        # Validar datos requeridos
        if not data or 'kpis' not in data:
            return jsonify({'error': 'Se requiere lista de KPIs'}), 400
        
        # Obtener parámetros
        kpis = data.get('kpis', [])
        proceso = data.get('proceso')
        subproceso = data.get('subproceso')
        days = data.get('days', 7)
        
        # Validar días
        if not isinstance(days, int) or days < 1 or days > 14:
            return jsonify({'error': 'Días debe ser un número entre 1 y 14'}), 400
        
        # Obtener datos
        service = PivotTableService()
        result = service.get_real_vs_plan_data(
            kpis=kpis,
            proceso=proceso,
            subproceso=subproceso,
            days=days
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error en real-vs-plan: {str(e)}")
        return jsonify({'error': str(e)}), 500

@pivot_table_bp.route('/api/pivot-table/wtd-mtd-ytd', methods=['POST'])
@login_required
def get_wtd_mtd_ytd_data():
    """Endpoint para obtener datos WTD/MTD/YTD"""
    try:
        data = request.get_json()
        
        # Validar datos requeridos
        if not data or 'kpis' not in data:
            return jsonify({'error': 'Se requiere lista de KPIs'}), 400
        
        # Obtener parámetros
        kpis = data.get('kpis', [])
        proceso = data.get('proceso')
        subproceso = data.get('subproceso')
        type = data.get('type', 'complete')
        
        # Validar tipo
        if type not in ['complete', 'reduced']:
            return jsonify({'error': 'Tipo debe ser complete o reduced'}), 400
        
        # Obtener datos
        service = PivotTableService()
        result = service.get_wtd_mtd_ytd_data(
            kpis=kpis,
            proceso=proceso,
            subproceso=subproceso,
            type=type
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error en wtd-mtd-ytd: {str(e)}")
        return jsonify({'error': str(e)}), 500 
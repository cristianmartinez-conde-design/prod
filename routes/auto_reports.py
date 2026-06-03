from flask import Blueprint, jsonify, request
from app.services.auto_chart_service import AutoChartService

auto_reports_bp = Blueprint('auto_reports', __name__)
auto_chart_service = AutoChartService()

@auto_reports_bp.route('/api/auto-reports/test', methods=['POST'])
def test_chart_generation():
    """
    Endpoint de prueba para generar gráficos automáticos
    
    Ejemplo de body:
    {
        "kpi_id": "Transportado_STC",
        "period_days": 7,
        "charts": ["overview", "distribution", "boxplot"]
    }
    """
    try:
        data = request.json
        if not data or 'kpi_id' not in data:
            return jsonify({'error': 'Se requiere kpi_id'}), 400

        config = {
            'kpi_id': data['kpi_id'],
            'period_days': data.get('period_days', 7),
            'charts': data.get('charts', ['overview']),
            'process': data.get('process', ''),
            'subprocess': data.get('subprocess', '')
        }

        charts = auto_chart_service.generate_kpi_charts(config)
        
        return jsonify({
            'status': 'success',
            'data': charts
        })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500 
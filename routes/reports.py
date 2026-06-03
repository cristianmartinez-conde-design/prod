"""
Rutas para gestión de reportes automáticos
"""
from flask import Blueprint, jsonify, request, render_template, redirect, url_for
from flask_login import login_required, current_user
from app.services.auto_report_service import AutoReportService
from ..utils.decorators import role_required, permission_required
from ..models.role import Permission
from datetime import datetime, timedelta
import logging

reports_bp = Blueprint('reports', __name__)
auto_report_service = AutoReportService()
logger = logging.getLogger(__name__)

# Rutas de vistas HTML
@reports_bp.route('/automatic-reports')
@login_required
@permission_required(Permission.VER_REPORTES)
def index():
    """Vista principal de reportes automáticos"""
    return render_template('reports/index.html')

@reports_bp.route('/reports/view/<report_id>')
@login_required
@permission_required(Permission.VER_REPORTES)
def view_report(report_id):
    """Vista para un reporte específico"""
    return render_template('reports/view.html', report_id=report_id)

# API REST
@reports_bp.route('/api/reports/generate', methods=['POST'])
@login_required
@permission_required(Permission.VER_REPORTES)
def generate_report():
    """Genera un reporte automático bajo demanda"""
    if not request.is_json:
        return jsonify({
            'status': 'error',
            'message': 'Se esperaba un cuerpo JSON en la solicitud'
        }), 400
    
    data = request.get_json()
    days_to_include = data.get('days_to_include', 7)
    
    # Validar que los días sean un número entre 1 y 90
    try:
        days_to_include = int(days_to_include)
        if days_to_include < 1 or days_to_include > 90:
            raise ValueError("El número de días debe estar entre 1 y 90")
    except (ValueError, TypeError):
        return jsonify({
            'status': 'error',
            'message': 'El número de días debe ser un entero entre 1 y 90'
        }), 400
    
    # Generar reporte
    report = auto_report_service.generate_report(days_to_include)
    
    if report:
        return jsonify({
            'status': 'success',
            'message': 'Reporte generado correctamente',
            'data': report
        })
    else:
        return jsonify({
            'status': 'error',
            'message': 'Error al generar el reporte'
        }), 500

@reports_bp.route('/api/reports/latest')
@login_required
@permission_required(Permission.VER_REPORTES)
def get_latest_reports():
    """Obtiene los últimos reportes generados"""
    limit = request.args.get('limit', 10, type=int)
    
    # Validar límite
    if limit < 1 or limit > 100:
        limit = 10
    
    reports = auto_report_service.get_latest_reports(limit)
    
    return jsonify({
        'status': 'success',
        'message': f'Se encontraron {len(reports)} reportes',
        'data': reports
    })

@reports_bp.route('/api/reports/<report_id>')
@login_required
@permission_required(Permission.VER_REPORTES)
def get_report(report_id):
    """Obtiene un reporte específico por su ID"""
    report = auto_report_service.get_report_by_id(report_id)
    
    if report:
        return jsonify({
            'status': 'success',
            'message': 'Reporte encontrado',
            'data': report
        })
    else:
        return jsonify({
            'status': 'error',
            'message': 'Reporte no encontrado'
        }), 404

@reports_bp.route('/api/reports/schedule', methods=['POST'])
@login_required
@permission_required(Permission.VER_REPORTES.value)
def schedule_report():
    """
    Programa la generación automática de reportes
    
    Ejemplo de body:
    {
        "frequency": "daily",
        "time": "06:00",
        "days_to_include": 7
    }
    """
    # Esta función se implementará en una fase posterior
    return jsonify({
        'status': 'success',
        'message': 'Funcionalidad en desarrollo'
    }) 
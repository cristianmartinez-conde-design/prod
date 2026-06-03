from flask import Blueprint, render_template, g, redirect, url_for, request, jsonify, current_app, session
from flask_login import login_required, current_user
from ..utils.decorators import role_required, permission_required
from app.services.projections_service import ProjectionsService
from ..models.role import Permission
from app.utils.date_utils import get_home_relative_date

weeklyrp_bp = Blueprint('weeklyrp', __name__)

@weeklyrp_bp.route('/analysis/projections')
@login_required
@permission_required(Permission.VER_PROYECCIONES.value)
def proyecciones():
	svc = ProjectionsService()

	# === AÑADIDO: Cargar datos para las KPI Cards Totales ===
	try:
		total_kpis_data = svc.get_total_kpi_cards_data()
	except Exception:
		current_app.logger.exception("[/projections] Error construyendo total_kpis_data")
		total_kpis_data = {"kpi_data": {"data": []}, "error": "Error cargando indicadores."}
	# === FIN AÑADIDO ===

	waterfalls_payload = {"items": []}
	prod_table_payload = {}
	timeseries_payload = {"items": []}
	monthly_close_payload = {"year": None, "months": []}
	projected_month_payload = {}
	year_projection_payload = {}
	bars_payload = {}
	try:
		bars_payload = svc.get_annual_budget_vs_real_bars_payload() or {}
	except Exception:
		current_app.logger.exception("[/proyecciones] Error construyendo bars_payload")
		bars_payload = {}
	
	try:
		year_projection_payload = svc.get_year_projection_table_payload() or {}
	except Exception:
		current_app.logger.exception("[/proyecciones] Error construyendo year_projection_payload")
		year_projection_payload = {}


	try:
		projected_month_payload = svc.get_projected_month_table_payload() or {}
	except Exception:
		current_app.logger.exception("[/proyecciones] Error construyendo projected_month_payload")
		projected_month_payload = {}    

	try:
		waterfalls_payload = svc.get_waterfall_payload(
			kpi_ids=["TOTAL_PRODUCCION_AMSA"], periods=["mtd", "ytd"]
		) or {"items": []}
	except Exception:
		current_app.logger.exception("[/proyecciones] Error construyendo waterfalls_payload")

	try:
		prod_tbl_mtd = svc.get_production_table_payload("mtd")
		prod_tbl_ytd = svc.get_production_table_payload("ytd")
		prod_table_payload = {"mtd": prod_tbl_mtd, "ytd": prod_tbl_ytd}
	except Exception:
		current_app.logger.exception("[/proyecciones] Error construyendo prod_table_payload")
		prod_table_payload = {}

	try:
		timeseries_payload = svc.get_plan_vs_real_timeseries() or {"items": []}
	except Exception:
		current_app.logger.exception("[/proyecciones] Error construyendo timeseries_payload")
		timeseries_payload = {"items": []}

	# === NUEVO: Tabla mensual cierre ===
	try:
		monthly_close_payload = svc.get_monthly_close_table_payload() or {"year": None, "months": []}
	except Exception:
		current_app.logger.exception("[/proyecciones] Error construyendo monthly_close_payload")
		monthly_close_payload = {"year": None, "months": []}

	# Calculamos la fecha de datos (ayer o anteayer, según la hora)
	data_date_str = None
	try:
		data_date_obj = get_home_relative_date() 
		data_date_str = data_date_obj.strftime("%d-%m-%Y")
	except Exception as e:
		current_app.logger.warning(f"[proyecciones] No se pudo calcular data_date_str: {e}")
	
	# Lo asignamos al 'g' global para que kpi_card.html y proyections.html lo vean
	g.data_date_str = data_date_str


	trail = [('Analisis', None), ('Proyecciones', None)]
	return render_template(
		'weekly_rp/proyections.html',
		breadcrumb_items=trail,
		total_kpis=total_kpis_data, # <--- === AÑADIDO ===
		waterfalls_payload=waterfalls_payload,
		prod_table_payload=prod_table_payload,
		timeseries_payload=timeseries_payload,
		monthly_close_payload=monthly_close_payload,
		projected_month_payload=projected_month_payload,
		year_projection_payload=year_projection_payload,
		bars_payload=bars_payload,
	)
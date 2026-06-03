from flask import Blueprint, render_template, g, redirect, url_for, request, jsonify, current_app, session, make_response
from flask_login import login_required, current_user
from ..utils.decorators import role_required, permission_required
from app.utils.date_utils import get_home_relative_date
from ..models.role import Permission
from ..utils.cosmos_helpers import get_slides_container

import json
import logging
import traceback
from datetime import datetime, timedelta
import uuid
import io
import base64
from PIL import Image
from app.cache import cache
import time

from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, ContentSettings
from app.databricks.services.home_service import HomeService
from app.databricks.services.value_trees_service import ValueTreeService
from app.databricks.services.time_series_service import TimeSeriesService
from ..services.dashboard_service import DashboardService
from app.databricks.services.cartas_de_control_service import CartasDeControlService
from ..services.kpi_metadata_service import get_kpi_metadata
from ..models.home_config import ColumnConfig
from ..services.home_config_service import ConfigService
from ..services.user_dashboard_config_service import UserDashboardConfigService
from ..models.user_dashboard_config import UserKPIConfig
from app.services.data_override_service import DataOverrideService
from ..services.home_validation_service import HomeValidationervice
import os

from .time_series import (
	get_time_series_data_response,
	save_time_series_config_logic,
	list_time_series_config_logic,
	view_time_series_config_logic,
	delete_time_series_config_logic,
	get_time_series_config_json_logic
)

def _home_cache_key(video_wall: bool):
	uid = getattr(current_user, "id", "anon")
	role = getattr(current_user, "role", "guest")
	dk  = session.get('last_update') or g.get('last_update') or "NA"  # tu “fecha lógica”
	return f"home:html:{uid}:{role}:{dk}:vw={int(bool(video_wall))}"

def get_override_service():
	svc = DataOverrideService()
	current_app.logger.debug("[views.get_override_service] Instanciado DataOverrideService")
	return svc

views_bp = Blueprint('views', __name__)

@views_bp.before_app_request
def before_app_request():
	# 1) Short-circuit para estáticos y health
	p = request.path or ""
	if p.startswith("/static/") or p in ("/favicon.ico", "/healthz"):
		return

	# 2) Evitar recrear el service cada vez
	if not hasattr(g, "dash_svc"):
		g.dash_svc = DashboardService()

	# 3) Lee last_update solo si no lo tienes ya en sesión
	if 'last_update' not in session or not session['last_update']:
		session['last_update'] = "01-01-2024"

	# 4) Refresca cada X segundos usando cache global, no por instancia
	last_update = g.dash_svc.get_last_amsa_update()  # ver punto B para que sea shared
	session['last_update'] = last_update

	# 5) Resto de globals
	g.last_update = session.get('last_update')
	g.config = {'today': datetime.now(),'timedelta': timedelta}

@views_bp.route('/')
def index():
	"""Redirige a la página de bienvenida"""
	g.config = {
		'today': datetime.now(),
		'timedelta': timedelta
	}
	return redirect(url_for('views.welcome'))

@views_bp.route('/welcome')
@login_required
def welcome():
	"""Página de bienvenida"""
	return render_template('welcome.html')

############
### HOME ###
############
def _build_home_context():
	"""
	Reúne y prepara todo el contexto necesario para el template del dashboard.
	"""
	dashboard_service = DashboardService()
	default_scope = "AMSA"

	# 1) date_key preliminar (para que el cache key sea estable en la primera pasada)
	prelim_dk = session.get("last_update") or g.get("last_update") or dashboard_service.get_last_amsa_update()

	# 2) Traer la tabla con DK preliminar (named arg)
	table_payload = dashboard_service.get_table_data_new(date_key=prelim_dk)
	table_config = table_payload["data"]  # estructura completa usada por el macro
	headers = table_config.get("headers", []) or []

	# 3) Ahora sí, saca el date_key “definitivo” desde la propia tabla si viene
	overrides_date_key = (
		(table_config.get("options") or {}).get("date_key")
		or table_config.get("last_update")
		or prelim_dk
	)
	session['last_update'] = overrides_date_key  # manténlo alineado con el resto

	# 4) KPIs (usa el DK definitivo; named arg)
	kpi_data = dashboard_service.get_cards_data(
		user_id=getattr(current_user, "id", None),
		date_key=overrides_date_key
	)

	# 5) Seguridad (placeholder)
	safety_data = {
		'accidents': 0,
		'incidents': 0,
		'last_update': "2024-01-01 12:00:00"
	}

	# 6) Aplica overrides iniciales (si los hay) sobre la tabla
	try:
		svc = get_override_service()
		date_key = session.get('last_update')  # ya normalizado/definitivo
		current_app.logger.debug(
			f"[home] Aplicando overrides iniciales scope={default_scope} date_key={date_key}"
		)
		table_config = svc.apply_overrides_to_table(table_config, default_scope, date_key, headers)
	except Exception:
		current_app.logger.exception("[home] Error aplicando overrides iniciales")

	# 7) Calcular la fecha de datos (Update - 1 día) para el título
	data_date_str = None
	try:
		# Usamos la función que ya tiene la lógica de corte de las 10:30 AM
		# Esta función devuelve un objeto 'date' (ej: 2025-11-08)
		data_date_obj = get_home_relative_date() 
		
		# Formateamos la fecha al string "dd-mm-YYYY"
		data_date_str = data_date_obj.strftime("%d-%m-%Y")
	except Exception as e:
		current_app.logger.warning(
			f"[home] No se pudo calcular data_date_str con get_home_relative_date: {e}"
		)
	g.data_date_str = data_date_str
	# 8) Formar ctx
	ctx = dict(
		last_update='Hoy',
		kpis=kpi_data,
		table_data=table_config,
		safety_data=safety_data,
		username=current_user.name,
		overrides_date_key=overrides_date_key,
		pisado_formats=dashboard_service.get_pisado_formats(),
		data_date_str=data_date_str,
	)
	return ctx


def _normalize_date_key(s: str) -> str:
	"""
	Acepta: 'dd-mm-YYYY HH:MM:SS', 'dd/mm/YYYY', 'YYYY-mm-dd', 'YYYY-mm-dd HH:MM:SS'
	Devuelve preferentemente 'YYYY-mm-dd' (solo fecha).
	"""
	if not s: 
		return s
	s = s.strip()
	fmts = [
		"%d-%m-%Y %H:%M:%S",
		"%d/%m/%Y",
		"%Y-%m-%d %H:%M:%S",
		"%Y-%m-%d"
	]
	for f in fmts:
		try:
			dt = datetime.strptime(s, f)
			return dt.strftime("%Y-%m-%d")
		except ValueError:
			pass
	# último intento: si viene como ISO 'YYYY-mm-ddTHH:MM:SS'
	if "T" in s:
		try:
			dt = datetime.fromisoformat(s)
			return dt.strftime("%Y-%m-%d")
		except Exception:
			pass
	return s  # si no se reconoce, devuelve tal cual
	

@views_bp.route('/home')
@login_required
@permission_required(Permission.VER_DASHBOARD.value)
def home():
	t0 = time.perf_counter()
	ctx = _build_home_context()

	cache_key = _home_cache_key(video_wall=False)
	html = cache.get(cache_key)
	if html is None:
		t1 = time.perf_counter()
		html = render_template('dashboard/home.html', **ctx,
							   video_wall=False,
							   perf_debug=current_app.config.get("PERF_DEBUG", True))
		cache.set(cache_key, html, timeout=300)
	return html


@views_bp.route('/home-video-wall')
@login_required
@permission_required(Permission.VER_VIDEO_WALL.value)
def home_video_wall():
	t0 = time.perf_counter()
	ctx = _build_home_context()

	cache_key = _home_cache_key(video_wall=True)
	html = cache.get(cache_key)
	if html is None:
		t1 = time.perf_counter()
		html = render_template('dashboard/home.html', **ctx,
							   video_wall=True,
							   perf_debug=current_app.config.get("PERF_DEBUG", True))
		cache.set(cache_key, html, timeout=300)

	return html

###################
### TIME SERIES ###
###################
@views_bp.route('/analysis/time-series')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def time_series():
	return render_template('analysis/time_series.html')

@views_bp.route('/api/time-series/data', methods=['POST'])
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def get_time_series_data():
	try:
		data = request.get_json()
		current_app.logger.info(f"Datos recibidos en time series: {data}")

		# Validar datos requeridos
		if not data.get('kpi'):
			return jsonify({'error': 'KPI es requerido'}), 400

		if not data.get('periodoA') or not data['periodoA'].get('inicio') or not data['periodoA'].get('fin'):
			return jsonify({'error': 'Periodo A con inicio y fin es requerido'}), 400

		current_app.logger.info("Validación de datos exitosa, procediendo a consultar el servicio")

		# Asegurar que kpi sea una lista
		kpis = data.get('kpi') if isinstance(data.get('kpi'), list) else [data.get('kpi')]
		kpi_names = data.get('kpiNames', []) if isinstance(data.get('kpiNames'), list) else [data.get('kpiNames')]

		service = TimeSeriesService()
		result = service.get_time_series_data(
			selected_ids_kpi=kpis,
			selected_kpi_names=kpi_names,
			selected_proceso=data.get('proceso'),
			selected_sub_proceso=data.get('subproceso'),
			start_date=data['periodoA']['inicio'],
			end_date=data['periodoA']['fin'],
			period_group=data.get('periodGroup', 'diario')
		)

		if not result or (isinstance(result, dict) and not result.get('periodoA', {}).get('datasets')):
			current_app.logger.warning("No se encontraron datos para los filtros especificados")
			return jsonify({
				'periodoA': {
					'labels': [],
					'datasets': [],
					'kpiInfo': []
				},
				'diff_datasets': {
					'datasets': [],
					'kpiInfo': []
				}
			})

		current_app.logger.info(f"Datos procesados en time series: {result}")
		return jsonify(result)
	except Exception as e:
		current_app.logger.error(f"Error procesando la solicitud: {str(e)}")
		current_app.logger.error(traceback.format_exc())
		return jsonify({'error': str(e)}), 500

@views_bp.route('/time-series')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def time_series_index():
	return render_template('time_series/index.html')

@views_bp.route('/time-series/data', methods=['POST'])
@login_required
def time_series_data():
	return get_time_series_data_response(request)

@views_bp.route('/api/time-series/config/save', methods=['POST'])
@login_required
def save_time_series_config():
	return save_time_series_config_logic(request, current_user)

@views_bp.route('/time-series/config/list')
@login_required
def list_time_series_config():
	return list_time_series_config_logic(current_user)

@views_bp.route('/time-series/config/<config_id>')
@login_required
def view_time_series_config(config_id):
	return view_time_series_config_logic(config_id, current_user)

@views_bp.route('/api/time-series/config/<config_id>', methods=['DELETE'])
@login_required
def delete_time_series_config(config_id):
	return delete_time_series_config_logic(config_id, current_user)

@views_bp.route('/api/time-series/config/<config_id>')
@login_required
def get_time_series_config_json(config_id):
	return get_time_series_config_json_logic(config_id, current_user)

####################
### VALUES TREES ###
####################
@views_bp.route('/analysis/value-trees')
@login_required
@permission_required(Permission.VER_ARBOLES.value)
def value_trees():
	# Parámetros para la vista de árboles de valores
	elements = []
	
	#plan_options = ['plan semanal', 'plan mensual', 'budget']
	plan_options = ['plan semanal', 'plan mensual']
	level_options = ['Diario', 'WTD', 'MTD', 'anual']

   
	#plan_options = ['plan semanal', 'plan mensual']
	#level_options = ['diario', 'semanal(Lu-Do)', 'semanal(Vi-Ju)', 'mensual']
	
	
	# tree_options = ['seleccione un arbol', 'árbol planta', 'árbol mina', 'árbol mina: one-room', 'árbol mtp planta']
	tree_options = ['seleccione un arbol', 'árbol planta']
	visualizacion_options = ['posicional', 'jerárquica']

	# NUEVO: filtros para seleccionar JSON dependiendo de CIA
	cia_options = ['AMSA', 'ANT', 'CEN', 'CMZ', 'MLP']
	# proceso_options = ['planta', 'mina']
	proceso_options = ['mina']

	return render_template('analysis/value_trees.html',
						   level_options=level_options,
						   plan_options=plan_options,
						   elements=elements,
						   tree_options=tree_options,
						   visualizacion_options=visualizacion_options,
						   cia_options=cia_options,
						   proceso_options=proceso_options)

@views_bp.route('/api/value-trees/data', methods=['POST'])
@login_required
@permission_required(Permission.VER_ARBOLES.value)
def get_value_trees_data():
	try:
		data = request.get_json()
		service = ValueTreeService()
		result = service.get_value_trees_data(
			selected_id_kpi=data.get('kpi'),
			selected_proceso=data.get('proceso'),
			selected_sub_proceso=data.get('subproceso'),
			selected_item=data.get('item'),
			selected_sub_item=data.get('subitem'),
			start_date=data.get('fechaDesde'),
			end_date=data.get('fechaHasta')
		)
		return jsonify(result)
	except Exception as e:
		current_app.logger.error(f"Error procesando la solicitud: {str(e)}")
		current_app.logger.error(traceback.format_exc())
		return jsonify({'error': str(e)}), 500

@views_bp.route('/api/get_data_value_tree', methods=['POST'])
@login_required
@permission_required(Permission.VER_ARBOLES.value)
def get_data_value_tree():
	try:
		# Obtener datos de la solicitud
		data = request.get_json()
		current_app.logger.info(f"[DIAGNÓSTICO] Datos recibidos en get_data_value_tree: {data}")
		
		# Extraer parámetros
		date = data.get('date')
		nivel = data.get('nivel')
		plan = data.get('plan')
		id_values_str = data.get('id_values_str')
		elements = data.get('elements', [])
		
		current_app.logger.info(f"""
		[DIAGNÓSTICO] Parámetros extraídos:
		- Date: {date}
		- Nivel: {nivel}
		- Plan: {plan}
		- id_values_str: {id_values_str}
		- Número de elementos: {len(elements)}
		""")
		
		# Validar parámetros requeridos
		if not all([date, nivel, plan]):
			# Si faltan parámetros básicos, devolver un array vacío en lugar de error
			current_app.logger.warning(f"[DIAGNÓSTICO] Faltan parámetros requeridos: {data}")
			return jsonify([])
		
		# Si no hay id_values_str, devolver un array vacío
		if not id_values_str:
			current_app.logger.warning("[DIAGNÓSTICO] No se proporcionaron IDs de valores")
			return jsonify([])
		
		# Obtener datos usando el servicio
		current_app.logger.info("[DIAGNÓSTICO] Llamando al servicio ValueTreeService.get_data_value_tree")
		service = ValueTreeService()
		df = service.get_data_value_tree(
			date=date,
			nivel=nivel,
			plan=plan,
			id_values_str=id_values_str
		)
		
		# Registrar información sobre el DataFrame
		current_app.logger.info(f"[DIAGNÓSTICO] DataFrame obtenido: {df.shape if not df.empty else 'DataFrame vacío'}")
		if not df.empty:
			current_app.logger.info(f"[DIAGNÓSTICO] Columnas del DataFrame: {df.columns.tolist()}")
			current_app.logger.info(f"[DIAGNÓSTICO] Valores únicos de id_kpi: {df['id_kpi'].unique().tolist()}")
			current_app.logger.info(f"[DIAGNÓSTICO] Valores únicos de tipo: {df['tipo'].unique().tolist()}")
		
		# Si no hay datos o elementos, devolver un array vacío
		if df.empty or not elements:
			current_app.logger.warning(f"[DIAGNÓSTICO] No hay datos ({df.empty}) o elementos ({not elements})")
			return jsonify([])
		
		# Procesar los datos y actualizar los elementos
		result = []
		for element in elements:
			if 'data' in element and 'id' in element['data']:
				node_id = element['data']['id']
				current_app.logger.debug(f"[DIAGNÓSTICO] Procesando nodo con ID: {node_id}")
				
				# Buscar datos reales para este nodo
				real_row = df[(df['id_kpi'] == node_id) & (df['tipo'] == 'real')]
				if not real_row.empty:
					element['data']['real'] = str(real_row.iloc[0]['valor'])
					current_app.logger.debug(f"[DIAGNÓSTICO] Valor real encontrado para {node_id}: {element['data']['real']}")
				else:
					current_app.logger.debug(f"[DIAGNÓSTICO] No se encontró valor real para {node_id}")
				
				# Buscar datos del plan para este nodo
				plan_row = df[(df['id_kpi'] == node_id) & (df['tipo'] == 'plan')]
				if not plan_row.empty:
					element['data']['plan'] = str(plan_row.iloc[0]['valor'])
					current_app.logger.debug(f"[DIAGNÓSTICO] Valor plan encontrado para {node_id}: {element['data']['plan']}")
				else:
					current_app.logger.debug(f"[DIAGNÓSTICO] No se encontró valor plan para {node_id}")
				
				# Buscar la unidad para este nodo
				unidad_row = df[df['id_kpi'] == node_id]
				if not unidad_row.empty:
					element['data']['unidad'] = str(unidad_row.iloc[0]['unidad'])
				else:
					element['data']['unidad'] = ''
				result.append(element)
		
		current_app.logger.info(f"[DIAGNÓSTICO] Número de elementos en el resultado: {len(result)}")
		
		# Registrar una muestra del resultado para diagnóstico
		if result:
			sample_result = result[0]
			current_app.logger.info(f"[DIAGNÓSTICO] Muestra del primer elemento del resultado: {sample_result}")
		
		# Devolver los elementos actualizados como un array
		return jsonify(result)
		
	except Exception as e:
		current_app.logger.error(f"[DIAGNÓSTICO] Error procesando datos de árbol de valor: {str(e)}")
		current_app.logger.error(traceback.format_exc())
		# Devolver un array vacío en lugar de un error
		return jsonify([])


###################
### PIVOT TABLE ###
###################
@views_bp.route('/analysis/pivot-table')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def pivot_table():
	return render_template('analysis/pivot_table.html')

######################
### CONTROL CHARTS ###
######################
@views_bp.route('/analysis/control-charts')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def control_charts():
	return render_template('analysis/control_charts.html')

@views_bp.route('/api/control-charts/data', methods=['POST'])
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def get_control_charts_data():
	# Return static control charts data
	return jsonify({'chart': 'static_control_chart_data'})

@views_bp.route('/api/kpi-metadata')
@login_required
@permission_required(Permission.VER_DASHBOARD.value)
def get_kpi_metadata_endpoint():
	# Return static KPI metadata
	return jsonify({'metadata': 'static_kpi_metadata'})

@views_bp.route('/analysis')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def analysis():
	return render_template('analysis/analysis.html')

@views_bp.route('/api/analysis/data')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def get_analysis_data():
	return jsonify({})

@views_bp.route('/api/analysis/config')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def get_analysis_config():
	return jsonify({})

@views_bp.route('/api/analysis/chart')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def get_analysis_chart():
	return jsonify({})

@views_bp.route('/api/analysis/table')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def get_analysis_table():
	return jsonify({})

@views_bp.route('/api/analysis/export')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def export_analysis():
	return jsonify({})

@views_bp.route('/api/analysis/save')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def save_analysis():
	return jsonify({})

@views_bp.route('/api/control-charts/save', methods=['POST'])
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def save_control_chart():
	# Simulate a successful save
	return jsonify({'success': True, 'message': 'Carta de control guardada exitosamente'})

@views_bp.route('/api/control-charts/list')
def list_control_charts():
	# Return static list of control charts
	return jsonify([
		{
			'id': 'static-id-1',
			'kpi': 'KPI1',
			'periodoA': {},
			'created_at': '2024-01-01T00:00:00',
			'created_by': '1',
			'type': 'control_chart'
		}
	])

@views_bp.route('/api/control-charts/<chart_id>')
def get_control_chart(chart_id):
	# Return static control chart
	return jsonify({
		'id': chart_id,
		'kpi': 'KPI1',
		'periodoA': {},
		'created_at': '2024-01-01T00:00:00',
		'created_by': '1',
		'type': 'control_chart'
	})

@views_bp.route('/api/time-series/save', methods=['POST'])
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def save_time_series():
	# Simulate a successful save
	return jsonify({
		'success': True, 
		'message': 'Serie de tiempo guardada exitosamente',
		'id': str(uuid.uuid4())
	})

@views_bp.route('/api/time-series/list')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def list_time_series():
	# Return static list of time series
	return jsonify([
		{
			'id': 'static-series-1',
			'title': 'Serie de Tiempo Ejemplo',
			'created_at': '2024-01-01T00:00:00',
			'user_id': current_user.id,
			'type': 'time_series'
		}
	])

@views_bp.route('/api/time-series/<series_id>', methods=['GET', 'DELETE'])
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def manage_time_series(series_id):
	if request.method == 'DELETE':
		return jsonify({'message': 'Serie de tiempo eliminada exitosamente'})
	else:
		return jsonify({
			'id': series_id,
			'title': 'Serie de Tiempo Ejemplo',
			'created_at': '2024-01-01T00:00:00',
			'user_id': current_user.id,
			'type': 'time_series'
		})
	
#############################
### COLUMN VISIBILITY API ###
#############################

@views_bp.route('/api/columns/<table>', methods=['GET'])
@login_required
def get_columns(table):
	"""Obtiene la visibilidad de columnas para una tabla"""
	service = ConfigService.get_instance()
	columns = service.get_columns(table)
	result = {c.column_name: c.visible for c in columns}
	return jsonify(result), 200

@views_bp.route('/api/columns/<table>', methods=['POST'])
@login_required
def save_columns(table):
	"""Guarda la visibilidad de columnas para una tabla"""
	data = request.get_json()
	if not data:
		return jsonify({"error": "No se recibieron datos"}), 400
	service = ConfigService.get_instance()
	success = service.save_columns(table, data)
	if success:
		return jsonify({"success": True}), 200
	return jsonify({"error": "No se pudo guardar configuración"}), 500

#################

@views_bp.route('/api/user-dashboard/config', methods=['GET'])
@login_required
@permission_required(Permission.HOME_MENU_OPCIONES.value)
def get_user_dashboard_config():
	"""
	Obtiene la configuración personalizada de KPIs del usuario actual.
	"""
	try:
		service = UserDashboardConfigService()
		user_kpis = service.get_user_kpis(current_user.id)
		return jsonify({
			'success': True,
			'kpis': [kpi.to_dict() for kpi in user_kpis]
		}), 200
	except Exception as e:
		return jsonify({
			'success': False,
			'error': str(e)
		}), 500

@views_bp.route('/api/user-dashboard/config', methods=['POST'])
@login_required
@permission_required(Permission.HOME_MENU_OPCIONES.value)
def save_user_dashboard_config():
	try:
		data = request.get_json()
		if not data or 'kpis' not in data:
			return jsonify({'success': False, 'error': 'Datos inválidos'}), 400

		from ..services.user_dashboard_config_service import UserDashboardConfigService
		service = UserDashboardConfigService()
		user_kpis = [UserKPIConfig.from_dict(kpi_data) for kpi_data in data['kpis']]
		ok, err = service.save_user_kpis(current_user.id, user_kpis)

		if ok:
			try:
				uid = getattr(current_user, "id", "anon")
				dk  = session.get("last_update") or ""
				for vw in (False, True):
					cache.delete(f"home:html:{uid}:{dk}:vw={int(vw)}")

				from app.services.dashboard_service import DashboardService
				svc = DashboardService()
				cache.delete_memoized(DashboardService.get_cards_data, svc, uid, dk)
			except Exception:
				pass

			return jsonify({'success': True, 'message': 'Configuración guardada exitosamente'}), 200

		# ⛑️ En dev, devuelve error detallado
		debug = bool(current_app.config.get('DEBUG') or os.getenv('DEBUG_DASHBOARD') == '1')
		payload = {'success': False, 'error': 'No se pudo guardar la configuración'}
		if debug:
			payload['debug'] = err
		current_app.logger.error(f"[save_user_dashboard_config] fallo: {err}")
		return jsonify(payload), 500

	except Exception as e:
		current_app.logger.exception("[save_user_dashboard_config] Error inesperado")
		return jsonify({'success': False, 'error': str(e)}), 500

@views_bp.route('/api/user-dashboard/available-kpis', methods=['GET'])
@login_required
@permission_required(Permission.VER_DASHBOARD.value)
def get_available_kpis():
	"""
	Obtiene todos los KPIs disponibles para que el usuario pueda seleccionar.
	"""
	try:
		service = UserDashboardConfigService()
		dashboard_service = DashboardService()
		available_kpis = service.get_all_available_kpis(dashboard_service)
		return jsonify({
			'success': True,
			'kpis': available_kpis
		}), 200
	except Exception as e:
		return jsonify({
			'success': False,
			'error': str(e)
		}), 500
	
@views_bp.route('/api/overrides', methods=['GET'])
@login_required
@permission_required(Permission.HOME_EDITAR_VALORES.value)
def api_get_overrides():
	try:
		scope = request.args.get('scope')
		raw_date_key = request.args.get('date_key') or session.get('last_update')
		date_key = _normalize_date_key(raw_date_key)
		current_app.logger.debug(f"[api_get_overrides] scope={scope} raw={raw_date_key} -> norm={date_key}")

		if not scope or not date_key:
			return jsonify({"ok": False, "error": "scope and date_key are required"}), 400

		svc = get_override_service()
		items = svc.fetch_overrides(scope=scope, date_key=date_key)
		return jsonify({"ok": True, "data": items})
	except Exception as e:
		current_app.logger.exception("[api_get_overrides] Error")
		return jsonify({"ok": False, "error": str(e)}), 500 

@views_bp.route('/api/overrides', methods=['POST'])
@login_required
@permission_required(Permission.HOME_EDITAR_VALORES.value)
def api_post_overrides():
	try:
		payload = request.get_json(silent=True) or {}
		overrides = payload.get("overrides", [])
		raw_date_key = payload.get("date_key") or session.get('last_update')
		date_key = _normalize_date_key(raw_date_key)

		current_app.logger.debug(f"[api_post_overrides] recibidos={len(overrides)} raw={raw_date_key} -> norm={date_key}")

		if not overrides or not date_key:
			return jsonify({"ok": False, "error": "No overrides or date_key missing"}), 400

		for ov in overrides:
			ov["date_key"] = date_key  # forzar normalizado

		svc = get_override_service()
		result = svc.upsert_overrides(overrides)
		
		# Invalidar HTML y datos memoizados para este usuario + date_key
		try:
			uid = getattr(current_user, "id", "anon")
			dk  = session.get("last_update") or ""
			for vw in (False, True):
				cache.delete(f"home:html:{uid}:{dk}:vw={int(vw)}")

			# Invalidación fina de memoize en DashboardService
			from app.services.dashboard_service import DashboardService
			svc = DashboardService()
			cache.delete_memoized(DashboardService.get_table_data_new, svc, dk)           # (svc, date_key)
			cache.delete_memoized(DashboardService.get_cards_data, svc, uid, dk)          # (svc, user_id, date_key)
			cache.delete_memoized(DashboardService.get_pisado_formats, svc)               # sin args
		except Exception as _:
			pass

		return jsonify(result)
	except Exception as e:
		current_app.logger.exception("[api_post_overrides] Error")
		return jsonify({"ok": False, "error": str(e)}), 500
	
@views_bp.route('/api/pdf-exports', methods=['POST'])
@login_required
@permission_required(Permission.HOME_MENU_OPCIONES.value)
def api_pdf_exports():
	try:
		# 1) Validar env vars (no son secretos: solo endpoint/paths)
		account_url = os.getenv('BLOB_ACCOUNT_URL')  # p.ej. https://<cuenta>.blob.core.windows.net
		container   = os.getenv('BLOB_CONTAINER')    # p.ej. vpst
		base_path   = os.getenv('BLOB_BASE_PATH')    # p.ej. reportabilidad/plataforma/pdfExports

		missing = [k for k,v in {
			'BLOB_ACCOUNT_URL': account_url,
			'BLOB_CONTAINER': container,
			'BLOB_BASE_PATH': base_path
		}.items() if not v]
		if missing:
			current_app.logger.error(f"[pdf-exports] Faltan env vars: {missing}")
			return jsonify({
				"ok": False,
				"error": f"Faltan variables de entorno requeridas: {', '.join(missing)}"
			}), 500

		# 2) Leer PDF del body
		pdf_bytes = request.get_data()
		if not pdf_bytes:
			return jsonify({"ok": False, "error": "Cuerpo vacío (no llegó PDF)"}), 400

		file_name = request.headers.get('X-File-Name') or f"Resumen_Operacional_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"

		# 3) Ruta destino (puedes versionar por fecha si quieres)
		today = datetime.utcnow()
		blob_path = f"{base_path}/{today:%Y/%m/%d}/{file_name}"

		# 4) Cliente con Managed Identity (recomendado)
		cred = DefaultAzureCredential()
		bsc  = BlobServiceClient(account_url=account_url, credential=cred)
		container_client = bsc.get_container_client(container)
		blob_client = container_client.get_blob_client(blob_path)

		# 5) Subir
		blob_client.upload_blob(pdf_bytes, overwrite=True, content_type="application/pdf")

		# 6) Respuesta
		blob_url = f"{account_url.rstrip('/')}/{container}/{blob_path}"
		return jsonify({"ok": True, "blob_url": blob_url, "path": blob_path}), 201

	except Exception as e:
		current_app.logger.exception("[pdf-exports] Error subiendo PDF")
		return jsonify({"ok": False, "error": str(e)}), 500
	
###################
### DATA CATALOG ###
###################

@views_bp.route('/data-catalog')
@login_required
def data_catalog():
    response = make_response(render_template('data_catalog/data-catalog.html'))
    response.headers['Content-Security-Policy'] = "frame-ancestors 'self' https://app.powerbi.com"
    return response

@views_bp.route('/api/save-snapshot-home/<nombre_vista>', methods=['POST'])
def save_snapshot(nombre_vista):
    # Paso 1: Obtener los datos enviados desde JS
    datos_recibidos = request.get_json()
    
    # Paso 2: Verificación en terminal
    print(f"\n--- RECIBIENDO SNAPSHOT HOME: {nombre_vista} ---")
    
    # Paso 3: LLAMADA AL SERVICIO
    # Obtenemos la instancia del servicio que ya tiene la conexión a Cosmos
    config_service = HomeValidationervice.get_instance() 
    
	# # ESTO NOS DIRA LA VERDAD:
    # print("--- INFO DE CONEXIÓN ---")
    # # print(f"Endpoint: {config_service.client._connection_policy.endpoint}")
    # # print(f"Base de Datos: {config_service.container.database_client.id}")
    # print(f"Contenedor: {config_service.container.id}")

    # Aquí indicamos que queremos usar save_table_snapshot_home
    success = config_service.save_table_snapshot_home(nombre_vista, datos_recibidos)
    
    if success:
        print(f"✅ Éxito: {nombre_vista} guardado en Cosmos.")
        return jsonify({"status": "success", "message": f"Snapshot {nombre_vista} guardado en Cosmos"}), 200
    else:
        print(f"❌ Fallo: No se pudo guardar {nombre_vista}")
        return jsonify({"status": "error", "message": "Error al guardar en base de datos"}), 500
import calendar
import locale
import os
from flask import Blueprint, render_template, jsonify, request, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime, timedelta
import asyncio
import json
import numpy as np
import math
import pandas as pd
from app.databricks.services.reports_index_service import ReportsIndexService
from app.databricks.services.weekly_report_service import WeeklyReportService
from app.databricks.services.oee_report_service import OeeReportService
from ..utils.decorators import permission_required
from ..models.role import Permission
from app.databricks.services.executive_report_service import ExecutiveReportService
from app.utils.date_utils import get_week_month_info, get_yesterday
import io
import base64
import matplotlib.pyplot as plt
import time

try:
    # Try multiple possible Spanish locale names
    spanish_locales = ['es_ES.UTF-8', 'es_ES.utf8', 'es_ES', 'es']
    locale_set = False
    
    for loc in spanish_locales:
        try:
            locale.setlocale(locale.LC_TIME, loc)
            locale_set = True
            break
        except locale.Error:
            continue
            
    if not locale_set:
        # If none of the Spanish locales work, create a custom month mapping
        MONTH_NAMES = {
            1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
            5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
            9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
        }
        
except Exception as e:
    locale.setlocale(locale.LC_TIME, '')

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/reports')
@login_required
@permission_required(Permission.VER_REPORTES.value)
def index():
    from collections import defaultdict
    from flask import session
    
    with open('app/static/js/data/report_config.json', encoding='utf-8') as f:
        config = json.load(f)
    all_reports = config.get('reports', [])
    last_update = config.get('last_update', '')

    # Filtra los reportes visibles y destacados según el JSON
    reports_visible = []
    reports_featured = []

    for r in all_reports:
        # 1. Omitir si está 'show: false' en el JSON
        if not r.get("show", False):
            continue

        # 2. Obtener el permiso requerido (si existe)
        required_perm = r.get("required_permission")

        # 3. Si hay un permiso, verificar si el usuario actual lo tiene
        if required_perm:
            if not current_user.has_permission(required_perm):
                continue

        # 4. Si pasa los filtros, añadir a la lista visible
        reports_visible.append(r)
    
        # 5. Añadir a 'featured' si también tiene esa marca
        if r.get("featured", False):
            reports_featured.append(r)
    
    # ========== AGRUPACIÓN DE REPORTES POR GRUPO ==========
    # Agrupar reportes por su 'group'
    reports_by_group = defaultdict(list)
    for report in reports_visible:
        group = report.get('group', 'general')  # Si no tiene group, va a 'general'
        reports_by_group[group].append(report)
    
    # Configuración de los grupos
    grupos_config = {
        'foros_desempeno': {
            'titulo': 'Foros de Desempeño',
            'icono': 'bi bi-bar-chart-steps',
            'color': '#16887a',
            'orden': 1
        },
        'general': {
            'titulo': 'Reportes',
            'icono': 'bi bi-clipboard-data',
            'color': '#86c1b5',
            'orden': 2
        }
    }
    
    # Crear lista de grupos ordenada
    grupos_con_reportes = []
    for group_key in ['foros_desempeno', 'general']:
        if group_key in reports_by_group and reports_by_group[group_key]:
            grupos_con_reportes.append({
                'key': group_key,
                'titulo': grupos_config[group_key]['titulo'],
                'icono': grupos_config[group_key]['icono'],
                'color': grupos_config[group_key]['color'],
                'reportes': reports_by_group[group_key]
            })
    # ====================================================
    
    # Reportes OEE (filtrados por tag)
    reports_oee = [r for r in reports_visible if r.get('tag') == 'oee']
    
    # Leer favoritos desde Cosmos DB
    favorite_ids = []
    try:
        from azure.cosmos import exceptions
        cosmos_client = current_app.cosmos_client
        database = cosmos_client.get_database_client(current_app.config['DATABASE_NAME'])
        container = database.get_container_client('users')
        
        user_doc = container.read_item(item=current_user.id, partition_key=current_user.id)
        if 'settings' in user_doc and 'favorite_reports' in user_doc['settings']:
            favorite_ids = user_doc['settings']['favorite_reports']
    except Exception as e:
        print(f"Error al leer favoritos de Cosmos DB: {e}")
        favorite_ids = []
    
    # Marcar cada reporte como favorito o no
    for report in reports_visible:
        report['is_favorite'] = report.get('name_id') in favorite_ids
    
    # Filtrar reportes favoritos
    reports_favorite = [r for r in reports_visible if r.get('is_favorite')]
    favorites_count = len(reports_favorite)
    
    reports_data_json = json.dumps(reports_visible)
    
    return render_template(
        'reports/reports_index.html',
        reports_visible=reports_visible,
        reports_featured=reports_featured,
        reports_oee=reports_oee,
        reports_favorite=reports_favorite,
        favorites_count=favorites_count,
        reports_data_json=reports_data_json,
        last_update=last_update,
        grupos_con_reportes=grupos_con_reportes  # ← Nuevo parámetro para el template
    )

@reports_bp.route('/api/reports/favorites', methods=['POST'])
@login_required
@permission_required(Permission.VER_REPORTES.value)
def toggle_favorite():
    """Agrega o quita un reporte de favoritos - Guarda en Cosmos DB"""
    import time
    from azure.cosmos import exceptions
    
    start_time = time.time()
    print("=" * 80)
    print(f"🔵 [FAVORITES] Iniciando toggle_favorite at {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # 1. Obtener datos de la request
        step_start = time.time()
        data = request.get_json()
        report_id = data.get('report_id')
        print(f"📝 [1/8] Request data: {data}")
        print(f"⏱️  Tiempo paso 1: {(time.time() - step_start)*1000:.2f}ms")
        
        if not report_id:
            print(f"❌ [ERROR] report_id es requerido")
            return jsonify({'error': 'report_id es requerido'}), 400
        
        print(f"✅ [2/8] Report ID: {report_id}")
        
        # 2. Conectar a Cosmos DB
        step_start = time.time()
        print(f"🔄 [3/8] Conectando a Cosmos DB...")
        
        cosmos_client = current_app.cosmos_client
        database = cosmos_client.get_database_client(current_app.config['DATABASE_NAME'])
        container = database.get_container_client('users')
        print(f"✅ [3/8] Conexión Cosmos DB establecida en {(time.time() - step_start)*1000:.2f}ms")
        
        # 3. Obtener el documento del usuario
        step_start = time.time()
        user_id = current_user.id
        print(f"👤 [4/8] Buscando usuario: {user_id}")
        
        try:
            user_doc = container.read_item(item=user_id, partition_key=user_id)
            print(f"✅ [4/8] Usuario encontrado en {(time.time() - step_start)*1000:.2f}ms")
            print(f"📄 Documento usuario: {json.dumps(user_doc, default=str)[:500]}...")
        except exceptions.CosmosResourceNotFoundError:
            print(f"❌ [4/8] Usuario NO encontrado: {user_id}")
            return jsonify({'error': 'Usuario no encontrado'}), 404
        
        # 4. Asegurar estructura de datos
        step_start = time.time()
        print(f"🔧 [5/8] Verificando estructura de datos...")
        
        if 'settings' not in user_doc:
            user_doc['settings'] = {}
            print(f"   → Creado 'settings'")
        if 'favorite_reports' not in user_doc['settings']:
            user_doc['settings']['favorite_reports'] = []
            print(f"   → Creado 'favorite_reports'")
        
        current_favorites = user_doc['settings']['favorite_reports']
        print(f"📋 Favoritos actuales ({len(current_favorites)}): {current_favorites}")
        print(f"⏱️  Tiempo paso 5: {(time.time() - step_start)*1000:.2f}ms")
        
        # 5. Toggle favorito
        step_start = time.time()
        print(f"🔄 [6/8] Procesando toggle...")
        print(f"   → Reporte '{report_id}' está en favoritos? {report_id in current_favorites}")
        
        if report_id in current_favorites:
            current_favorites.remove(report_id)
            is_favorite = False
            print(f"   → ✅ ACCIÓN: REMOVIENDO de favoritos")
        else:
            current_favorites.append(report_id)
            is_favorite = True
            print(f"   → ✅ ACCIÓN: AGREGANDO a favoritos")
        
        print(f"   → Nuevo estado: is_favorite={is_favorite}")
        print(f"   → Nuevos favoritos ({len(current_favorites)}): {current_favorites}")
        print(f"⏱️  Tiempo paso 6: {(time.time() - step_start)*1000:.2f}ms")
        
        # 6. Guardar en Cosmos DB
        step_start = time.time()
        print(f"💾 [7/8] Guardando en Cosmos DB...")
        
        user_doc['settings']['favorite_reports'] = current_favorites
        
        # Intentar guardar con timeout
        try:
            result = container.upsert_item(user_doc)
            print(f"✅ [7/8] Documento guardado exitosamente en {(time.time() - step_start)*1000:.2f}ms")
            print(f"   → ETag: {result.get('_etag', 'N/A')}")
        except Exception as e:
            print(f"❌ [7/8] ERROR al guardar: {str(e)}")
            raise
        
        # 7. Actualizar objeto current_user
        step_start = time.time()
        print(f"🔄 [8/8] Actualizando current_user...")
        
        if hasattr(current_user, 'settings'):
            current_user.settings.favorite_reports = current_favorites
            print(f"   → current_user.settings actualizado")
        
        print(f"⏱️  Tiempo paso 8: {(time.time() - step_start)*1000:.2f}ms")
        
        # 8. Respuesta final
        total_time = time.time() - start_time
        response_data = {
            'success': True,
            'is_favorite': is_favorite,
            'favorites_count': len(current_favorites)
        }
        
        print(f"📤 RESPONSE: {response_data}")
        print(f"✅ [COMPLETADO] Tiempo total: {total_time*1000:.2f}ms")
        print("=" * 80)
        
        return jsonify(response_data)
        
    except Exception as e:
        total_time = time.time() - start_time
        print(f"💥 [ERROR FATAL] {str(e)}")
        print(f"⏱️  Tiempo hasta error: {total_time*1000:.2f}ms")
        import traceback
        traceback.print_exc()
        print("=" * 80)
        return jsonify({'error': str(e)}), 500

@reports_bp.route('/api/reports/data')
@login_required
@permission_required(Permission.VER_REPORTES.value)
def get_reports_data():
    """Obtiene datos para los reportes"""
    return jsonify({})

@reports_bp.route('/api/reports/config')
@login_required
@permission_required(Permission.VER_REPORTES.value)
def get_reports_config():
    """Obtiene configuración de reportes"""
    return jsonify({})

@reports_bp.route('/reports/weekly')
@login_required
@permission_required(Permission.VER_REPORTES.value)
def weekly_report():
    service = WeeklyReportService()
    data = service.get_weekly_report_data()
    return render_template('reports/weekly_report.html', table_data=data['table_data'], table_group_headers=data['table_group_headers'])


@reports_bp.route('/reports/executive')
@login_required
@permission_required(Permission.VER_REPORTES.value)
def executive_report():
    """Reporte ejecutivo"""
    with open('app/config/display_config.json', 'r', encoding='utf-8') as f:
        display_config = json.load(f)

    service = ExecutiveReportService()
    inicio_semana, fin_semana, hoy, mes, ano = get_week_month_info()
    fecha = get_yesterday(as_timestamp=True)
    semana_anterior = {
        'inicio': inicio_semana,
        'fin': fin_semana,
        'hoy': hoy,
        'mes': mes,
        'ano': ano
    }
    fecha_str = datetime.strptime(fecha.split('T')[0], '%Y-%m-%d').strftime('%Y%m%d')
    fecha_actual = datetime.strptime(fecha.split('T')[0], '%Y-%m-%d')
    kpi_dict = {
        'MOVIMIENTO_MINA': {'name': 'Movimiento Mina', 'unit': 'kt'},
        'EXTRACCION_MINA': {'name': 'Extracción Mina', 'unit': 'kt'},
        'EXTRACCION_MINA_F11W': {'name': 'Extracción Mina F11W', 'unit': 'kt'},
        'PLANTA_CONCENTRADORA_TRATAMIENTO': {'name': 'Tratamiento', 'unit': 'kt'},
        'PLANTA_CONCENTRADORA_LEY_CU': {'name': 'Ley Cu', 'unit': '%'},
        'PLANTA_CONCENTRADORA_LEY_MO': {'name': 'Ley Mo', 'unit': 'ppm'},
        'PLANTA_CONCENTRADORA_RECUPERACION_CU': {'name': 'Recuperación', 'unit': '%'},
        'PLANTA_CONCENTRADORA_CU_FINO_PRODUCIDO': {'name': 'Cu Fino Producido', 'unit': 'tmf'},
        'PLANTA_CONCENTRADORA_MO_FINO_PRODUCIDO': {'name': 'Fino Moly Producido', 'unit': 'tmf'},
        'PUERTO_CU_FINO_FILTRADO_PAGABLE': {'name': 'Cu Fino Filtrado Pagable', 'unit': 'tmf'},
        'PUERTO_FINO_MOLY_ENV_PAGABLE': {'name': 'Fino Moly env pagable', 'unit': 'tmf'},
        'ARENAS_PRODUCIDAS': {'name': 'Arenas Producidas', 'unit': 'kt'},
        'ARENAS_COMPACTADAS': {'name': 'Arenas Compactadas', 'unit': 'kt'},
        'BATIMETRIA_MAURO': {'name': 'Batimetría Mauro', 'unit': 'hm3'},
        'MAKE_UP_AGUA_FRESCA': {'name': 'Make Up Agua Fresca', 'unit': 'hm3/t'}
    }
    kpi_ids = list(kpi_dict.keys())
    
    # Run all queries concurrently
    tasks = [
        service.get_executive_report(fecha, kpi_ids),
        service.get_executive_daily_view_report(fecha, kpi_ids),
        service.get_meteorology_data(fecha_str),
        service.get_seguridad_data(),
        service.get_medio_ambiente_data(),
        service.get_hourly_mp10_data(fecha[:10])
    ]
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        table_data, daily_view_data, meteorology_data, seguridad_data, medio_ambiente_data, hourly_mp10_data = loop.run_until_complete(asyncio.gather(*tasks))
    finally:
        loop.close()

    return render_template(
        'reports/executive_report.html',
        data=table_data,
        daily_view_data=daily_view_data,
        kpi_dict=kpi_dict,
        meteorology_data=meteorology_data,
        seguridad_data=seguridad_data,
        medio_ambiente_data=medio_ambiente_data,
        fecha_actual=fecha_actual,
        hourly_mp10_data=hourly_mp10_data,
        table_formats=display_config['table_formats'],
        semana_anterior=semana_anterior) 

@reports_bp.route('/reports/oee', methods=['GET', 'POST'])
@login_required
def oee_report():
    # Obtener filtros de la request
    cia = request.args.get('cia', 'MLP')
    anio = request.args.get('anio')
    mes = request.args.get('mes')
    semana = request.args.get('semana')

    from app.databricks.services.adherencia_geomatrica_service import AdherenciaGeometricaService
    service = AdherenciaGeometricaService()
    df = service.get_adherencia_geometrica()

    anios = sorted(df['anio'].unique()) if not df.empty else []
    meses = sorted(df['mes'].unique()) if not df.empty else []
    semanas = sorted(df['semana'].unique()) if not df.empty else []
    cia_options = sorted(df['cia'].unique()) if 'cia' in df.columns else ['MLP', 'CEN', 'ANT', 'CMZ']

    df_filtrado = df.copy()
    if cia:
        df_filtrado = df_filtrado[df_filtrado['cia'] == cia]
    if anio:
        df_filtrado = df_filtrado[df_filtrado['anio'] == anio]
    if mes:
        df_filtrado = df_filtrado[df_filtrado['mes'] == mes]
        semanas_disponibles = sorted(df_filtrado['semana'].unique(), key=lambda x: int(x.replace('S', '')))
        if semanas_disponibles:
            if not semana or semana not in semanas_disponibles:
                semana_num = int(semana.replace('S', '')) if semana and semana.startswith('S') else None
                if semana_num is not None:
                    menores = [s for s in semanas_disponibles if int(s.replace('S', '')) < semana_num]
                    mayores = [s for s in semanas_disponibles if int(s.replace('S', '')) > semana_num]
                    if menores:
                        semana = menores[-1]
                    elif mayores:
                        semana = mayores[0]
                    else:
                        semana = semanas_disponibles[0]
                else:
                    semana = semanas_disponibles[0]
    semanas = semanas_disponibles
    if semana:
        df_filtrado = df_filtrado[df_filtrado['semana'] == semana]

    def format_percent(val):
        try:
            return round(float(val) * 100, 2)
        except Exception:
            return 0

    fases = df_filtrado['fase'].tolist() if not df_filtrado.empty else []
    dentro_plan = [format_percent(v) for v in df_filtrado['dentro_del_plan'].tolist()] if not df_filtrado.empty else []
    atraso = [format_percent(v) for v in df_filtrado['atraso'].tolist()] if not df_filtrado.empty else []
    fuera_plan = [format_percent(v) for v in df_filtrado['fuera_del_plan'].tolist()] if not df_filtrado.empty else []

    chart_data = {
        'FASE': fases,
        'Dentro del Plan': dentro_plan,
        'Atraso': atraso,
        'Fuera del Plan': fuera_plan
    }

    return render_template(
        'reports/oee_report.html',
        chart_data=chart_data,
        anios=anios,
        meses=meses,
        semanas=semanas,
        anio_seleccionado=anio,
        mes_seleccionado=mes,
        semana_seleccionada=semana
    )

def safe_ratio(real, day):
    try:
        if real is None or day is None:
            return None
        real = float(str(real).strip())
        day = float(str(day).strip())
        if day == 0:
            return None
        return round((real / day) * 100, 1)
    except Exception as e:
        return f'error: {e}'
    
def safe_ratio_compuesta(real_vals, day_vals):
    try:
        real_vals = [float(str(val).strip()) for val in real_vals if val is not None]
        day_vals = [float(str(val).strip()) for val in day_vals if val is not None]
        if any(val == 0 for val in day_vals):
            return None
        if not real_vals or not day_vals:
            return None
        resultado = 1
        for r in real_vals:
            resultado *= r
        for d in day_vals:
            resultado /= d
        return round(resultado * 100, 1)
    except Exception as e:
        return f'error: {e}'


@reports_bp.route('/api/oee/load-data-prueba', methods=['POST'])
def load_data():
    try:       
        fecha_actual = request.json.get('fecha_actual')
        print('fecha_actual', fecha_actual)
        
        service = OeeReportService()
        df_transporte, df_chancado, df_planta = service.get_oee_report_data(fecha_actual)     
                
        if hasattr(df_transporte, 'to_dict'):
            df_transporte = df_transporte.to_dict(orient='records')
        elif not isinstance(df_transporte, list):
            df_transporte = []
            
        if hasattr(df_chancado, 'to_dict'):
            df_chancado = df_chancado.to_dict(orient='records')
        elif not isinstance(df_chancado, list):
            df_chancado = []
            
        if hasattr(df_planta, 'to_dict'):
            df_planta = df_planta.to_dict(orient='records')
        elif not isinstance(df_planta, list):
            df_planta = []            

        df_transporte = [{k: (v if pd.notna(v) else None) for k, v in item.items()} for item in df_transporte]
        df_chancado = [{k: (v if pd.notna(v) else None) for k, v in item.items()} for item in df_chancado]
        df_planta = [{k: (v if pd.notna(v) else None) for k, v in item.items()} for item in df_planta]

        planta_total = next(
            (
                safe_ratio(row['valor_real'], row['valor_day'])
                for row in df_planta
                if row['id_kpi'] == 'RENDIMIENTO'
                and row['valor_real'] is not None
                and row['valor_day'] is not None
            ),
            None
        )

        transporte_total = next(
            (
                safe_ratio_compuesta(
                    [row_disp['valor_real'], row_rend['valor_real'], row_uebd['valor_real']],
                    [row_disp['valor_day'], row_rend['valor_day'], row_uebd['valor_day']]
                )
                for row_disp in df_transporte
                for row_rend in df_transporte
                for row_uebd in df_transporte
                if row_disp['id_kpi'] == 'DISPONIBILIDAD_FISICA_CAEX'
                and row_rend['id_kpi'] == 'RENDIMIENTO_CAEX'
                and row_uebd['id_kpi'] == 'UEBD_CAEX'
                and all(
                    val is not None and val != 'pendiente' for val in [
                        row_disp['valor_real'], row_disp['valor_day'],
                        row_rend['valor_real'], row_rend['valor_day'],
                        row_uebd['valor_real'], row_uebd['valor_day']
                    ]
                )
            ),
            None
        )

        chancado_total = next(
            (
                safe_ratio_compuesta(
                    [row_disp['valor_real'], row_rend['valor_real'], row_uebd['valor_real']],
                    [row_disp['valor_day'], row_rend['valor_day'], row_uebd['valor_day']]
                )
                for row_disp in df_chancado
                for row_rend in df_chancado
                for row_uebd in df_chancado
                if row_disp['id_kpi'] == 'DISPONIBILIDAD_FISICA_CHANCADO'
                and row_rend['id_kpi'] == 'RENDIMIENTO_CHANCADO'
                and row_uebd['id_kpi'] == 'UEBD_CHANCADO'
                and all(
                    val is not None and val != 'pendiente' for val in [
                        row_disp['valor_real'], row_disp['valor_day'],
                        row_rend['valor_real'], row_rend['valor_day'],
                        row_uebd['valor_real'], row_uebd['valor_day']
                    ]
                )
            ),
            None
        )

        data = {
            'fecha_actual': fecha_actual,
            'df_transporte': df_transporte,
            'df_chancado': df_chancado,
            'df_planta': df_planta,
            'planta_total': planta_total,
            'transporte_total': transporte_total,
            'chancado_total': chancado_total
        }
            
        return jsonify(data), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@reports_bp.route('/reports/grafico-prueba')
@login_required
def grafico_prueba():
    data = {
        'FASE': ['F12N', 'F10N', 'F9SE', 'F11W', 'TOTAL MES'],
        'Dentro del Plan': [79, 0, 78, 61, 54],
        'Atraso': [21, 0, 22, 39, 21],
        'Fuera del Plan': [54, 0, 12, 28, 24]
    }
    return render_template('reports/oee_report.html', chart_data=data)

def _get_adherencia_data():
    """Función helper para obtener datos de adherencia geométrica"""
    cia = request.args.get('cia', 'MLP')
    anio = request.args.get('anio')
    mes = request.args.get('mes')
    if not mes:
        meses_nombres = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
                        'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
        mes_actual_numero = datetime.now().month
        mes = meses_nombres[mes_actual_numero - 1]
    
    semana = request.args.get('semana')

    from app.databricks.services.adherencia_geomatrica_service import AdherenciaGeometricaService
    service = AdherenciaGeometricaService()

    df = service.get_adherencia_geometrica()
    df_cierre_mes = service.get_adherencia_geometrica_cierre_mes()
    df_ppto = service.get_adherencia_geometrica_ppto()
    df_ppto_fases = service.get_adherencia_geometrica_ppto_fases()

    df = df.copy()
    df_cierre_mes = df_cierre_mes.copy()
    df_ppto = df_ppto.copy()
    df_ppto_fases = df_ppto_fases.copy()

    for d in [df, df_cierre_mes, df_ppto, df_ppto_fases]:
        for col in d.columns:
            if pd.api.types.is_datetime64_any_dtype(d[col]):
                d[col] = d[col].astype(str)

    cia_options = ['MLP', 'CEN', 'ANT', 'CMZ']
    anios = sorted(df['anio'].unique()) if not df.empty else []
    meses = sorted(df['mes'].unique()) if not df.empty else []
    semanas = sorted(df['semana'].unique()) if not df.empty else []

    df_filtrado = df.copy()
    if cia:
        df_filtrado = df_filtrado[df_filtrado['cia'] == cia]
    if anio:
        df_filtrado = df_filtrado[df_filtrado['anio'] == anio]
    if mes:
        df_filtrado = df_filtrado[df_filtrado['mes'] == mes]
        semanas = sorted(df_filtrado['semana'].unique())
    if semana:
        df_filtrado = df_filtrado[df_filtrado['semana'] == semana]

    orden_fases_mlp = [
        'F9SE', 'F10N', 'F11W', 'F12N',
        'FASES MINERAL', 'FASES DESARROLLO', 'TOTAL MES'
    ]
    orden_fases_cen = [
        'ESP F07', 'ESP F10', 'ESS F04', 'ESS F05',
        'LLA F03', 'ENC F01', 'FASES MINERAL', 'FASES DESARROLLO', 'TOTAL MES'
    ]
    indices_por_cia = {
        'MLP': {fase: idx for idx, fase in enumerate(orden_fases_mlp)},
        'CEN': {fase: idx for idx, fase in enumerate(orden_fases_cen)}
    }

    def format_percent(val):
        try:
            return round(float(val) * 100, 2)
        except Exception:
            return 0

    if not df_filtrado.empty:
        if cia in indices_por_cia:
            df_filtrado['fase_indice'] = df_filtrado['fase'].map(indices_por_cia[cia])
            df_filtrado = df_filtrado.sort_values('fase_indice')
        else:
            df_filtrado['fase_indice'] = 0
            df_filtrado = df_filtrado.sort_values('fase_indice')

    chart_data = {
        'FASE': df_filtrado['fase'].tolist() if not df_filtrado.empty else [],
        'Dentro del Plan': [format_percent(v) for v in df_filtrado['dentro_del_plan'].tolist()] if not df_filtrado.empty else [],
        'Atraso': [format_percent(v) for v in df_filtrado['atraso'].tolist()] if not df_filtrado.empty else [],
        'Fuera del Plan': [format_percent(v) for v in df_filtrado['fuera_del_plan'].tolist()] if not df_filtrado.empty else []
    }

    df_cierre_mes_filtrado = df_cierre_mes.copy()
    if cia:
        df_cierre_mes_filtrado = df_cierre_mes_filtrado[df_cierre_mes_filtrado['cia'] == cia]
    if anio:
        df_cierre_mes_filtrado = df_cierre_mes_filtrado[df_cierre_mes_filtrado['anio'] == anio]
    if mes:
        df_cierre_mes_filtrado = df_cierre_mes_filtrado[df_cierre_mes_filtrado['mes'] == mes]

    if not df_cierre_mes_filtrado.empty:
        if cia in indices_por_cia:
            df_cierre_mes_filtrado['fase_indice'] = df_cierre_mes_filtrado['fase'].map(indices_por_cia[cia])
            df_cierre_mes_filtrado = df_cierre_mes_filtrado.sort_values('fase_indice')
        else:
            df_cierre_mes_filtrado['fase_indice'] = 0
            df_cierre_mes_filtrado = df_cierre_mes_filtrado.sort_values('fase_indice')

    chart_data_mes = {
        'FASE': df_cierre_mes_filtrado['fase'].tolist() if not df_cierre_mes_filtrado.empty else [],
        'Dentro del Plan': [format_percent(v) for v in df_cierre_mes_filtrado['dentro_del_plan'].tolist()] if not df_cierre_mes_filtrado.empty else [],
        'Atraso': [format_percent(v) for v in df_cierre_mes_filtrado['atraso'].tolist()] if not df_cierre_mes_filtrado.empty else [],
        'Fuera del Plan': [format_percent(v) for v in df_cierre_mes_filtrado['fuera_del_plan'].tolist()] if not df_cierre_mes_filtrado.empty else []
    }

    total_mes_data = df_cierre_mes.copy()
    if cia:
        total_mes_data = total_mes_data[total_mes_data['cia'] == cia]
    total_mes_data = total_mes_data[total_mes_data['fase'] == 'TOTAL MES']
    meses_orden = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
    total_mes_data['mes'] = pd.Categorical(total_mes_data['mes'], categories=meses_orden, ordered=True)
    total_mes_data = total_mes_data.sort_values('mes')
    chart_data_total_mes = {
        'meses': total_mes_data['mes'].tolist(),
        'Dentro del Plan': [format_percent(v) for v in total_mes_data['dentro_del_plan'].tolist()],
        'Atraso': [format_percent(v) for v in total_mes_data['atraso'].tolist()],
        'Fuera del Plan': [format_percent(v) for v in total_mes_data['fuera_del_plan'].tolist()]
    }

    proceso_options = sorted(df_ppto['proceso'].unique()) if not df_ppto.empty else []
    proceso = request.args.get('proceso', proceso_options[0] if proceso_options else None)
    df_ppto_filtrado = df_ppto.copy()
    if cia:
        df_ppto_filtrado = df_ppto_filtrado[df_ppto_filtrado['cia'] == cia]
    if proceso:
        df_ppto_filtrado = df_ppto_filtrado[df_ppto_filtrado['proceso'] == proceso]
    df_ppto_total_mes = df_ppto_filtrado[df_ppto_filtrado['fase'] == 'TOTAL MES']
    df_ppto_total_mes['mes'] = pd.Categorical(df_ppto_total_mes['mes'], categories=meses_orden, ordered=True)
    df_ppto_total_mes = df_ppto_total_mes.sort_values('mes')
    chart_data_ppto = {
        'meses': df_ppto_total_mes['mes'].tolist(),
        'Dentro del Plan': [format_percent(v) for v in df_ppto_total_mes['dentro_del_plan'].tolist()],
        'Atraso': [format_percent(v) for v in df_ppto_total_mes['atraso'].tolist()],
        'Fuera del Plan': [format_percent(v) for v in df_ppto_total_mes['fuera_del_plan'].tolist()]
    }

    meses = [m for m in meses_orden if m in meses]

    def get_week_range(anio, mes, semana):
        meses_map = {
            'Enero': 1, 'Febrero': 2, 'Marzo': 3, 'Abril': 4, 'Mayo': 5, 'Junio': 6,
            'Julio': 7, 'Agosto': 8, 'Septiembre': 9, 'Octubre': 10, 'Noviembre': 11, 'Diciembre': 12
        }
        mes_num = meses_map.get(mes)
        if not (anio and mes_num and semana and semana.startswith('S')):
            return None, None

        semana_idx = int(semana.replace('S', '')) - 1
        primer_dia = datetime(int(anio), mes_num, 1)
        primer_domingo = primer_dia + timedelta(days=(6 - primer_dia.weekday()) % 7)
        semanas = []
        inicio = primer_dia
        fin = primer_domingo
        semanas.append((inicio, fin))
        while True:
            inicio = fin + timedelta(days=1)
            fin = inicio + timedelta(days=6)
            if inicio.month != mes_num:
                break
            if fin.month != mes_num:
                ultimo_dia = (inicio.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
                fin = ultimo_dia
            semanas.append((inicio, fin))
            if fin.month != mes_num or fin.day == ((inicio.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)).day:
                break
        if semana_idx < len(semanas):
            return semanas[semana_idx][0].strftime('%Y-%m-%d'), semanas[semana_idx][1].strftime('%Y-%m-%d')
        else:
            return None, None

    fecha_inicio, fecha_fin = get_week_range(anio, mes, semana) if (anio and mes and semana) else (None, None)

    def get_image_url(anio, mes, semana):
        base_url = "/static/imagenes_conciliacion"
        if anio and mes and semana:
            return f"{base_url}/{anio}/{mes}/{semana}.jpg"
        return None

    image_url = get_image_url(anio, mes, semana)

    all_data = df.to_dict(orient='records')
    all_data_cierre_mes = df_cierre_mes.to_dict(orient='records')
    all_data_ppto = df_ppto.to_dict(orient='records')
    all_data_ppto_fases = df_ppto_fases.to_dict(orient='records')

    return {
        'chart_data': chart_data,
        'chart_data_mes': chart_data_mes,
        'chart_data_total_mes': chart_data_total_mes,
        'cia_options': cia_options,
        'cia': cia,
        'anios': anios,
        'meses': meses,
        'semanas': semanas,
        'anio_seleccionado': anio,
        'mes_seleccionado': mes,
        'semana_seleccionada': semana,
        'fecha_inicio': fecha_inicio,
        'fecha_fin': fecha_fin,
        'chart_data_ppto': chart_data_ppto,
        'proceso_options': proceso_options,
        'proceso_seleccionado': proceso,
        'all_data': json.dumps(all_data),
        'all_data_cierre_mes': json.dumps(all_data_cierre_mes),
        'all_data_ppto': json.dumps(all_data_ppto),
        'all_data_ppto_fases': json.dumps(all_data_ppto_fases),
    }

@reports_bp.route('/reports/adherencia-geometrica')
@login_required
def adherencia_geometrica_report():
    data = _get_adherencia_data()
    return render_template('reports/adherencia_geometrica.html', **data)

@reports_bp.route('/reports/adherencia_geometrica_ppto')
@login_required
def adherencia_geometrica_ppto():
    data = _get_adherencia_data()
    return render_template('reports/adherencia_geometrica_ppto.html', **data)

@reports_bp.route('/reports/adherencia_geometrica_6_6')
@login_required
def adherencia_geometrica_6_6():
    data = _get_adherencia_data()
    return render_template('reports/adherencia_geometrica_6_6.html', **data)

@reports_bp.route('/reports/catalogo')
@login_required
@permission_required(Permission.VER_REPORTES.value)
def catalogo():
    return render_template(
        'reports/reports_catalogo.html',
        daily_data=98.5,
        last_update="2025-10-01"
    )

def normalize_percentages(dentro, atraso, fuera):
    total = dentro + atraso + fuera
    if total == 0:
        return 0, 0, 0
    return (
        round(dentro * 100 / total, 2),
        round(atraso * 100 / total, 2),
        round(fuera * 100 / total, 2)
    )

from flask import request, current_app

@reports_bp.route('/api/log_page_load_time', methods=['POST'])
def log_page_load_time():
    try:
        payload = request.get_json(silent=True) or {}
        current_app.logger.info("PAGE LOAD TIME - path: %s loadTimeMs: %s ts:%s", payload.get('path'), payload.get('pageLoadMs') or payload.get('loadTimeMs'), payload.get('ts'))
        resources = payload.get('resources') or payload.get('resources', [])
        if resources:
            for r in (resources[:10]):
                current_app.logger.info("RESOURCE TIMING: %s  %sms  %s", r.get('type'), r.get('duration'), r.get('name'))
    except Exception as ex:
        current_app.logger.exception("Error al procesar log_page_load_time: %s", ex)
    return ('', 204)

@reports_bp.route('/api/reports/favorites/debug', methods=['GET'])
@login_required
def debug_favorites():
    """Endpoint de debug para ver el estado actual de favoritos"""
    from azure.cosmos import exceptions
    
    try:
        cosmos_client = current_app.cosmos_client
        database = cosmos_client.get_database_client(current_app.config['DATABASE_NAME'])
        container = database.get_container_client('users')
        
        user_id = current_user.id
        
        try:
            user_doc = container.read_item(item=user_id, partition_key=user_id)
            favorites = user_doc.get('settings', {}).get('favorite_reports', [])
            
            return jsonify({
                'user_id': user_id,
                'favorites': favorites,
                'favorites_count': len(favorites),
                'document_exists': True
            })
        except exceptions.CosmosResourceNotFoundError:
            return jsonify({
                'user_id': user_id,
                'favorites': [],
                'favorites_count': 0,
                'document_exists': False
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
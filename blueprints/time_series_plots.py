from flask import Blueprint, render_template, request, jsonify
from typing import List, Dict, Any, Tuple
import pandas as pd
import numpy as np
from flask_login import login_required, current_user
from app.db.databricks_connection import DbConnection
from app.utils.cosmos_helpers import get_results_container
import uuid
import traceback
from datetime import datetime # Necesario para el timestamp

time_series_plots_bp = Blueprint('time_series_plots', __name__)

@time_series_plots_bp.route('/analysis/time-series-plots', methods=['GET'])
@login_required
def time_series_plots_index():
    return render_template('time_series_plots/time_series_plots.html', message="time_series_plots")

def build_query(kpi_ids: List[str], fecha_inicio: str, fecha_fin: str, grupo: str) -> str:
    """
    Build SQL query for time series data based on frontend parameters
    (Query de la Plataforma 1)
    """
    if not kpi_ids:
        quoted_kpis = "('')"
    else:
        quoted_kpis = ', '.join(f"'{k}'" for k in kpi_ids)
    
    query = f"""SELECT fecha, id_kpi_visualizacion, nivel, valor, unidad, grupo
                 FROM cen_provisioning.reportabilidad_time_series_era_cen
                 WHERE nivel NOT IN ('diff_st_r', 'diff_ps_r', 'diff_pa_r')
                 AND id_kpi_visualizacion IN ({quoted_kpis})
                 AND grupo IN ('{grupo}')
                 AND fecha BETWEEN '{fecha_inicio}' AND '{fecha_fin} 23:59:59'
                 ORDER BY id_kpi_visualizacion, fecha, grupo ASC;"""
    
    return query

def fetch_dataframe_from_db(query: str) -> pd.DataFrame:
    """
    Execute query and return DataFrame using the proper DbConnection pattern
    (Lógica de Plataforma 2)
    """
    db_connection = DbConnection()
    cursor = None
    try:
        cursor = db_connection.get_cursor()
        cursor.execute(query)
        df = cursor.fetchall_arrow().to_pandas()
        
        if 'valor' in df.columns:
            df['valor'] = pd.to_numeric(df['valor'], errors='coerce')
        if 'fecha' in df.columns:
            df['fecha'] = pd.to_datetime(df['fecha'], errors='coerce')
            
        return df.dropna(subset=['fecha', 'valor']) # Ignorar filas sin fecha o valor
    except Exception as e:
        traceback.print_exc()
        return pd.DataFrame()
    finally:
        try:
            if cursor:
                cursor.close()
        except Exception as close_err:
            pass

def calculate_descriptive_stats(data_list: List[Any]) -> Dict[str, Any]:
    """
    Calculates descriptive statistics for a list of numbers, ignoring Nones/NaNs.
    (Lógica de Plataforma 2)
    """
    numeric_data = [pd.to_numeric(x, errors='coerce') for x in data_list]
    valid_data = [x for x in numeric_data if pd.notna(x)]

    if not valid_data:
        return {
            "promedio": None, "mediana": None, "suma_total": None,
            "maximo": None, "minimo": None, "desv_est": None,
            "p90": None, "p95": None
        }

    valid_array = np.array(valid_data)
    try:
        stats = {
            "promedio": float(round(np.mean(valid_array), 1)),
            "mediana": float(round(np.median(valid_array), 1)),
            "suma_total": float(round(np.sum(valid_array), 1)),
            "maximo": float(round(np.max(valid_array), 1)),
            "minimo": float(round(np.min(valid_array), 1)),
            "desv_est": float(round(np.std(valid_array), 1)) if len(valid_array) > 1 else 0.0,
            "p90": float(round(np.percentile(valid_array, 90), 1)),
            "p95": float(round(np.percentile(valid_array, 95), 1))
        }
        # Reemplazar NaN (si ocurre, ej. en desv_est con 1 solo dato) por None
        for key, value in stats.items():
            if np.isnan(value):
                stats[key] = None
        return stats
    except Exception as e:
        traceback.print_exc()
        return {
            "promedio": None, "mediana": None, "suma_total": None,
            "maximo": None, "minimo": None, "desv_est": None,
            "p90": None, "p95": None
        }

def transform_dataframe_to_json(df: pd.DataFrame, selected_kpis_info: List[Dict]) -> List[Dict]:
    """
    Transform DataFrame to the required JSON structure and add descriptive statistics.
    (Lógica de Plataforma 2)
    """
    result = []
    
    # Crear un "lookup" para obtener la unidad desde la data de entrada
    unit_lookup = {}
    for kpi in selected_kpis_info:
        if isinstance(kpi, dict):
            # Asumimos que la data de entrada (selected_kpis) tiene 'id_kpi' y 'unidad_de_medida'
            # O 'id_kpi_visualizacion' y 'unidad_de_medida'
            key = kpi.get('id_kpi_visualizacion', kpi.get('id_kpi')) 
            unit = kpi.get('unidad_de_medida', kpi.get('unit', 'N/A'))
            if key:
                unit_lookup[key] = unit

    grouped = df.groupby('id_kpi_visualizacion')

    for kpi_visual_name, kpi_data in grouped:
        kpi_data = kpi_data.sort_values('fecha')
        
        kpi_data['fecha'] = pd.to_datetime(kpi_data['fecha'], errors='coerce')
        kpi_data = kpi_data.dropna(subset=['fecha'])
        if kpi_data.empty:
            continue

        fechas_dt = kpi_data['fecha'].unique()
        fechas_dt_sorted = sorted([f for f in fechas_dt if pd.notna(f)])
        fechas_str = [pd.Timestamp(fecha).strftime('%Y-%m-%d') for fecha in fechas_dt_sorted]

        if not fechas_str:
            continue

        # Usar la unidad del 'lookup' o tomarla del dataframe como fallback
        unidad = unit_lookup.get(kpi_visual_name)
        if not unidad or unidad == 'N/A':
            unidad = kpi_data['unidad'].iloc[0] if not kpi_data.empty else "N/A"

        kpi_obj = {
            'id_kpi': kpi_visual_name, 
            'fechas': fechas_str,
            'unidad': unidad,
            'v_r': [], 'v_st': [], 'v_ps': [], 'v_pa': [],
            'estadisticas': {}
        }

        try:
            pivot_df = kpi_data.pivot(index='fecha', columns='nivel', values='valor')
        except ValueError: # Manejar duplicados
            kpi_data_dedup = kpi_data.drop_duplicates(subset=['fecha', 'nivel'], keep='first')
            try:
                pivot_df = kpi_data_dedup.pivot(index='fecha', columns='nivel', values='valor')
            except Exception as p_err:
                continue
        
        # Re-indexar para asegurar que las fechas coincidan
        pivot_df = pivot_df.reindex(fechas_dt_sorted)

        for nivel in ['v_r', 'v_st', 'v_ps', 'v_pa']:
            if nivel in pivot_df.columns:
                values = [round(float(x), 1) if pd.notna(x) else None for x in pivot_df[nivel].tolist()]
                kpi_obj[nivel] = values
                
                # Calcular estadísticas descriptivas
                kpi_obj['estadisticas'][nivel] = calculate_descriptive_stats(values)

                series = pivot_df[nivel].dropna()
                promedio_mensual_valores = []
                promedio_mensual_fechas = []

                if not series.empty:
                    if not isinstance(series.index, pd.DatetimeIndex):
                        series.index = pd.to_datetime(series.index, errors='coerce')
                        series = series.dropna() # Dropear si la conversión de fecha falla

                    if not series.empty:
                        monthly_groups = series.groupby(series.index.to_period('M'))
                        monthly_means = monthly_groups.mean()
                        # Mapear las fechas reales para encontrar la más cercana al día 15
                        monthly_dates_map = monthly_groups.apply(lambda x: sorted(x.index.tolist()))

                        for month_period, mean_value in monthly_means.items():
                            if pd.notna(mean_value):
                                available_dates = monthly_dates_map.get(month_period, [])
                                if available_dates:
                                    # Buscar la fecha más cercana al día 15
                                    target_date = pd.Timestamp(year=month_period.year, month=month_period.month, day=15)
                                    closest_date = min(available_dates, key=lambda d: abs(d - target_date))
                                    
                                    date_str = closest_date.strftime('%Y-%m-%d')
                                    value_float = round(float(mean_value), 1)

                                    promedio_mensual_valores.append(value_float)
                                    promedio_mensual_fechas.append(date_str)
                
                kpi_obj['estadisticas'][nivel]['promedio_mensual'] = {
                    'valores': promedio_mensual_valores,
                    'fechas': promedio_mensual_fechas
                }
            
            else:
                # Si el nivel no existe, rellenar con Nones
                kpi_obj[nivel] = [None] * len(fechas_str)
                kpi_obj['estadisticas'][nivel] = calculate_descriptive_stats([None])
                kpi_obj['estadisticas'][nivel]['promedio_mensual'] = {'valores': [], 'fechas': []}

        result.append(kpi_obj)

    return result


@time_series_plots_bp.route('/analysis/time-series-plots/data', methods=['POST'])
@login_required
def time_series_plots_data():
    data = request.json
    try:
        selected_kpis_payload = data.get('selectedKpis', [])
        
        kpi_ids = []
        for kpi in selected_kpis_payload:
            if isinstance(kpi, dict):

                kpi_id = kpi.get('id_kpi', kpi.get('id_kpi_visualizacion')) 
                if kpi_id:
                    kpi_ids.append(kpi_id)
            elif isinstance(kpi, str):

                kpi_ids.append(kpi)
        
        kpi_ids = list(dict.fromkeys(kpi_ids))


        time_range = data.get('timeRange', {})
        fecha_inicio = time_range.get('fechaInicio')
        fecha_fin = time_range.get('fechaFin')
        

        acumulacion_payload = data.get('acumulacion', {})
        if isinstance(acumulacion_payload, str):
            grupo = acumulacion_payload
        elif isinstance(acumulacion_payload, dict):
            grupo = acumulacion_payload.get('value', 'diario')
        else:
            grupo = 'diario'
        
        if kpi_ids and fecha_inicio and fecha_fin:
            
            sql_query = build_query(kpi_ids, fecha_inicio, fecha_fin, grupo)
            
            df = fetch_dataframe_from_db(sql_query)

            if df.empty:
                return jsonify({
                    "message": "No data found", "status": "success", "data": [],
                    "metadata": {"total_kpis": 0, "date_range": {"start": fecha_inicio, "end": fecha_fin}, "aggregation": grupo, "records_processed": 0}
                })

            json_result = transform_dataframe_to_json(df, selected_kpis_payload)
            
            return jsonify({
                "message": "Data processed successfully",
                "status": "success",
                "data": json_result,
                "metadata": {
                    "total_kpis": len(json_result),
                    "date_range": {"start": fecha_inicio, "end": fecha_fin},
                    "aggregation": grupo,
                    "records_processed": len(df)
                }
            })
        else:
            
            missing = []
            if not kpi_ids: missing.append("KPI IDs")
            if not fecha_inicio: missing.append("Start Date")
            if not fecha_fin: missing.append("End Date")
            return jsonify({
                "message": "Missing required parameters", "status": "error",
                "error": f"Missing: {', '.join(missing)}", "data": None
            }), 400
            
    except Exception as e:
        error_message = f"Error processing data: {str(e)}"
        print(error_message)
        traceback.print_exc()
        
        return jsonify({
            "message": "Internal server error", "status": "error",
            "error": error_message, "data": None
        }), 500


@time_series_plots_bp.route('/analysis/time-series-plots/schedule', methods=['POST'])
@login_required
def time_series_plots_schedule():
    """
    Handle scheduling of time series analysis
    (Lógica de Archivo 1, pero con el 'config' de Archivo 2)
    """
    try:
        data = request.json
        container = get_results_container()
        
        documento_id = str(uuid.uuid4())
        nombre_de_la_serie = data.get('nombreSerie', f'Scheduled Plot {documento_id[:8]}')
        descripcion = data.get('descripcion', '')
        selected_kpis = data.get('selectedKpis', [])
        
        # Usar la lógica de 'acumulacion' de Archivo 2
        acumulacion_payload = data.get('acumulacion', 'diario')
        if isinstance(acumulacion_payload, dict):
            acumulacion_val = acumulacion_payload.get('value', 'diario')
        else:
            acumulacion_val = str(acumulacion_payload)
            
        tipo_actualizacion = data.get('tipoActualizacion', 'diario')
        configuracion_horario = data.get('configuracion', {})
        dias_pasado = data.get('dias_pasado', 0) # Necesario para results.py
        dias_futuro = data.get('dias_futuro', 0) # Necesario para results.py

        config = {
            "selected_kpis": selected_kpis, # Guarda los dicts completos
            "acumulacion": acumulacion_val,
            "tipo_actualizacion": tipo_actualizacion,
            "configuracion_horario": configuracion_horario,
            "timeRange": data.get('timeRange', {"value": "N/A", "label": "N/A", "fechaInicio": None, "fechaFin": None}),
            "dias_pasado": dias_pasado,
            "dias_futuro": dias_futuro,
            
        
            "appearanceSettings": data.get('appearanceSettings', {}),
            "advancedSettings": data.get('advancedSettings', {}),
            "customPlotTitles": data.get('customPlotTitles', {}),
            "customUnitTitles": data.get('customUnitTitles', {})
        }

        documento_programacion = {
            "id": documento_id,
            "tipo": "Serie de tiempo", 
            "fecha_creacion": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "user_id": current_user.id,
            "nombre_serie": nombre_de_la_serie,
            "descripcion": descripcion,
            "config": config 
        }

        container.upsert_item(documento_programacion)
        
        return jsonify({
            "message": "Schedule configuration received and saved successfully",
            "status": "success",
            "schedule_id": documento_id
        })
        
    except Exception as e:
        error_message = f"Error processing schedule: {str(e)}"
        print(error_message)
        traceback.print_exc()
        
        return jsonify({
            "message": "Internal server error during scheduling",
            "status": "error", 
            "error": error_message
        }), 500
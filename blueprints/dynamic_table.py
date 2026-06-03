from datetime import datetime
import uuid
from flask import Blueprint, render_template, request, jsonify, send_file
from typing import List, Dict, Any, Tuple, Optional
import pandas as pd
import numpy as np
from flask_login import login_required, current_user
from app.db.databricks_connection import DbConnection
import io 
import re
from app.utils.cosmos_helpers import get_results_container
import xlsxwriter

dynamic_table_bp = Blueprint('dynamic_table', __name__)

MESES_ES_ABBR = {
    1: 'ene', 2: 'feb', 3: 'mar', 4: 'abr', 5: 'may', 6: 'jun',
    7: 'jul', 8: 'ago', 9: 'sep', 10: 'oct', 11: 'nov', 12: 'dic'
}

def format_date_to_spanish(dates) -> pd.Index:
    dt_index = pd.to_datetime(dates)
    formatted = [f"{d.day:02d}-{MESES_ES_ABBR[d.month]}" for d in dt_index]
    return pd.Index(formatted)

def ensure_plan_includes_vr(plans: List[str]) -> List[str]:
    plans_copy = list(plans)
    if 'v_r' not in plans_copy:
        plans_copy.append('v_r')
    return plans_copy

def ensure_aggs_include_diario(aggs: List[str]) -> List[str]:
    aggs_copy = list(aggs)
    if 'diario' not in aggs_copy:
        aggs_copy.append('diario')
    return aggs_copy

def normalize_date_range(date_a: Optional[str], date_b: Optional[str]) -> Tuple[Optional[str], Optional[str]]:

    # Si alguna es nula, las devolvemos tal cual para que la query maneje el nulo
    if not date_a or not date_b:
        return date_a, date_b

    try:
        # Convertimos a objetos datetime para poder comparar lógicamente
        dt_a = datetime.strptime(date_a, '%Y-%m-%d')
        dt_b = datetime.strptime(date_b, '%Y-%m-%d')

        # Si la fecha A es posterior a la B, las intercambiamos
        if dt_a > dt_b:
            return date_b, date_a
            
        return date_a, date_b

    except ValueError:
        # En caso de formato inválido, devolvemos el orden original 
        # para no romper el flujo, o podrías lanzar una excepción.
        return date_a, date_b


def build_query(kpi_ids: List[str], plans: List[str], aggs: List[str], reference_date: str = None, start_date_td: Optional[str] = None, end_date_td: Optional[str] = None) -> str:
    quoted_kpis = ', '.join(f"'{k}'" for k in kpi_ids) or "('')"
    quoted_plans = ', '.join(f"'{p}'" for p in plans) or "('')"
    quoted_aggs = ', '.join(f"'{a}'" for a in aggs) or "('')"
    
    start_date, end_date = normalize_date_range(start_date_td, end_date_td)

    query = f"""SELECT fecha, id_kpi_visualizacion, nivel, valor, grupo, cia, 'Directo' as criterio_cumplimiento
                FROM amsa_provisioning.reportabilidad_data_entry_series_time_kpi_fabrica_filtered_aux_test
                WHERE DATE(fecha) >= '{start_date}' AND DATE(fecha) <= '{end_date}'
                  AND nivel IN ({quoted_plans})
                  AND id_kpi IN ({quoted_kpis})
                  AND grupo IN ({quoted_aggs})
                  --AND criterio_cumplimiento IS NOT NULL
                ORDER BY id_kpi_visualizacion, fecha, grupo ASC;"""

    
    return query

def fetch_dataframe_from_db(query: str) -> pd.DataFrame:
    db_connection = DbConnection()
    cursor = None
    try:
        cursor = db_connection.get_cursor()
        cursor.execute(query)
        df = cursor.fetchall_arrow().to_pandas()
        return df
    finally:
        try:
            if cursor:
                cursor.close()
        except Exception:
            pass

def pivot_by_plans(df: pd.DataFrame, plans_for_query: List[str]) -> pd.DataFrame:
    df = df.copy()
    df['fecha'] = pd.to_datetime(df['fecha'])
    pivot = (
        df.pivot_table(
            index=['fecha', 'id_kpi_visualizacion', 'grupo'],
            columns='nivel',
            values='valor',
            aggfunc='first'
        )
        .reindex(columns=plans_for_query)
        .reset_index()
    )
    pivot.columns.name = None
    return pivot

def get_unique_dates_from_pivot(pivoted_df: pd.DataFrame) -> List[pd.Timestamp]:
    unique_dates = pivoted_df['fecha'].dt.date.drop_duplicates().sort_values()
    return list(pd.to_datetime(unique_dates))

def get_formatted_unique_dates_from_list(dates_list: List[pd.Timestamp]) -> List[str]:
    return format_date_to_spanish(dates_list).tolist()

def aggregate_plan_values_for_group(
    group_df: pd.DataFrame,
    selected_plans: List[str],
    canonical_dates: List[pd.Timestamp],
    expected_agg_groups: List[str]
) -> Dict[str, Dict[str, List[Any]]]:
    plan_agg: Dict[str, Dict[str, List[Any]]] = {plan: {} for plan in selected_plans}

    df_copy = group_df.copy()
    df_copy['fecha_date'] = pd.to_datetime(df_copy['fecha']).dt.date

    group_map = {agg_name: agg_df for agg_name, agg_df in df_copy.groupby('grupo')}

    for agg_name in expected_agg_groups:
        agg_df = group_map.get(agg_name)
        if agg_df is None or agg_df.empty:
            for plan in selected_plans:
                plan_agg[plan][agg_name] = [np.nan for _ in canonical_dates]
            continue

        try:
            agg_idx = agg_df.set_index(agg_df['fecha_date'])
        except Exception:
            agg_idx = agg_df

        for plan in selected_plans:
            if plan in agg_df.columns:
                try:
                    idx_series = agg_idx[plan]
                    mapping = idx_series.to_dict()
                except Exception:
                    mapping = {}

                values = []
                for d in canonical_dates:
                    v = mapping.get(d.date(), np.nan)
                    values.append(v)
                plan_agg[plan][agg_name] = values
            else:
                plan_agg[plan][agg_name] = [np.nan for _ in canonical_dates]

    return plan_agg

def compute_diff_and_percentage(
    base_data: Dict[str, List[float]],
    compare_data: Dict[str, List[float]]
) -> Tuple[Dict[str, List[float]], Dict[str, List[float]]]:
    diff_result: Dict[str, List[float]] = {}
    pd_result: Dict[str, List[float]] = {}

    with np.errstate(divide='ignore', invalid='ignore'):
        for group in base_data.keys():
            if group in compare_data:
                try:
                    base_vals = np.array(base_data[group], dtype=float)
                    compare_vals = np.array(compare_data[group], dtype=float)
                except Exception:
                    base_vals = np.array([np.nan if (x is None or (isinstance(x, float) and np.isnan(x))) else float(x) for x in base_data[group]], dtype=float)
                    compare_vals = np.array([np.nan if (x is None or (isinstance(x, float) and np.isnan(x))) else float(x) for x in compare_data[group]], dtype=float)
      
                diff_vals = base_vals - compare_vals
                percentage_vals = np.divide(diff_vals, compare_vals, out=np.zeros_like(diff_vals), where=(compare_vals != 0)) * 100
                percentage_vals = np.where(np.isfinite(percentage_vals), percentage_vals, 0)
                diff_result[group] = diff_vals.tolist()
                pd_result[group] = percentage_vals.tolist()

    return diff_result, pd_result

def format_values_dicts(kpi_dict: Dict[str, Any]) -> None:
    for key, val in list(kpi_dict.items()):
        if isinstance(val, dict):
            for agg_key, values in list(val.items()):
                formatted = []
                for v in values:
                    if pd.isna(v) or v is None:
                        formatted.append("N/A")
                    else:
                        try:
                            num = float(v)
                            if abs(num) < 1:
                                formatted_val = f"{num:.3f}"
                            elif abs(num) <= 100:
                                formatted_val = f"{num:.2f}"
                            else:
                                formatted_val = f"{num:.1f}"
                            formatted.append(formatted_val)
                        except Exception:
                            formatted.append(str(v))
                val[agg_key] = formatted

def process_dataframe(df: pd.DataFrame, selected_plans: List[str], expected_agg_groups: List[str]) -> List[Dict[str, Any]]:
    try:
        criterio_map = (
            df[['id_kpi_visualizacion', 'criterio_cumplimiento']]
            .dropna(subset=['id_kpi_visualizacion'])
            .drop_duplicates(subset=['id_kpi_visualizacion'])
            .set_index('id_kpi_visualizacion')['criterio_cumplimiento']
            .to_dict()
        )
    except Exception:
        criterio_map = {}

    plans_for_query = ensure_plan_includes_vr(selected_plans)
    pivoted = pivot_by_plans(df, plans_for_query)

    canonical_dates = get_unique_dates_from_pivot(pivoted)
    formatted_dates = get_formatted_unique_dates_from_list(canonical_dates)

    grouped_result: List[Dict[str, Any]] = []

    for kpi_name, group_df in pivoted.groupby('id_kpi_visualizacion'):
        kpi_record: Dict[str, Any] = {'id_kpi_visualizacion': kpi_name}
        kpi_record['fechas'] = formatted_dates
        kpi_record['criterio_cumplimiento'] = criterio_map.get(kpi_name)

        plan_aggregates = aggregate_plan_values_for_group(group_df, selected_plans, canonical_dates, expected_agg_groups)
        kpi_record.update(plan_aggregates)

        if 'v_ps' in selected_plans and 'v_r' in kpi_record and 'v_ps' in kpi_record:
            diff_ps_r, pd_ps_r = compute_diff_and_percentage(kpi_record['v_r'], kpi_record['v_ps'])
            kpi_record['diff_ps_r'] = diff_ps_r
            kpi_record['pd_ps_r'] = pd_ps_r

        if 'v_st' in selected_plans and 'v_r' in kpi_record and 'v_st' in kpi_record:
            diff_st_r, pd_st_r = compute_diff_and_percentage(kpi_record['v_r'], kpi_record['v_st'])
            kpi_record['diff_st_r'] = diff_st_r
            kpi_record['pd_st_r'] = pd_st_r

        if 'v_pa' in selected_plans and 'v_r' in kpi_record and 'v_pa' in kpi_record:
            diff_pa_r, pd_pa_r = compute_diff_and_percentage(kpi_record['v_r'], kpi_record['v_pa'])
            kpi_record['diff_pa_r'] = diff_pa_r
            kpi_record['pd_pa_r'] = pd_pa_r
        
        format_values_dicts(kpi_record)
        grouped_result.append(kpi_record)

    return grouped_result

def get_dynamic_table_data(selected_kpi_ids: List[str], selected_aggregations: List[str], selected_plans: List[str], reference_date: str = None, start_date_td: Optional[str] = None, end_date_td: Optional[str] = None) -> List[Dict[str, Any]]:
    plans_for_query = ensure_plan_includes_vr(selected_plans)
    aggs_for_query = ensure_aggs_include_diario(list(selected_aggregations))

    query = build_query(selected_kpi_ids, plans_for_query, aggs_for_query, reference_date, start_date_td, end_date_td)

    try:
        df = fetch_dataframe_from_db(query)
    except Exception:
        return []

    if df is None or df.empty:
        return []

    return process_dataframe(df, plans_for_query, aggs_for_query)

@dynamic_table_bp.route('/dynamic-table')
@login_required
def dynamic_table_index():
    return render_template('dynamic_table/dynamic_table.html', message="dynamic tables")

@dynamic_table_bp.route('/dynamic-table/apply', methods=['POST'])
@login_required
def obtain_data_fabrica():
    if not request.is_json:
        return jsonify({"status": "error", "message": "Request must be JSON"}), 400

    payload = request.get_json()

    selected_kpis_data = payload.get('selected_kpis', [])
    selected_aggregations = payload.get('selected_aggregations', [])
    selected_plans = payload.get('selected_plans', [])
    reference_date = payload.get('start_date')
    start_date_td = payload.get('start_date')
    end_date_td = payload.get('end_date')



    kpi_ids = [kpi['id_kpi'] for kpi in selected_kpis_data]
    
    unidad_map = {
        kpi['id_kpi_visualizacion']: kpi.get('unidad_de_medida') 
        for kpi in selected_kpis_data
    }

    data_kpis = get_dynamic_table_data(kpi_ids, selected_aggregations, selected_plans, reference_date, start_date_td, end_date_td)

    for kpi_result in data_kpis:
        visual_id = kpi_result.get('id_kpi_visualizacion')
        if visual_id in unidad_map:
            kpi_result['unidad_de_medida'] = unidad_map[visual_id]

    if len(data_kpis) < len(selected_kpis_data):
        existing_visual_ids = {item['id_kpi_visualizacion'] for item in data_kpis}
        for kpi_data in selected_kpis_data:
            visual_id = kpi_data['id_kpi_visualizacion']
            if visual_id not in existing_visual_ids:
                data_kpis.append({
                    'id_kpi_visualizacion': visual_id,
                    'unidad_de_medida': kpi_data.get('unidad_de_medida'),
                    'not_found_message': f"KPI '{visual_id}' no encontrado en la base de datos."
                })
                
    return jsonify(data_kpis), 200

@dynamic_table_bp.route('/dynamic-table/download-excel', methods=['POST'])
@login_required
def download_excel():
    if not request.is_json:
        return jsonify({"status": "error", "message": "Request must be JSON"}), 400

    table_data = request.get_json()
    headers = table_data.get('headers', [])
    body = table_data.get('body', [])
    is_transposed = table_data.get('isTransposed', False)
    
    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet()

    header_format = workbook.add_format({
        'bold': True, 'align': 'center', 'valign': 'vcenter',
        'font_color': 'white', 'bg_color': '#21728F', 'border': 1,
    })
    body_format = workbook.add_format({
        'bold': True, 'align': 'center', 'valign': 'vcenter',
        'font_color': '#5E92AB', 'border': 1,
    })
    highlight_format = workbook.add_format({
        'bold': True, 'align': 'center', 'valign': 'vcenter',
        'font_color': '#5E92AB', 'border': 1, 'bg_color': '#F2F7F8',
    })

    green_rich_text_format = workbook.add_format({'font_color': 'green', 'bold': True})
    red_rich_text_format = workbook.add_format({'font_color': 'red', 'bold': True})
    
    green_cell_format = workbook.add_format({
        'bold': True, 'align': 'center', 'valign': 'vcenter',
        'font_color': 'green', 'border': 1,
    })
    red_cell_format = workbook.add_format({
        'bold': True, 'align': 'center', 'valign': 'vcenter',
        'font_color': 'red', 'border': 1,
    })
    highlight_green_cell_format = workbook.add_format({
        'bold': True, 'align': 'center', 'valign': 'vcenter',
        'font_color': 'green', 'border': 1, 'bg_color': '#F2F7F8',
    })
    highlight_red_cell_format = workbook.add_format({
        'bold': True, 'align': 'center', 'valign': 'vcenter',
        'font_color': 'red', 'border': 1, 'bg_color': '#F2F7F8',
    })
    
    wrap_header_format = workbook.add_format({
        'bold': True, 'align': 'center', 'valign': 'vcenter',
        'font_color': 'white', 'bg_color': '#21728F', 'border': 1,
        'text_wrap': True,
    })

    max_lengths = {}
    occupied_cells = set()
    
    def write_block(data, start_row, default_format, is_body_block=False):
        current_row = start_row
        for r_idx, row_data in enumerate(data):
            current_col = 0
            is_real_row = False
            if is_body_block and not is_transposed and len(row_data) > 1:
                if row_data[1].get('value') == 'Real':
                    is_real_row = True

            for c_idx, cell in enumerate(row_data):
                while (current_row, current_col) in occupied_cells:
                    current_col += 1
                
                value = cell.get('value')
                rowspan = cell.get('rowspan', 1)
                colspan = cell.get('colspan', 1)
                color = cell.get('color')
                
                base_cell_format = default_format

                if is_body_block and not is_transposed:
                    if is_real_row or cell.get('rowspan', 1) > 1:
                        if color == 'green':
                            base_cell_format = highlight_green_cell_format
                        elif color == 'red':
                            base_cell_format = highlight_red_cell_format
                        else:
                            base_cell_format = highlight_format
                    else:
                        if color == 'green':
                            base_cell_format = green_cell_format
                        elif color == 'red':
                            base_cell_format = red_cell_format
                        else:
                            base_cell_format = body_format
                
                elif is_body_block and is_transposed:
                    if color == 'green':
                        base_cell_format = green_cell_format
                    elif color == 'red':
                        base_cell_format = red_cell_format
                
                elif not is_body_block:
                    base_cell_format = header_format

                if is_transposed and not is_body_block and value == "Diferencia Mensual":
                    value = "Diferencia\nMensual"
                    base_cell_format = wrap_header_format

                longest_line = max(str(v_line) for v_line in str(value).split('\n'))
                effective_len = (len(longest_line) + 2) / colspan
                for i in range(colspan):
                    c = current_col + i
                    max_lengths[c] = max(max_lengths.get(c, 0), effective_len)

                if rowspan > 1 or colspan > 1:
                    worksheet.merge_range(
                        current_row, current_col, 
                        current_row + rowspan - 1, current_col + colspan - 1, 
                        value, base_cell_format
                    )
                else:
                    match = re.match(r"^(.*?)\s*\((.+?)\%\)$", str(value))
                    if match and color is None: 
                        try:
                            main_part = match.group(1).strip()
                            percent_val = float(match.group(2))
                            percent_part = f"({match.group(2)}%)"
                            color_format = green_rich_text_format if percent_val >= 0 else red_rich_text_format
                            worksheet.write_rich_string(
                                current_row, current_col, main_part + ' ',
                                color_format, percent_part, base_cell_format
                            )
                        except (ValueError, IndexError):
                             worksheet.write(current_row, current_col, value, base_cell_format)
                    else:
                        worksheet.write(current_row, current_col, value, base_cell_format)
                
                for r in range(rowspan):
                    for c in range(colspan):
                        occupied_cells.add((current_row + r, current_col + c))
                
                current_col += colspan
                
            current_row += 1
        return current_row

    last_header_row = write_block(headers, 0, header_format)
    write_block(body, last_header_row, body_format, is_body_block=True)

    if is_transposed:
        for col, width in max_lengths.items():
            worksheet.set_column(col, col, width)
    else:
        worksheet.set_column(0, 0, 30) 
        worksheet.set_column(1, 1, 18) 
        for col, width in max_lengths.items():
            if col > 1: 
                worksheet.set_column(col, col, width)

    workbook.close()
    output.seek(0)

    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name='tabla_dinamica.xlsx'
    )

@dynamic_table_bp.route('/dynamic-table/schedule', methods=['POST'])
@login_required
def schedule_dynamic_table():
    if not request.is_json:
        return jsonify({"status": "error", "message": "Request must be JSON"}), 400

    try:
        data = request.get_json()
        container = get_results_container()
        
        config_payload = data.get('configuration_payload', {})
        frontend_options = config_payload.get('options', {})

        vis_options = []
        if frontend_options.get('isTransposed'):
            vis_options.append('transposed')
        if frontend_options.get('hideDaily'):
            vis_options.append('ocultar_valores_diarios')
        if frontend_options.get('hideNetDiff'):
            vis_options.append('ocultar_diferencias_netas')
        if frontend_options.get('hidePercDiff'):
            vis_options.append('ocultar_diferencias_porcentuales')

        dias_pasado = data.get('dias_pasado', 0) # Necesario para results.py
        dias_futuro = data.get('dias_futuro', 0) # Necesario para results.py

        cosmos_document = {
            "id": str(uuid.uuid4()),
            "tipo": "Tabla Dinamica Programada",
            "fecha_creacion": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "user_id": current_user.id,
            "nombre_serie": data.get('nombreSerie'),
            "descripcion": data.get('descripcion', ''),
            "config": {
                "selected_kpis": config_payload.get('selected_kpis', []),
                "selected_aggregations": config_payload.get('selected_aggregations', []),
                "selected_plans": config_payload.get('selected_plans', ['v_r']),
                "visualization_options": vis_options,
                "tipo_actualizacion": data.get('tipoActualizacion'),
                "configuracion_horario": data.get('configuracion'), 
                "timeRange": config_payload.get('timeRange', {"value": "N/A", "label": "N/A", "fechaInicio": None, "fechaFin": None}),
                "dias_pasado": dias_pasado,
                "dias_futuro": dias_futuro,


            }
        }
        container.upsert_item(cosmos_document)


        return jsonify({"status": "success", "message": "Programación guardada exitosamente", "id": cosmos_document["id"]}), 200

    except Exception as e:
        print(f"Error saving schedule: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500
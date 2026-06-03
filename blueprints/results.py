from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from app.utils.cosmos_helpers import get_results_container
from datetime import datetime, time, timedelta
from dateutil.relativedelta import relativedelta
import pytz

results_bp = Blueprint('results', __name__)

LOCAL_TIMEZONE = pytz.timezone("America/Santiago")
UTC = pytz.utc

def _calculate_diario_dates(config, now_utc):
    config_schedule = config.get('configuracion_horario')
    dias_pasado = config.get('dias_pasado')
    dias_futuro = config.get('dias_futuro')

    if not config_schedule or dias_pasado is None or dias_futuro is None:
        return 'N/A', 'N/A'
    
    try:
        update_time_local = time(int(config_schedule.get('hora', 0)), int(config_schedule.get('minuto', 0)))
        
        now_local = now_utc.astimezone(LOCAL_TIMEZONE)
        
        reference_date_local = now_local.date()
        
        if now_local.time() < update_time_local:
            reference_date_local = now_local.date() - timedelta(days=1)
        
        fecha_inicio = reference_date_local - timedelta(days=int(dias_pasado))
        fecha_fin = reference_date_local + timedelta(days=int(dias_futuro))
        
        return fecha_inicio.strftime('%Y-%m-%d'), fecha_fin.strftime('%Y-%m-%d')
    
    except (ValueError, TypeError) as e:
        return 'N/A', 'N/A'

def _calculate_semanal_dates(config, now_utc):
    config_schedule = config.get('configuracion_horario')
    dias_pasado = config.get('dias_pasado')
    dias_futuro = config.get('dias_futuro')

    if not config_schedule or dias_pasado is None or dias_futuro is None:
        return 'N/A', 'N/A'
    
    try:
        dia_semana_config = int(config_schedule.get('dia'))
        if dia_semana_config == 0:
            dia_semana_config = 7 
        update_time_local = time(int(config_schedule.get('hora', 0)), int(config_schedule.get('minuto', 0)))

        now_local = now_utc.astimezone(LOCAL_TIMEZONE)
        now_local_date = now_local.date()
        now_local_weekday = now_local.isoweekday()

        days_diff = now_local_weekday - dia_semana_config
        this_week_update_date = now_local_date - timedelta(days=days_diff)
        
        this_week_update_datetime = LOCAL_TIMEZONE.localize(
            datetime.combine(this_week_update_date, update_time_local)
        )

        if now_local >= this_week_update_datetime:
            reference_date_local = this_week_update_date
        else:
            reference_date_local = this_week_update_date - timedelta(days=7)

        fecha_inicio = reference_date_local - timedelta(days=int(dias_pasado))
        fecha_fin = reference_date_local + timedelta(days=int(dias_futuro))
        
        return fecha_inicio.strftime('%Y-%m-%d'), fecha_fin.strftime('%Y-%m-%d')
    
    except (ValueError, TypeError) as e:
        return 'N/A', 'N/A'

def _calculate_mensual_dates(config, now_utc):
    config_schedule = config.get('configuracion_horario')
    dias_pasado = config.get('dias_pasado')
    dias_futuro = config.get('dias_futuro')

    if not config_schedule or dias_pasado is None or dias_futuro is None:
        return 'N/A', 'N/A'

    try:
        dia_config = int(config_schedule.get('dia'))
        update_time_local = time(int(config_schedule.get('hora', 0)), int(config_schedule.get('minuto', 0)))

        now_local = now_utc.astimezone(LOCAL_TIMEZONE)
        
        this_month_dt_base = now_local.replace(day=1)
        if dia_config == -1:
            this_month_update_date = (this_month_dt_base + relativedelta(months=1) - timedelta(days=1)).date()
        else:
            this_month_update_date = this_month_dt_base.replace(day=dia_config).date()
        
        this_month_update_dt_aware = LOCAL_TIMEZONE.localize(
            datetime.combine(this_month_update_date, update_time_local)
        )

        last_month_dt_base = (now_local.replace(day=1) - relativedelta(months=1))
        if dia_config == -1:
            last_month_update_date = (last_month_dt_base.replace(day=1) + relativedelta(months=1) - timedelta(days=1)).date()
        else:
            last_month_update_date = last_month_dt_base.replace(day=dia_config).date()

        if now_local >= this_month_update_dt_aware:
            reference_date_local = this_month_update_date
        else:
            reference_date_local = last_month_update_date
        
        fecha_inicio = reference_date_local - timedelta(days=int(dias_pasado))
        fecha_fin = reference_date_local + timedelta(days=int(dias_futuro))

        return fecha_inicio.strftime('%Y-%m-%d'), fecha_fin.strftime('%Y-%m-%d')

    except (ValueError, TypeError) as e:
        return 'N/A', 'N/A'


def ajustar_fechas_moviles(fecha_inicio_str=None, fecha_fin_str=None, periodicidad='diario'):

    formato = "%Y-%m-%d"
    hoy = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)


    if not fecha_inicio_str or not fecha_fin_str:
        if periodicidad == 'mensual':

            inicio = hoy - relativedelta(months=1)
        else:

            inicio = hoy - timedelta(days=7)
        return inicio.strftime(formato), hoy.strftime(formato)


    try:
        f_inicio = datetime.strptime(fecha_inicio_str, formato)
        f_fin = datetime.strptime(fecha_fin_str, formato)
    except ValueError:

        return (hoy - timedelta(days=7)).strftime(formato), hoy.strftime(formato)


    diferencia = relativedelta(f_fin, f_inicio)
    

    ajustar = False
    
    if periodicidad == 'diario':

        if (hoy - f_fin).days >= 1:
            ajustar = True
            
    elif periodicidad == 'semanal':

        if (hoy - f_fin).days >= 7:
            ajustar = True
            
    elif periodicidad == 'mensual':

        diff_hoy = relativedelta(hoy, f_fin)
        if diff_hoy.months >= 1 or diff_hoy.years >= 1:
            ajustar = True


    if ajustar:
        nueva_f_fin = hoy

        nueva_f_inicio = nueva_f_fin - diferencia
        return nueva_f_inicio.strftime(formato), nueva_f_fin.strftime(formato)


    return fecha_inicio_str, fecha_fin_str



DATE_CALCULATION_STRATEGIES = {
    'diario': _calculate_diario_dates,
    'semanal': _calculate_semanal_dates,
    'mensual': _calculate_mensual_dates,
}

@results_bp.route('/analysis/results', methods=['GET'])
@login_required
def results_index():
    user_id = current_user.id
    container = get_results_container()
    query = f"SELECT * FROM c WHERE c.user_id = '{user_id}'"
    items = list(container.query_items(query=query, enable_cross_partition_query=True))
    now_utc = datetime.now(UTC)

    for item in items:
        config = item.get('config', {})
        update_type = config.get('tipo_actualizacion')
        vis_type = item.get('tipo')
        should_update_db = False
        inicio, fin = None, None

        date_calculator = DATE_CALCULATION_STRATEGIES.get(update_type)

        if vis_type != "Tabla Dinamica Programada":

            if date_calculator:
                inicio, fin = date_calculator(config, now_utc)

        else:

            f_inicio = config.get('timeRange', {}).get('fechaInicio')
            f_fin = config.get('timeRange', {}).get('fechaFin')
            inicio,fin = ajustar_fechas_moviles(f_inicio, f_fin, update_type)

        if 'timeRange' not in config:
            config['timeRange'] = {"value": "Calculated", "label": "Calculated", "fechaInicio": None, "fechaFin": None}

        if inicio and fin and (config.get('timeRange', {}).get('fechaInicio') != inicio or config.get('timeRange', {}).get('fechaFin') != fin):
            config['timeRange']['fechaInicio'], config['timeRange']['fechaFin'] = inicio, fin
            should_update_db = True
        elif inicio and fin:
            config['timeRange']['fechaInicio'], config['timeRange']['fechaFin'] = inicio, fin


        if should_update_db:
            try:
                container.upsert_item(body=item)
            except Exception as e:
                pass

    return render_template('results/results.html', message="results", items=items)
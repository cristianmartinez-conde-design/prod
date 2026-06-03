from datetime import datetime, date,timedelta, timezone
import pytz
from calendar import monthrange

def relative_date(date,days):
    # Fecha Relativa en i dias
    fecha_nueva = date + timedelta(days=days)
    return fecha_nueva

def get_today():
    #Fecha de Hoy
    return datetime.now()

def get_yesterday(as_timestamp=False):
    # Fecha ayer
    today = get_today()
    if as_timestamp:
        return to_timestamp(today - timedelta(days=1))
    else:
        return today - timedelta(days=1)

def get_weekdays():
    # Lista de dias de la semana
    fecha_hoy = get_today()
    return [fecha_hoy - timedelta(days=i) for i in range(7)]

def convertir_numero(numero):
    if 1 <= numero <= 9:
        # Para números del 1 al 9, agregamos manualmente un cero delante
        return '0' + str(numero)
    else:
        # Para el resto de los números, los dejamos como están
        return str(numero)

def get_dd_mmm(date,first_day=False):
    # Formatear fecha DD-MMM
    months = ('Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic')
    if first_day:
        day_number = '01'
    else:
        day_number = convertir_numero(date.day)
    month = months[date.month - 1]
    time_now = "{}-{}".format(day_number, month)
    return time_now

def get_dd_mm(date,first_day=False):
    # Formatear fecha DD-MMM
    months = ('01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12')
    if first_day:
        day_number = '01'
    else:
        day_number = convertir_numero(date.day)
    month = months[date.month - 1]
    time_now = "{}/{}".format(day_number, month)
    return time_now

def get_dd_mm_yyyy(date):   
    time_now = "{}-{}-{}".format(convertir_numero(date.day), convertir_numero(date.month),date.year)
    return time_now

def get_last_monday(fecha=None):
    if fecha is None:
        fecha = datetime.now()
    
    dia_semana = fecha.weekday()
    # Calcular el lunes de esta semana
    lunes_de_esta_semana = fecha - timedelta(days=dia_semana)
    
    return lunes_de_esta_semana

def get_last_day_of_month(date=None):
    """Returns the last day of the current month or the month of the given date"""
    if date is None:
        date = datetime.now()
    
    if date.month == 12:
        next_month = datetime(date.year + 1, 1, 1)
    else:
        next_month = datetime(date.year, date.month + 1, 1)
    
    return next_month - timedelta(days=1)

def get_week_month_info():
    fecha = date.today() - timedelta(days=1)
    dias_semana = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", 
             "Septiembre", "Octubre", "Noviembre", "Diciembre"]
    
    dia_semana = fecha.weekday()
    
    if dia_semana <= 1:  # Monday or Tuesday
        inicio_semana = fecha - timedelta(days=dia_semana)  # Go back to current/previous Monday
        fin_semana = inicio_semana + timedelta(days=6)  # Go to Sunday
    else:
        inicio_semana = fecha - timedelta(days=dia_semana)  # Go back to Monday
        fin_semana = fecha
    
    inicio_semana_str = f"{dias_semana[inicio_semana.weekday()]} {inicio_semana.day}"
    fin_semana_str = f"{dias_semana[fin_semana.weekday()]} {fin_semana.day}"
    hoy_str = f"{dias_semana[fecha.weekday()]} {fecha.day}"
    

    return [
        inicio_semana_str,
        fin_semana_str,
        hoy_str, 
        meses[fecha.month - 1],
        fecha.year
    ]

def obtener_inicio_y_fin_semana():
    """
    Obtiene las etiquetas para los períodos WTD, MTD y YTD.
    Corrige el cálculo para evitar valores incorrectos.
    """
    fecha = date.today()  
    dias_semana = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    
    dia_semana = fecha.weekday()
    
    # Cálculo del período WTD (Week To Date)
    if dia_semana <= 1:  # Lunes o Martes
        inicio_semana = fecha - timedelta(days=7)  # Semana anterior
        fin_semana = fecha - timedelta(days=1)
    else:
        inicio_semana = fecha - timedelta(days=dia_semana)  # Inicio de la semana actual
        fin_semana = fecha - timedelta(days=1)  # Ayer
    
    inicio_semana_str = f"{inicio_semana.day}"
    fin_semana_str = f"{fin_semana.day}"
    
    # Nombres de meses en español
    meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", 
             "Septiembre", "Octubre", "Noviembre", "Diciembre"]
    
    mes_actual = meses[fecha.month - 1][:3]
    mes_inicio = meses[0][:3]  # Enero
    
    # Día actual para MTD y YTD
    dia_actual = fecha.day - 1  # Ayer
    if dia_actual == 0:  # Si es el primer día del mes, usar el último día del mes anterior
        if fecha.month == 1:  # Enero
            ultimo_mes = 12  # Diciembre
            ano = fecha.year - 1
        else:
            ultimo_mes = fecha.month - 1
            ano = fecha.year
        
        # Obtener el último día del mes anterior
        ultimo_dia_mes_anterior = (date(ano, ultimo_mes + 1, 1) - timedelta(days=1)).day
        dia_actual = ultimo_dia_mes_anterior
        mes_actual = meses[ultimo_mes - 1][:3]
    
    # Formatear los períodos
    wtd_periodo = f"WTD del {inicio_semana_str}-{mes_actual} al {fin_semana_str}-{mes_actual}"
    mtd_periodo = f"MTD del 1-{mes_actual} al {dia_actual}-{mes_actual}"
    mtd_periodo_1 = f"MTD del 1-{mes_actual} al {dia_actual}-{mes_actual}"
    ytd_periodo = f"YTD del 1-{mes_inicio} hasta {dia_actual}-{mes_actual}"
    ytd_periodo_1 = f"YTD del 1-{mes_inicio} hasta {dia_actual}-{mes_actual}"
    
    return [wtd_periodo, mtd_periodo, mtd_periodo_1, ytd_periodo, ytd_periodo_1]

def to_timestamp(date_obj):
    if isinstance(date_obj, date) and not isinstance(date_obj, datetime):
        # Convert date to datetime at midnight
        date_obj = datetime.combine(date_obj, datetime.min.time())
    
    # Ensure the datetime is timezone-aware (UTC) and time is set to midnight
    if date_obj.tzinfo is None:
        date_obj = datetime.combine(date_obj.date(), datetime.min.time()).replace(tzinfo=timezone.utc)
    else:
        date_obj = datetime.combine(date_obj.date(), datetime.min.time()).replace(tzinfo=timezone.utc)
    
    # Return ISO 8601 formatted string with all time components as zeros
    return f"{date_obj.date()}T00:00:00.000+00:00"

def getWeekForWeeklyReport():
    # Get the day of the week (0 = Monday, 6 = Sunday)
    date = datetime.now()
    day_of_week = date.weekday()
    
    if day_of_week == 3:  # Thursday
        if date.hour > 12:  # After noon
            # Return last Friday to today
            start_date = date - timedelta(days=6)  # Go back to Friday
            end_date = date
        else:  # Before noon
            # Return Friday to Thursday of last week
            end_date = date - timedelta(days=7)  # Go back to last Thursday
            start_date = end_date - timedelta(days=6)  # Go back to previous Friday
    else:
        # For any other day, return previous Friday to previous Thursday
        days_since_thursday = (day_of_week + 4) % 7  # Days since last Thursday
        end_date = date - timedelta(days=days_since_thursday)  # Last Thursday
        start_date = end_date - timedelta(days=6)  # Last Friday

    return start_date, end_date


def get_home_relative_date(as_timestamp=False):
    # Zona horaria de Chile (considera cambios de horario)
    tz_chile = pytz.timezone("America/Santiago")
    now_chile = datetime.now(tz_chile)

    # Punto de corte: hoy a las 10:30 AM en Chile
    cutoff = now_chile.replace(hour=11, minute=30, second=0, microsecond=0)

    if now_chile >= cutoff:
        target_date = now_chile.date() - timedelta(days=1)  # ayer
    else:
        target_date = now_chile.date() - timedelta(days=2)  # anteayer

    if as_timestamp:
        return int(datetime.combine(target_date, datetime.min.time()).timestamp())
    else:
        return target_date

def get_end_of_month(as_timestamp=False):
    """
    Devuelve la fecha del último día del mes correspondiente al 'target_date'
    calculado por la lógica de get_home_relative_date.
    """
    base_date = get_home_relative_date(as_timestamp=False)
    _, last_day = monthrange(base_date.year, base_date.month)
    end_of_month = base_date.replace(day=last_day)

    if as_timestamp:
        return int(datetime.combine(end_of_month, datetime.min.time()).timestamp())
    else:
        return end_of_month


def get_end_of_year(as_timestamp=False):
    """
    Devuelve la fecha del último día del año correspondiente al 'target_date'
    calculado por la lógica de get_home_relative_date.
    """
    base_date = get_home_relative_date(as_timestamp=False)
    end_of_year = base_date.replace(month=12, day=31)

    if as_timestamp:
        return int(datetime.combine(end_of_year, datetime.min.time()).timestamp())
    else:
        return end_of_year
    
def get_start_of_year(as_timestamp: bool = False):
    """
    Devuelve la fecha del primer día del año correspondiente al 'target_date'
    calculado por la lógica de get_home_relative_date.
    """
    base_date = get_home_relative_date(as_timestamp=False)

    # Por si get_home_relative_date devolviera un datetime
    if isinstance(base_date, datetime):
        base_date = base_date.date()

    start_of_year = base_date.replace(month=1, day=1)

    if as_timestamp:
        return int(datetime.combine(start_of_year, datetime.min.time()).timestamp())
    else:
        return start_of_year
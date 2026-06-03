from flask import Blueprint
from datetime import datetime
from dateutil.relativedelta import relativedelta

template_filters = Blueprint('filters', __name__)

@template_filters.app_template_filter('datetime')
def format_datetime(value):
    if not value:
        return ''
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        except ValueError:
            return value
    return value.strftime('%d/%m/%Y %H:%M')

@template_filters.app_template_filter('timeago')
def timeago(value):
    if value is None:
        return "No date provided"
    
    now = datetime.utcnow()
    try:
        if isinstance(value, str):
            try:
                # Try parsing the date in the format "dd-mm-yyyy HH:MM:SS"
                value = datetime.strptime(value, '%d-%m-%Y %H:%M:%S')
            except ValueError:
                # Fallback to ISO format if the above fails
                value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        elif isinstance(value, datetime):
            value = value
        else:
            return f"Invalid date format: {type(value)}"
        
        diff = relativedelta(now, value)
        if diff.days == 0:
            if diff.hours == 0:
                if diff.minutes == 0:
                    return "Hace un momento"
                return f"Hace {diff.minutes} minutos"
            return f"Hace {diff.hours} horas"
        elif diff.days == 1:
            return "Hace 1 día"
        elif diff.days < 7:
            return f"Hace {diff.days} días"
        elif diff.days >= 7:
            return f"Hace {diff.days} días"
        else:
            return value.strftime("%d-%m-%Y")
    except Exception as e:
        print(f"DEBUG - Exception in timeago: {str(e)}")  # Debug line
        return f"Error: {str(e)}" 
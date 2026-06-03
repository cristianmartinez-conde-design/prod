from datetime import datetime
import re
import logging

class DateFormatter:
    """Utilidad para formatear fechas desde diferentes formatos de entrada"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def format_to_databricks(self, date_input):
        """
        Convierte diferentes formatos de fecha al formato requerido por Databricks
        Formatos soportados:
        - YYYY-MM-DD
        - DD/MM/YYYY
        - DD-MM-YYYY
        - YYYY/MM/DD
        - YYYY-MM-DD HH:MM:SS (formato completo de Databricks)
        - datetime objects
        """
        if not date_input:
            return None
            
        try:
            # Si ya es un objeto datetime
            if isinstance(date_input, datetime):
                return date_input.strftime('%Y-%m-%d %H:%M:%S')
            
            # Si es string, limpiar espacios
            date_str = str(date_input).strip()
            
            # Si ya tiene formato completo con hora (HH:MM:SS), devolverlo
            if re.match(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}', date_str):
                return date_str
            
            # Si tiene formato con solo fecha y hora sin segundos (HH:MM), agregar segundos
            if re.match(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}$', date_str):
                return f"{date_str}:00"
            
            # Patrones de fecha soportados (solo fecha, sin hora)
            patterns = [
                # YYYY-MM-DD
                (r'^(\d{4})-(\d{1,2})-(\d{1,2})$', '%Y-%m-%d'),
                # DD/MM/YYYY
                (r'^(\d{1,2})/(\d{1,2})/(\d{4})$', '%d/%m/%Y'),
                # DD-MM-YYYY
                (r'^(\d{1,2})-(\d{1,2})-(\d{4})$', '%d-%m-%Y'),
                # YYYY/MM/DD
                (r'^(\d{4})/(\d{1,2})/(\d{1,2})$', '%Y/%m/%d'),
            ]
            
            for pattern, format_str in patterns:
                if re.match(pattern, date_str):
                    try:
                        parsed_date = datetime.strptime(date_str, format_str)
                        return parsed_date.strftime('%Y-%m-%d 00:00:00')
                    except ValueError:
                        continue
            
            # Si no coincide con ningún patrón, intentar parsing automático
            try:
                # Intentar con diferentes separadores
                date_clean = date_str.replace('/', '-')
                parsed_date = datetime.fromisoformat(date_clean)
                return parsed_date.strftime('%Y-%m-%d %H:%M:%S')
            except:
                pass
            
            # Último intento: parsing con strptime para formatos comunes
            common_formats = [
                '%Y-%m-%d %H:%M:%S',
                '%Y-%m-%d %H:%M',
                '%Y-%m-%d',
                '%d/%m/%Y %H:%M:%S',
                '%d/%m/%Y %H:%M',
                '%d/%m/%Y',
                '%d-%m-%Y %H:%M:%S',
                '%d-%m-%Y %H:%M',
                '%d-%m-%Y'
            ]
            
            for fmt in common_formats:
                try:
                    parsed_date = datetime.strptime(date_str, fmt)
                    return parsed_date.strftime('%Y-%m-%d %H:%M:%S')
                except ValueError:
                    continue
            
            self.logger.warning(f"No se pudo parsear la fecha: {date_input}")
            return None
            
        except Exception as e:
            self.logger.error(f"Error formateando fecha {date_input}: {str(e)}")
            return None
    
    def validate_date_range(self, start_date, end_date):
        """Valida que el rango de fechas sea válido"""
        try:
            start_formatted = self.format_to_databricks(start_date)
            end_formatted = self.format_to_databricks(end_date)
            
            if not start_formatted or not end_formatted:
                return False, "Formato de fecha inválido"
            
            start_dt = datetime.strptime(start_formatted, '%Y-%m-%d %H:%M:%S')
            end_dt = datetime.strptime(end_formatted, '%Y-%m-%d %H:%M:%S')
            
            if start_dt > end_dt:
                return False, "La fecha de inicio debe ser menor que la fecha de fin"
            
            return True, None
            
        except Exception as e:
            return False, f"Error validando fechas: {str(e)}"
    
    def is_databricks_format(self, date_str):
        """Verifica si una fecha ya está en formato de Databricks"""
        if not date_str:
            return False
        
        # Formato completo: YYYY-MM-DD HH:MM:SS
        if re.match(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$', str(date_str)):
            return True
        
        return False 
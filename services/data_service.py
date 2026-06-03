from flask import current_app
import logging
from datetime import datetime, timedelta
from ..databricks.services.load_data_service import LoadDataService

logger = logging.getLogger(__name__)

class DataService:
    def __init__(self):
        """Inicializa el servicio de datos"""
        self.load_data_service = LoadDataService()

    def get_kpi_data(self, kpi_id, fecha_inicio, fecha_fin):
        """Obtiene los datos de un KPI para un periodo específico"""
        try:
            # Convertir fechas a datetime si son strings
            if isinstance(fecha_inicio, str):
                fecha_inicio = datetime.fromisoformat(fecha_inicio.replace('Z', '+00:00'))
            if isinstance(fecha_fin, str):
                fecha_fin = datetime.fromisoformat(fecha_fin.replace('Z', '+00:00'))

            # Obtener datos del servicio de carga
            data = self.load_data_service.get_kpi_data(
                kpi_id=kpi_id,
                start_date=fecha_inicio,
                end_date=fecha_fin
            )

            # Procesar y formatear los datos
            formatted_data = []
            for item in data:
                formatted_data.append({
                    'fecha': item.get('fecha', '').isoformat(),
                    'valor': float(item.get('valor', 0)),
                    'unidad': item.get('unidad', ''),
                    'tipo': item.get('tipo', 'real')
                })

            return formatted_data

        except Exception as e:
            logger.error(f'Error al obtener datos del KPI {kpi_id}: {str(e)}')
            raise

    def get_kpi_limits(self, kpi_id):
        """Obtiene los límites configurados para un KPI"""
        try:
            # TODO: Implementar obtención de límites desde la base de datos
            # Por ahora retornamos valores por defecto
            return {
                'ucl': None,  # Upper Control Limit
                'lcl': None,  # Lower Control Limit
                'usl': None,  # Upper Specification Limit
                'lsl': None   # Lower Specification Limit
            }

        except Exception as e:
            logger.error(f'Error al obtener límites del KPI {kpi_id}: {str(e)}')
            raise

    def get_kpi_trends(self, kpi_id, fecha_inicio, fecha_fin, window_sizes=None):
        """Obtiene las tendencias calculadas para un KPI"""
        try:
            # Obtener datos base
            data = self.get_kpi_data(kpi_id, fecha_inicio, fecha_fin)
            
            if not data:
                return None

            # Ventanas por defecto si no se especifican
            if not window_sizes:
                window_sizes = {
                    'short': 7,   # 7 días
                    'medium': 30,  # 30 días
                    'long': 90    # 90 días
                }

            trends = {}
            values = [item['valor'] for item in data]

            # Calcular tendencias para cada ventana
            for trend_type, window in window_sizes.items():
                window_size = min(window, len(values))
                trend = []
                
                for i in range(len(values)):
                    start_idx = max(0, i - window_size + 1)
                    window_values = values[start_idx:i + 1]
                    trend.append(sum(window_values) / len(window_values))
                
                trends[trend_type] = trend

            return trends

        except Exception as e:
            logger.error(f'Error al obtener tendencias del KPI {kpi_id}: {str(e)}')
            raise 
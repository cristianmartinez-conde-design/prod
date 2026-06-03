from app.databricks.services.time_series_service import TimeSeriesService
from datetime import datetime, timedelta
import logging

class AutoChartService:
    def __init__(self):
        self.time_series_service = TimeSeriesService()
        self.logger = logging.getLogger(__name__)

    def generate_kpi_charts(self, kpi_config):
        """
        Genera los gráficos para un KPI específico
        
        Args:
            kpi_config (dict): {
                'kpi_id': str,           # Ejemplo: 'Transportado_STC'
                'period_days': int,       # Ejemplo: 7
                'charts': list[str],      # Ejemplo: ['overview', 'distribution', 'boxplot']
                'process': str,           # Opcional
                'subprocess': str         # Opcional
            }
        """
        try:
            # Calcular fechas
            end_date = datetime.now()
            start_date = end_date - timedelta(days=kpi_config['period_days'])

            self.logger.info(f"Generando gráficos para KPI {kpi_config['kpi_id']} "
                           f"desde {start_date.date()} hasta {end_date.date()}")

            # Obtener datos usando el servicio existente
            data = self.time_series_service.get_time_series_data(
                selected_ids_kpi=[kpi_config['kpi_id']],
                selected_kpi_names=[kpi_config['kpi_id']],
                selected_proceso=kpi_config.get('process', ''),
                selected_sub_proceso=kpi_config.get('subprocess', ''),
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d'),
                period_group='diario'
            )

            # Validar que tenemos datos
            if not data or 'periodoA' not in data:
                raise ValueError(f"No se encontraron datos para el KPI {kpi_config['kpi_id']}")

            # Generar los gráficos solicitados
            charts = {}
            for chart_type in kpi_config['charts']:
                chart_data = self._generate_chart(chart_type, data, kpi_config['kpi_id'])
                if chart_data:
                    charts[chart_type] = chart_data

            return charts

        except Exception as e:
            self.logger.error(f"Error generando gráficos para KPI {kpi_config['kpi_id']}: {str(e)}")
            raise

    def _generate_chart(self, chart_type, data, kpi_id):
        """
        Genera un gráfico específico basado en el tipo y los datos
        """
        try:
            if chart_type == 'overview':
                return {
                    'type': 'overview',
                    'data': data['periodoA'],
                    'config': {
                        'title': f'Vista General - {kpi_id}',
                        'xAxis': {'title': 'Fecha'},
                        'yAxis': {'title': 'Valor'}
                    }
                }
            elif chart_type == 'distribution':
                return {
                    'type': 'distribution',
                    'data': data['normalized_period'],
                    'config': {
                        'title': f'Distribución - {kpi_id}',
                        'xAxis': {'title': 'Valores'},
                        'yAxis': {'title': 'Frecuencia'}
                    }
                }
            elif chart_type == 'boxplot':
                return {
                    'type': 'boxplot',
                    'data': data['normalized_period'],
                    'config': {
                        'title': f'Box Plot - {kpi_id}',
                        'xAxis': {'title': ''},
                        'yAxis': {'title': 'Valores'}
                    }
                }
            else:
                self.logger.warning(f"Tipo de gráfico no soportado: {chart_type}")
                return None

        except Exception as e:
            self.logger.error(f"Error generando gráfico {chart_type}: {str(e)}")
            return None

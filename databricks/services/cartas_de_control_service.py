from app.databricks.repositories.cartas_de_control_repository import CartasDeControlRepository
from app.utils.date_utils import get_today
import logging
import traceback
import pandas as pd
from datetime import datetime
from scipy.stats import gaussian_kde
import numpy as np

class CartasDeControlService:
    def __init__(self):
        self.repository = CartasDeControlRepository()
        self.logger = logging.getLogger(__name__)

    def get_data_cartas_control(self, selected_id_kpi=None, selected_proceso=None, 
                              selected_sub_proceso=None, selected_item=None, 
                              selected_sub_item=None, start_date=None, end_date=None,
                              start_date_b=None, end_date_b=None):
        try:
            # Validar parámetros obligatorios
            if not all([selected_id_kpi, start_date, end_date]):
                raise ValueError("Faltan parámetros obligatorios: KPI y fechas son requeridos")
            
            # Formatear fechas al formato requerido
            start_date = f"{start_date} 00:00:00"
            end_date = f"{end_date} 00:00:00"
            
            self.logger.info(f"""
            Consultando datos con parámetros:
            - KPI: {selected_id_kpi}
            - Proceso: {selected_proceso}
            - Sub Proceso: {selected_sub_proceso}
            - Item: {selected_item}
            - Sub Item: {selected_sub_item}
            - Fecha Inicio A: {start_date}
            - Fecha Fin A: {end_date}
            - Fecha Inicio B: {start_date_b}
            - Fecha Fin B: {end_date_b}
            """)

            # Obtener datos del periodo A
            df_a = self.repository.fetch_data_df(
                selected_id_kpi, selected_proceso, selected_sub_proceso,
                selected_item, selected_sub_item, start_date, end_date
            )

            if df_a.empty:
                return self._empty_response()

            # Asegurar que tenemos todas las fechas hasta el final del periodo
            fecha_inicio = pd.to_datetime(start_date)
            fecha_fin = pd.to_datetime(end_date)
            fechas_completas = pd.date_range(start=fecha_inicio, end=fecha_fin, freq='D')

            # Procesar periodo A
            datasets_completos = []
            
            for tipo_dato in df_a['tipo_dato'].unique():
                df_tipo = df_a[df_a['tipo_dato'] == tipo_dato].groupby('fecha').first().reset_index()
                df_tipo['fecha'] = pd.to_datetime(df_tipo['fecha'])
                df_tipo = df_tipo.set_index('fecha')
                
                # Eliminar el forward fill y simplemente usar los datos existentes
                df_completo = pd.DataFrame({
                    'fecha': df_tipo.index,
                    'valor': df_tipo['valor'],
                    'tipo_dato': tipo_dato,
                    'unidad': df_tipo['unidad']
                })
                
                datasets_completos.append(df_completo)
            
            df_final_a = pd.concat(datasets_completos, ignore_index=True)

            # Procesar periodo B si existe
            df_final_b = None
            if start_date_b and end_date_b:
                start_date_b = f"{start_date_b} 00:00:00"
                end_date_b = f"{end_date_b} 00:00:00"
                df_b = self.repository.fetch_data_df(
                    selected_id_kpi, selected_proceso, selected_sub_proceso,
                    selected_item, selected_sub_item, start_date_b, end_date_b
                )
                
                if not df_b.empty:
                    # Procesar periodo B de la misma manera que el A
                    datasets_completos_b = []
                    
                    for tipo_dato in df_b['tipo_dato'].unique():
                        df_tipo = df_b[df_b['tipo_dato'] == tipo_dato].groupby('fecha').first().reset_index()
                        df_tipo['fecha'] = pd.to_datetime(df_tipo['fecha'])
                        df_tipo = df_tipo.set_index('fecha')
                        
                        # Usar solo los datos existentes sin forward fill
                        df_completo = pd.DataFrame({
                            'fecha': df_tipo.index,
                            'valor': df_tipo['valor'],
                            'tipo_dato': tipo_dato,
                            'unidad': df_tipo['unidad']
                        })
                        
                        datasets_completos_b.append(df_completo)
                    
                    df_final_b = pd.concat(datasets_completos_b, ignore_index=True)

            def prepare_period_data(period_df):
                if period_df is None or period_df.empty:
                    return None

                period_df['fecha'] = pd.to_datetime(period_df['fecha'])
                period_df = period_df.sort_values('fecha')
                
                # Filtrar valores nulos y NaN
                period_df = period_df.dropna(subset=['valor'])
                
                # Convertir NaN y valores especiales a None
                period_df['valor'] = period_df['valor'].replace({
                    'NaN': None, 
                    'nan': None, 
                    float('nan'): None,
                    float('inf'): None,
                    float('-inf'): None
                })
                
                all_dates = period_df['fecha'].unique()
                today = pd.Timestamp.today()

                datasets = []
                for tipo_dato in ['Real', 'St', 'Ps']:
                    data_tipo = period_df[period_df['tipo_dato'] == tipo_dato]
                    
                    if not data_tipo.empty:
                        # Filtrar solo valores válidos
                        data_tipo = data_tipo[data_tipo['valor'].notna()]
                        fechas_disponibles = data_tipo['fecha'].tolist()
                        valores = [
                            float(val) if pd.notna(val) and val is not None else None 
                            for val in data_tipo['valor'].tolist()
                        ]

                        if fechas_disponibles and valores:  # Solo agregar si hay datos válidos
                            datasets.append({
                                'label': self._get_series_name(tipo_dato),
                                'data': valores,
                                'dates': [d.strftime('%Y-%m-%d') for d in fechas_disponibles],
                                'borderColor': self._get_color(tipo_dato),
                                'borderWidth': 2 if tipo_dato == 'Real' else 1,
                                'borderDash': [] if tipo_dato == 'Real' else [5, 5],
                                'fill': False
                            })

                if not datasets:  # Si no hay datasets válidos después del filtrado
                    return None

                # Usar todas las fechas disponibles para el eje X
                all_dates_sorted = sorted(list(set([
                    date for dataset in datasets 
                    for date in dataset['dates']
                ])))

                # Ajustar los datasets para alinear con todas las fechas
                for dataset in datasets:
                    aligned_data = []
                    dates = dataset.pop('dates')
                    date_to_value = dict(zip(dates, dataset['data']))
                    
                    for date in all_dates_sorted:
                        value = date_to_value.get(date)
                        # Solo incluir valores válidos
                        aligned_data.append(
                            float(value) if value is not None and pd.notna(value) else None
                        )
                    dataset['data'] = aligned_data

                return {
                    'labels': all_dates_sorted,
                    'datasets': datasets,
                    'unidad': period_df['unidad'].iloc[0]
                }

            # Preparar datos para ambos períodos
            response_data = {
                'periodoA': prepare_period_data(df_final_a),
                'periodoB': prepare_period_data(df_final_b) if df_final_b is not None else None
            }

            return response_data

        except Exception as e:
            self.logger.error(f"Error en get_data_cartas_control: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

    def _get_color(self, id_visualizacion):
        """Asigna colores según el tipo de serie"""
        colors = {
            'real': '#4f46e5',  # azul
            'st': '#10b981',    # verde
            'ps': '#f59e0b'     # naranja
        }
        
        for key in colors:
            if key in id_visualizacion.lower():
                return colors[key]
        return '#6b7280'  # gris por defecto

    def _get_series_name(self, tipo_dato):
        """Mejora los nombres de las series para mejor comprensión"""
        nombres = {
            'Real': 'Valor Real',
            'St': 'Plan Mensual',
            'Ps': 'Plan Semanal'
        }
        
        return nombres.get(tipo_dato, tipo_dato)

    def _empty_response(self):
        return {
            'labels': [],
            'datasets': [],
            'error': 'No se encontraron datos para los filtros especificados',
            'fecha_min': None,
            'fecha_max': None
        }

    def calculate_kernel_density(self, values, num_points=100):
        """Calcula la densidad de kernel para un conjunto de valores"""
        # Eliminar valores nulos
        values = np.array([v for v in values if v is not None and not np.isnan(v)])
        
        if len(values) < 2:
            return [], []
        
        # Calcular el ancho de banda óptimo (método de Silverman)
        kde = gaussian_kde(values, bw_method='silverman')
        
        # Generar puntos para la evaluación
        x_min, x_max = values.min(), values.max()
        x_range = x_max - x_min
        x = np.linspace(x_min - x_range*0.1, x_max + x_range*0.1, num_points)
        
        # Calcular densidades
        densities = kde(x)
        
        return x.tolist(), densities.tolist()


from app.databricks.repositories.time_series_repository import TimeSeriesRepository
from app.utils.date_formatter import DateFormatter
import logging
import traceback
import pandas as pd
from app.databricks.constants import COLOR_PALETTE
from datetime import datetime

from app.utils.utils import get_unit_from_dataframe

class TimeSeriesService:

    _current_color_index = 0

    def __init__(self):
        self.repository = TimeSeriesRepository()
        self.logger = logging.getLogger(__name__)
        self.date_formatter = DateFormatter()

    def get_time_series_data(self, selected_ids_kpi=None, selected_kpi_names=None, selected_proceso=None, 
                          selected_sub_proceso=None, start_date=None, end_date=None, period_group=None):
        """
        Retrieves and formats KPI data for the time series page
        """
        kpi_count = len(selected_ids_kpi)
        try:
            # Validar parámetros obligatorios
            if not all([selected_ids_kpi, start_date, end_date]):
                raise ValueError("Faltan parámetros obligatorios: KPI y fechas son requeridos")
            
            # Validar y formatear fechas
            is_valid, error_msg = self.date_formatter.validate_date_range(start_date, end_date)
            if not is_valid:
                raise ValueError(f"Error en fechas: {error_msg}")

            # Obtener datos del periodo A
            df = self.repository.fetch_time_series_data(
                selected_ids_kpi, selected_proceso,
                selected_sub_proceso, start_date, end_date, period_group
            )
            if df.empty:
                return self._empty_response()

            # Asegurar que tenemos todas las fechas hasta el final del periodo
            start_date_formatted = self.date_formatter.format_to_databricks(start_date)
            end_date_formatted = self.date_formatter.format_to_databricks(end_date)
            fecha_inicio = pd.to_datetime(start_date_formatted)
            fecha_fin = pd.to_datetime(end_date_formatted)
            fechas_completas = pd.date_range(start=fecha_inicio, end=fecha_fin, freq='D').array
            
            grouped_by_kpi = df.groupby("id_kpi")
            
            # Procesar periodo A
            datasets_completos = []
            datasets_diffs = []
            for id_kpi, df_id_kpi in grouped_by_kpi:
                for tipo_dato in df_id_kpi['tipo_dato'].unique():
                    
                    df_tipo = df_id_kpi[df_id_kpi['tipo_dato'] == tipo_dato].groupby('fecha').first().reset_index()
                    df_tipo['fecha'] = pd.to_datetime(df_tipo['fecha'])
                    df_tipo = df_tipo.set_index('fecha')

                    if tipo_dato in ['St', 'Ps', 'Real']:
                        # Para datos reales, mantener solo las fechas existentes
                        df_completo = pd.DataFrame({
                            'fecha': df_tipo.index,
                            'valor': df_tipo['valor'],
                            'tipo_dato': tipo_dato,
                            'unidad': df_tipo['unidad'].iloc[0] if not df_tipo.empty else None,
                            'id_kpi': id_kpi
                        })
                        datasets_completos.append(df_completo)
                    if tipo_dato in ['diff_St_Real', 'diff_Ps_Real']:
                        df_completo = pd.DataFrame({
                            'fecha': df_tipo.index.to_list(),
                            'valor': df_tipo['valor'].values,
                            'tipo_dato': tipo_dato,
                            'unidad': df_tipo['unidad'].iloc[0] if not df_tipo.empty else None,
                            'id_kpi': id_kpi,
                            'id_kpi_visualizacion': df_tipo['id_kpi_visualizacion'].iloc[0] if not df_tipo.empty else None
                        })
                        datasets_diffs.append(df_completo)
                        
                    

            df_final_a = pd.concat(datasets_completos, ignore_index=True)

            df_final_grouped = {k: v for k, v in df_final_a.groupby("id_kpi")}
            def prepare_period_data(period_df, full_dates, id_kpi="", kpi_name="", is_diff=False):
                if period_df is None or period_df.empty:
                    return None

                # Convertir fechas y ordenar
                period_df['fecha'] = pd.to_datetime(period_df['fecha'])
                period_df = period_df.sort_values('fecha')

                # Use full_dates instead of period_df dates
                today = pd.Timestamp.today()
                datasets = []
                tipos_dato = ['diff_St_Real', 'diff_Ps_Real'] if is_diff else ['Real', 'St', 'Ps']
                
                for tipo_dato in tipos_dato:
                    data_tipo = period_df[period_df['tipo_dato'] == tipo_dato]
                    if not data_tipo.empty:
                        valores = []
                        # Iterate through full_dates instead of all_dates
                        for fecha in full_dates:
                            # Los datos reales ya están limitados hasta ayer en la query
                            valor = data_tipo[data_tipo['fecha'] == fecha]['valor'].iloc[0] if not data_tipo[data_tipo['fecha'] == fecha].empty else "null"
                            valores.append(float(valor) if pd.notna(valor) and valor != "null" else "null")
                        
                        # Only add dataset if it has at least one non-null value
                        if any(valor != "null" for valor in valores):
                            datasets.append({
                                'label': f"{kpi_name} - {self._get_series_name(tipo_dato)}",
                                'data': valores,
                                'borderColor': self._get_color(tipo_dato),
                                'borderWidth': 2 if tipo_dato == 'Real' else 1,
                                'borderDash': [5, 5] if 'diff' in tipo_dato else [],
                                'fill': False,
                                'unit': get_unit_from_dataframe(period_df),
                                'kpi': id_kpi,
                                'tipo_dato': tipo_dato
                            })

                # Only return data if there are valid datasets
                if not datasets:
                    return None
                    
                return {
                    'labels': [d.strftime('%Y-%m-%d') for d in full_dates],
                    'datasets': datasets
                }

            # Preparar datos para ambos períodos
            self.logger.info("Preparar datos")

            returned_data = {
                'labels': [],
                'datasets': [],
                'kpiInfo': []  
            }

            for i, id_kpi in enumerate(df_final_grouped):
                df_final = df_final_grouped.get(id_kpi)
                if i == 0:
                    returned_data = prepare_period_data(df_final, fechas_completas, id_kpi, selected_kpi_names[i])
                    returned_data['kpiInfo'] = []  # Initialize kpiInfo array
                else:
                    prepared_data = prepare_period_data(df_final, fechas_completas, id_kpi, selected_kpi_names[i])
                    returned_data['datasets'].extend(prepared_data['datasets'])
                
                # Add KPI-specific information
                kpi_data = df_final[df_final['tipo_dato'] == 'Real']
                kpi_info = {
                    'id': id_kpi,
                    'unit': get_unit_from_dataframe(df_final),
                    'minValue': float(kpi_data['valor'].min()) if not kpi_data.empty and not pd.isna(kpi_data['valor'].min()) else "null",
                    'maxValue': float(kpi_data['valor'].max()) if not kpi_data.empty and not pd.isna(kpi_data['valor'].max()) else "null"
                }
                returned_data['kpiInfo'].append(kpi_info)

            # Process diff datasets
            diff_data = {
                'datasets': [],
                'kpiInfo': []
            }
            for i, df_diff in enumerate(datasets_diffs):
                if not df_diff.empty and not df_diff['valor'].isna().all():
                    id_kpi = df_diff['id_kpi'].iloc[0]
                    kpi_name = df_diff['id_kpi_visualizacion'].iloc[0]
                    prepared_diff_data = prepare_period_data(df_diff, fechas_completas, id_kpi, kpi_name, is_diff=True)
                    if prepared_diff_data:
                        kpi_info = {
                            'id': id_kpi,
                            'unit': get_unit_from_dataframe(df_diff),
                            'minValue': float(df_diff['valor'].min()) if not pd.isna(df_diff['valor'].min()) else "null",
                            'maxValue': float(df_diff['valor'].max()) if not pd.isna(df_diff['valor'].max()) else "null"
                        }
                        diff_data['kpiInfo'].append(kpi_info)
                        diff_data['datasets'].append(prepared_diff_data)
            
            response_data = {
                'periodoA': returned_data,
                'diff_datasets': diff_data,
            }

            # Add normalized data when there is more than one KPI
            if len(selected_ids_kpi) > 1:
                normalized_data = self._normalize_data(returned_data)
                response_data['normalized_period'] = normalized_data
            else:
                response_data['normalized_period'] = returned_data

            return response_data

        except Exception as e:
            self.logger.error(f"Error en get_data_time_series: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise
        

    def _get_color(self, tipo_dato):
        """Returns the next color from a predefined palette"""
        color = COLOR_PALETTE[TimeSeriesService._current_color_index % len(COLOR_PALETTE)]
        TimeSeriesService._current_color_index += 1
        return color

    def _get_series_name(self, tipo_dato):
        """Mejora los nombres de las series para mejor comprensión"""
        nombres = {
            'Real': 'Real',
            'St': 'Plan Mensual',
            'Ps': 'Plan Semanal',
            'diff_St_Real': 'Diferencia Plan Semanal-Real',
            'diff_Ps_Real': 'Diferencia Plan Mensual-Real'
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

    def _normalize_data(self, data):
        """Normalizes the data values to a range between 0 and 1"""
        if not data or 'datasets' not in data:
            return data

        normalized_data = data.copy()
        
        # Group datasets by KPI
        kpi_groups = {}
        for dataset in data['datasets']:
            kpi = dataset['kpi']
            if kpi not in kpi_groups:
                kpi_groups[kpi] = []
            kpi_groups[kpi].append(dataset)

        # Normalize each KPI group separately
        normalized_datasets = []
        for kpi, datasets in kpi_groups.items():
            # Find min and max across all data points for this KPI
            all_values = []
            for dataset in datasets:
                values = [v for v in dataset['data'] if v != "null"]
                all_values.extend(values)
            
            if all_values:
                min_val = min(all_values)
                max_val = max(all_values)
                range_val = max_val - min_val if max_val != min_val else 1

                # Normalize datasets for this KPI
                for dataset in datasets:
                    normalized_dataset = dataset.copy()
                    normalized_values = []
                    for value in dataset['data']:
                        if value == "null":
                            normalized_values.append("null")
                        else:
                            normalized_value = (value - min_val) / range_val
                            normalized_values.append(normalized_value)
                    normalized_dataset['data'] = normalized_values
                    normalized_datasets.append(normalized_dataset)

        normalized_data['datasets'] = normalized_datasets
        return normalized_data

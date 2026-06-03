from app.databricks.repositories.pivot_table_repository import PivotTableRepository
import logging
from datetime import datetime, timedelta
import pandas as pd

class PivotTableService:
    def __init__(self):
        self.repository = PivotTableRepository()
        self.logger = logging.getLogger(__name__)

    def get_real_vs_plan_data(self, kpis, proceso=None, subproceso=None, days=7):
        """
        Obtiene los datos para la tabla Real vs Plan
        """
        try:
            # Calcular fechas
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=days-1)).strftime('%Y-%m-%d')
            
            # Obtener datos
            df = self.repository.fetch_real_vs_plan_data(
                kpis=kpis,
                proceso=proceso,
                subproceso=subproceso,
                start_date=start_date,
                end_date=end_date
            )
            
            if df.empty:
                return []
            
            # Procesar datos por KPI
            result = []
            for kpi in kpis:
                kpi_data = df[df['id_kpi'] == kpi]
                if not kpi_data.empty:
                    result.append(self._format_real_vs_plan_data(kpi_data))
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error obteniendo datos Real vs Plan: {str(e)}")
            raise

    def get_wtd_mtd_ytd_data(self, kpis, proceso=None, subproceso=None, type='complete'):
        """
        Obtiene los datos para la tabla Diaria/WTD/MTD
        """
        try:
            # Obtener datos
            df = self.repository.fetch_wtd_mtd_ytd_data(
                kpis=kpis,
                proceso=proceso,
                subproceso=subproceso
            )
            
            if df.empty:
                return []
            
            # Procesar datos por KPI
            result = []
            for kpi in kpis:
                kpi_data = df[df['id_kpi'] == kpi]
                if not kpi_data.empty:
                    if type == 'complete':
                        result.append(self._format_wtd_mtd_ytd_data(kpi_data))
                    else:
                        result.append(self._format_reduced_wtd_mtd_ytd_data(kpi_data))
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error obteniendo datos Diaria/WTD/MTD: {str(e)}")
            raise

    def _format_real_vs_plan_data(self, df):
        """Formatea los datos para la tabla Real vs Plan"""
        try:
            kpi_info = {
                'name': df['id_kpi_visualizacion'].iloc[0],
                'daily_data': [],
                'accumulated': {
                    'real': 0,
                    'plan': 0
                }
            }

            # Procesar datos diarios y acumulados
            for _, row in df.iterrows():
                daily = {
                    'fecha': row['fecha'].strftime('%Y-%m-%d'),
                    'real': float(row['real']) if pd.notnull(row['real']) else 0,
                    'plan': float(row['plan']) if pd.notnull(row['plan']) else 0
                }
                kpi_info['daily_data'].append(daily)
                
                # Acumular valores
                kpi_info['accumulated']['real'] += daily['real']
                kpi_info['accumulated']['plan'] += daily['plan']

            # Calcular cumplimiento
            if kpi_info['accumulated']['plan'] > 0:
                kpi_info['compliance'] = (kpi_info['accumulated']['real'] / 
                                        kpi_info['accumulated']['plan']) * 100
            else:
                kpi_info['compliance'] = 0

            return kpi_info
        except Exception as e:
            self.logger.error(f"Error formateando datos Real vs Plan: {str(e)}")
            raise

    def _format_wtd_mtd_ytd_data(self, df):
        """Formatea los datos para la tabla Diaria/WTD/MTD completa"""
        try:
            # Obtener datos básicos del KPI
            result = {
                'name': df['id_kpi_visualizacion'].iloc[0],
                'unit': df['unidad'].iloc[0],
                'daily': {'real': 0, 'meta': 0},
                'wtd': {'real': 0, 'meta': 0},
                'mtd': {'real': 0, 'meta': 0},
                'daily_data': []  # Array para almacenar datos diarios
            }

            # Procesar datos diarios para la tendencia
            daily_data = df[df['grupo'] == 'daily'].sort_values('fecha')
            for _, row in daily_data.iterrows():
                fecha = row['fecha']
                # Si fecha es string, convertirlo a fecha
                if isinstance(fecha, str):
                    fecha = pd.to_datetime(fecha).strftime('%Y-%m-%d')
                else:
                    fecha = fecha.strftime('%Y-%m-%d')
                
                valor = row['valor']
                if pd.isna(valor):
                    valor = None
                else:
                    valor = float(valor)
                    
                result['daily_data'].append({
                    'fecha': fecha,
                    'tipo_dato': row['tipo_dato'],
                    'valor': valor
                })

            # Procesar cada grupo
            for period in ['daily', 'wtd', 'mtd']:
                period_data = df[df['grupo'] == period]
                
                if not period_data.empty:
                    real_data = period_data[period_data['tipo_dato'] == 'Real']
                    if not real_data.empty and not pd.isna(real_data['valor'].iloc[-1]):
                        result[period]['real'] = float(real_data['valor'].iloc[-1])
                    else:
                        result[period]['real'] = None

                    plan_data = period_data[period_data['tipo_dato'].isin(['St', 'Ps'])]
                    if not plan_data.empty and not pd.isna(plan_data['valor'].iloc[-1]):
                        result[period]['meta'] = float(plan_data['valor'].iloc[-1])
                    else:
                        result[period]['meta'] = None

                    # Calcular variación solo si ambos valores existen
                    if result[period]['meta'] is not None and result[period]['real'] is not None and result[period]['meta'] != 0:
                        result[period]['variation'] = ((result[period]['real'] - result[period]['meta']) / 
                                                     result[period]['meta']) * 100
                    else:
                        result[period]['variation'] = None

            return result

        except Exception as e:
            self.logger.error(f"Error formateando datos Diaria/WTD/MTD: {str(e)}")
            raise

    def _format_reduced_wtd_mtd_ytd_data(self, df):
        """Formatea los datos para la tabla WTD/MTD/YTD reducida"""
        try:
            self.logger.info(f"Iniciando formato reducido de datos WTD/MTD/YTD para DataFrame con {len(df)} registros")
            
            # Verificar que tenemos los datos necesarios
            if df.empty:
                self.logger.warning("DataFrame vacío recibido en _format_reduced_wtd_mtd_ytd_data")
                return None

            # Determinar el tipo de período más reciente
            latest_data = df.sort_values('fecha', ascending=False).iloc[0]
            period_type = latest_data['grupo']

            # Filtrar datos solo para el período más reciente
            period_data = df[df['grupo'] == period_type]

            result = {
                'name': latest_data['id_kpi_visualizacion'],
                'unit': latest_data['unidad'],
                'real': float(period_data[period_data['tipo_dato'] == 'Real']['valor'].sum()),
                'meta': float(period_data[period_data['tipo_dato'].isin(['St', 'Ps'])]['valor'].sum())
            }

            self.logger.info(f"Resultado del formato reducido: {result}")
            return result

        except Exception as e:
            self.logger.error(f"Error formateando datos WTD/MTD/YTD reducidos: {str(e)}")
            self.logger.error(f"DataFrame recibido: {df.to_string()}")
            raise 
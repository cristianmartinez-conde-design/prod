from app.databricks.config.value_trees_queries import query_trees
from app.db.databricks_connection import DbConnection

import json
import logging
import os
from app.databricks.config.value_trees_queries import query_trees
from app.db.databricks_connection import DbConnection
import pandas as pd
import traceback

class ValueTreeRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def fetch_data_df(self, date, nivel, plan, id_values_str):
        self.logger.info(f"""
        [DIAGNÓSTICO] Iniciando fetch_data_df con parámetros:
        - Date: {date}
        - Nivel: {nivel}
        - Plan: {plan}
        - id_values_str: {id_values_str}
        """)

        config_path = os.path.join(os.path.dirname(__file__), '../../config/display_config.json')
        self.logger.debug(f"[DIAGNÓSTICO] Cargando archivo de configuración desde: {config_path}")
        
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                config_data = json.load(file)
            
            self.logger.debug(f"[DIAGNÓSTICO] Archivo de configuración cargado correctamente")
            kpi_formats = config_data.get('kpi_formats', {})
            self.logger.debug(f"[DIAGNÓSTICO] Formatos de KPI cargados: {len(kpi_formats)} configuraciones")

            nivel_list = None
            
            if plan == 'plan semanal':
                if nivel == 'diario':
                    nivel_list = ['DAY', 'DAY']
                if nivel == 'wtd':
                    nivel_list = ['WTD', 'WTD']
                if nivel == '(Vi-Ju)':
                    nivel_list = ['FWTD', 'FWTDS']
                if nivel == '(últimos 7 días)':
                    nivel_list = ['7LD', '7LD']
                if nivel == 'mensual':
                    nivel_list = ['MTD', 'MTDS']
                if nivel == 'anual':
                    nivel_list = ['YTD', 'YTDPS']
                    
            if plan == 'plan mensual':
                if nivel == 'Diario':
                    nivel_list = ['DAY', 'DAYM']
                if nivel == 'WTD':
                    nivel_list = ['WTD', 'WTD']
                if nivel == '(Vi-Ju)':
                    nivel_list = ['FWTD', 'FWTD']
                if nivel == '(últimos 7 días)':
                    nivel_list = ['7LD', '7LDM']
                if nivel == 'MTD':
                    nivel_list = ['MTD', 'MTD']
                if nivel == 'anual':
                    nivel_list = ['YTD', 'YTDST']

            if plan == 'budget':
                if nivel == 'diario':
                    nivel_list = ['DAY', 'DAYY']          
                if nivel == 'wtd':
                    nivel_list = ['WTD', 'WTDB']
                if nivel == '(Vi-Ju)':
                    nivel_list = ['FWTD', 'FWTDB']
                if nivel == '(últimos 7 días)':
                    nivel_list = ['7LD', '7LDB']
                if nivel == 'mensual':
                    nivel_list = ['MTD', 'BMTD']
                if nivel == 'anual':
                    nivel_list = ['YTD', 'YTD']
            
            self.logger.info(f"[DIAGNÓSTICO] Nivel list determinado: {nivel_list}")
            
            if nivel_list is None:
                self.logger.error(f"[DIAGNÓSTICO] No se pudo determinar nivel_list para plan={plan}, nivel={nivel}")
                return pd.DataFrame()
            
            query = query_trees.format(
                date=date,
                nivel_real=nivel_list[0],
                nivel_plan=nivel_list[1],
                id_values_str=id_values_str
            )
            
            self.logger.debug(f"[DIAGNÓSTICO] Query generada:\n{query}")
            
            cursor = self.db_connection.get_cursor()
            try:
                self.logger.info(f"[DIAGNÓSTICO] Ejecutando query en Databricks")
                cursor.execute(query)
                self.logger.info(f"[DIAGNÓSTICO] Query ejecutada correctamente, obteniendo resultados")
                df = cursor.fetchall_arrow().to_pandas()

                self.logger.info(f"[DIAGNÓSTICO] Datos obtenidos: {len(df)} registros")
                
                if df.empty:
                    self.logger.warning(f"[DIAGNÓSTICO] No se encontraron datos para la consulta")
                    return df

                # Registrar los primeros registros para diagnóstico
                self.logger.debug(f"[DIAGNÓSTICO] Primeros registros:\n{df.head().to_string()}")

                for index, row in df.iterrows():
                    id_kpi = row['id_kpi']
                    if id_kpi in kpi_formats:
                        decimals = kpi_formats[id_kpi].get('decimals', 5)
                        self.logger.debug(f"[DIAGNÓSTICO] Usando configuración específica para {id_kpi}: decimals={decimals}")
                    else:
                        decimals = kpi_formats.get('default', {}).get('decimals', 5)
                        self.logger.debug(f"[DIAGNÓSTICO] Usando configuración por defecto para {id_kpi}: decimals={decimals}")

                    self.logger.debug(f"[DIAGNÓSTICO] Antes del ajuste ({id_kpi}): valor = {row['valor']}")

                    if row['valor'] is None or pd.isna(row['valor']):
                        self.logger.warning(f"[DIAGNÓSTICO] Valor nulo o None encontrado para id_kpi {id_kpi}, saltando este registro.")
                        continue  
                    
                    if isinstance(decimals, (int, float)):
                        df.at[index, 'valor'] = round(row['valor'], int(decimals))
                    else:
                        self.logger.warning(f"[DIAGNÓSTICO] Valor inválido para decimals en id_kpi {id_kpi}: {decimals}. Usando valor por defecto (5).")
                        df.at[index, 'valor'] = round(row['valor'], 5)

                    self.logger.debug(f"[DIAGNÓSTICO] Después del ajuste ({id_kpi}): valor = {df.at[index, 'valor']}")

                self.logger.info(f"[DIAGNÓSTICO] Procesamiento de datos completado")
                return df

            except Exception as e:
                self.logger.error(f"[DIAGNÓSTICO] Error ejecutando query: {str(e)}")
                self.logger.error(f"[DIAGNÓSTICO] Traceback: {traceback.format_exc()}")
                raise
            finally:
                cursor.close()
                self.logger.debug(f"[DIAGNÓSTICO] Cursor cerrado")
        
        except FileNotFoundError:
            self.logger.error(f"[DIAGNÓSTICO] El archivo de configuración no se encontró en la ruta: {config_path}")
            raise
        except Exception as e:
            self.logger.error(f"[DIAGNÓSTICO] Error inesperado en fetch_data_df: {str(e)}")
            self.logger.error(f"[DIAGNÓSTICO] Traceback: {traceback.format_exc()}")
            raise

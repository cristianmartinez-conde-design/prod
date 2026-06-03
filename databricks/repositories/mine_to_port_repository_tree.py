from app.utils.date_utils import get_yesterday, get_today
from databricks import sql
from app.db.databricks_connection import DbConnection
import logging
import pandas as pd
from datetime import datetime, timedelta

class MineToPortRepositoryTree:
    """Repositorio para obtener datos del reporte Mine to Port"""
    
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)
        
    def get_tree_value(self):        
        
        from datetime import datetime, timedelta
        hoy = datetime.today()
        ayer = hoy + timedelta(days=1)
        ayer_formateada = ayer.strftime('%Y-%m-%d')      
        
        query = f"""
            SELECT
                a.proceso,
                a.id_kpi,
                a.nombre_propuesto,
                CONCAT(a.nombre_propuesto, ' [', a.unidad, ']') AS indicador,
                a.nombre_visualizacion,
                a.unidad,
                a.nivel,
                a.valor_diario,
                b.valor_semanal
            FROM
                (
                    SELECT
                        proceso,
                        id_kpi,
                        nombre_propuesto,
                        CONCAT(nombre_propuesto, ' [', unidad, ']') AS indicador,
                        nombre_visualizacion,
                        unidad,
                        nivel,
                        CAST(valor AS DECIMAL(22,2)) AS valor_diario
                    FROM
                        mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_planes_filtered_aux
                    WHERE
                        id_kpi IN ('EXTRACCION_MINA', 'REMANEJO', 'MOVIMIENTO_MINA', 'PLANTA_CONCENTRADORA_TRATAMIENTO',
                                   'AXB', 'PLANTA_CONCENTRADORA_CU_FINO_PRODUCIDO', 'PLANTA_CONCENTRADORA_RECUPERACION_CU',
                                   'PUERTO_CU_FINO_FILTRADO_PAGABLE', 'TRANSPORTADO_STC', 'ARENAS_PRODUCIDAS',
                                   'ARENAS_COMPACTADAS', 'CHANCADO', 'PLANTA_CONCENTRADORA_LEY_CU', 'STOCKPILE_PLANTA','CONSUMO_CAL')
                        AND substring(timestamp,1,10) = '{ayer_formateada}'
                        AND nivel = 'DAY'
                ) a
            JOIN
                (
                    SELECT
                        proceso,
                        id_kpi,
                        nombre_propuesto,
                        CONCAT(nombre_propuesto, ' [', unidad, ']') AS indicador,
                        nombre_visualizacion,
                        unidad,
                        nivel,
                        CAST(valor AS DECIMAL(22,2)) AS valor_semanal
                    FROM
                        mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_planes_filtered_aux
                    WHERE
                        id_kpi IN ('EXTRACCION_MINA', 'REMANEJO', 'MOVIMIENTO_MINA', 'PLANTA_CONCENTRADORA_TRATAMIENTO',
                                   'AXB', 'PLANTA_CONCENTRADORA_CU_FINO_PRODUCIDO', 'PLANTA_CONCENTRADORA_RECUPERACION_CU',
                                   'PUERTO_CU_FINO_FILTRADO_PAGABLE', 'TRANSPORTADO_STC', 'ARENAS_PRODUCIDAS',
                                   'ARENAS_COMPACTADAS', 'CHANCADO', 'PLANTA_CONCENTRADORA_LEY_CU', 'STOCKPILE_PLANTA','CONSUMO_CAL')
                        AND substring(timestamp,1,10) = '{ayer_formateada}'
                        AND nivel = 'WTD'
                ) b
            ON a.proceso = b.proceso
            AND a.id_kpi = b.id_kpi
            AND a.nombre_propuesto = b.nombre_propuesto
            AND a.unidad = b.unidad
            ORDER BY
                a.proceso, a.id_kpi, a.nivel ASC;       
        """
        
        
        try:
            cursor = self.db_connection.get_cursor()
            cursor.execute(query)
            
            df = cursor.fetchall_arrow().to_pandas()
            
            df_mina = df[df['id_kpi'].isin(['EXTRACCION_MINA', 'REMANEJO', 'MOVIMIENTO_MINA'])]
            
            df_concentradora = df[df['id_kpi'].isin([
                'PLANTA_CONCENTRADORA_TRATAMIENTO', 'AXB', 'PLANTA_CONCENTRADORA_CU_FINO_PRODUCIDO', 'PLANTA_CONCENTRADORA_RECUPERACION_CU','CONSUMO_CAL'
            ])]
            
            df_puerto = df[df['id_kpi'] == 'PUERTO_CU_FINO_FILTRADO_PAGABLE']
            
            df_transporte = df[df['id_kpi'].isin(['TRANSPORTADO_STC', 'ARENAS_PRODUCIDAS', 'ARENAS_COMPACTADAS'])]
            
            df_chancado = df[df['id_kpi'].isin(['CHANCADO', 'PLANTA_CONCENTRADORA_LEY_CU', 'STOCKPILE_PLANTA'])]
            
            # Crear la columna 'orden' en cada DataFrame
            df_mina['orden'] = 0
            df_concentradora['orden'] = 0
            df_puerto['orden'] = 0
            df_transporte['orden'] = 0
            df_chancado['orden'] = 0
            
            df_mina.loc[df_mina['id_kpi'] == 'EXTRACCION_MINA', 'orden'] = 1
            df_mina.loc[df_mina['id_kpi'] == 'REMANEJO', 'orden'] = 2
            df_mina.loc[df_mina['id_kpi'] == 'MOVIMIENTO_MINA', 'orden'] = 3
            
            df_chancado.loc[df_chancado['id_kpi'] == 'CHANCADO', 'orden'] = 1
            df_chancado.loc[df_chancado['id_kpi'] == 'PLANTA_CONCENTRADORA_LEY_CU', 'orden'] = 2
            df_chancado.loc[df_chancado['id_kpi'] == 'STOCKPILE_PLANTA', 'orden'] = 3
            
            df_concentradora.loc[df_concentradora['id_kpi'] == 'PLANTA_CONCENTRADORA_TRATAMIENTO', 'orden'] = 1
            df_concentradora.loc[df_concentradora['id_kpi'] == 'AXB', 'orden'] = 2
            df_concentradora.loc[df_concentradora['id_kpi'] == 'PLANTA_CONCENTRADORA_CU_FINO_PRODUCIDO', 'orden'] = 3
            df_concentradora.loc[df_concentradora['id_kpi'] == 'PLANTA_CONCENTRADORA_RECUPERACION_CU', 'orden'] = 4
            df_concentradora.loc[df_concentradora['id_kpi'] == 'CONSUMO_CAL', 'orden'] = 5
            
            df_transporte.loc[df_transporte['id_kpi'] == 'TRANSPORTADO_STC', 'orden'] = 1
            df_transporte.loc[df_transporte['id_kpi'] == 'ARENAS_PRODUCIDAS', 'orden'] = 2
            df_transporte.loc[df_transporte['id_kpi'] == 'ARENAS_COMPACTADAS', 'orden'] = 3
            
            df_puerto.loc[df_puerto['id_kpi'] == 'PUERTO_CU_FINO_FILTRADO_PAGABLE', 'orden'] = 1
            
            df_chancado.sort_values(by='orden', inplace=True)
            df_concentradora.sort_values(by='orden', inplace=True)
            df_puerto.sort_values(by='orden', inplace=True)
            df_transporte.sort_values(by='orden', inplace=True)
            df_mina.sort_values(by='orden', inplace=True)
           
            return df_mina, df_concentradora, df_puerto, df_transporte, df_chancado
        
        except Exception as e:
            raise
        finally:
            if cursor:
                cursor.close()
import logging
import pandas as pd
import numpy as np
import pandas as pd
from app.databricks.config.oee_report_queries import OEE_REPORT_DATA_QUERY_DAY, OEE_REPORT_DATA_QUERY_DAYM, OEE_REPORT_DATA_QUERY_REAL
from app.db.databricks_connection import DbConnection


class OeeReportRepository:

    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def get_oee_report_data(self, fecha_actual):
        
        print("ingreso en get_oee_report_data")      
        
        query_day = OEE_REPORT_DATA_QUERY_DAY.format(fecha_actual=fecha_actual)
        query_daym = OEE_REPORT_DATA_QUERY_DAYM.format(fecha_actual=fecha_actual)
        query_real = OEE_REPORT_DATA_QUERY_REAL.format(fecha_actual=fecha_actual)  

        try:
            cursor = self.db_connection.get_cursor()     
            cursor.execute(query_day)
            df_day = cursor.fetchall_arrow().to_pandas()
            cursor.execute(query_daym)
            df_daym = cursor.fetchall_arrow().to_pandas()
            cursor.execute(query_real)
            df_real = cursor.fetchall_arrow().to_pandas()    
            
            df_merged = pd.merge(df_day, df_daym, 
                     on=['id_kpi', 'nombre_visualizacion', 'unidad'], 
                     how='outer')
            df_merged = pd.merge(df_merged, df_real, 
                     on=['id_kpi', 'nombre_visualizacion', 'unidad'], 
                     how='outer')
            df_merged = df_merged[['id_kpi', 'nombre_visualizacion', 'unidad', 'valor_day', 'valor_daym', 'valor_real']]  

            #df_merged['diferencia'] = 1
            #df_merged['cumplimiento_ps'] = 1
            #df_merged['cumplimiento_st'] = 1
            
            df_merged['diferencia'] = np.where(
                (df_merged['valor_real'].isnull()) | (df_merged['valor_day'].isnull()), 
                None, 
                df_merged['valor_real'] - df_merged['valor_day']
            )
            df_merged['cumplimiento_ps'] = np.where(
                (df_merged['valor_real'].isnull()) | (df_merged['valor_day'].isnull()) | (df_merged['valor_day'] == 0), 
                None, 
                df_merged['valor_real'] / df_merged['valor_day'] * 100
            )
            df_merged['cumplimiento_st'] = np.where(
                (df_merged['valor_real'].isnull()) | (df_merged['valor_daym'].isnull()) | (df_merged['valor_daym'] == 0), 
                None, 
                df_merged['valor_real'] / df_merged['valor_daym'] * 100
            )
            return df_merged
        
        except Exception as e:
            self.logger.error(f"Error ejecutando query: {str(e)}")
            raise
        finally:
            cursor.close()
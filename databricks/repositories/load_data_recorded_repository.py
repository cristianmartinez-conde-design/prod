import json
import logging
import os
from app.databricks.config.load_data_recorded_queries import value_load_recorded_data
from app.db.databricks_connection import DbConnection

class ValueLoadRecordedData:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def load_data_recorded_df(self):
        try:           
            query = value_load_recorded_data        
           
            self.logger.debug(f"Query generada:\n{query}")
            
            cursor = self.db_connection.get_cursor()
            cursor.execute(query)
            
            df = cursor.fetchall_arrow().to_pandas()
            self.logger.info(f"Datos obtenidos: {len(df)} registros")            
                      
            return df
    
        except Exception as e:
            self.logger.error(f"Error al cargar los datos: {e}")
            return None
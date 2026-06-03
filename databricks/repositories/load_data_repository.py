import json
import logging
import os
from app.databricks.config.load_data_queries import value_load_data
from app.db.databricks_connection import DbConnection

class ValueLoadData:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def load_data_df(self):

        query = value_load_data
        
        self.logger.debug(f"Query generada:\n{query}")
        
        cursor = self.db_connection.get_cursor()
        cursor.execute(query)
        df = cursor.fetchall_arrow().to_pandas()
        self.logger.info(f"Datos obtenidos: {len(df)} registros")
            
        return df

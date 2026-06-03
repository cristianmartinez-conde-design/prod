from app.databricks.config.true_data_queries import query_true_data
from app.db.databricks_connection import DbConnection

import json
import logging
import os

class TrueDataRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def fetch_data_df(self, selectedkpi, selectedFechaDesde, selectedFechaHasta):

        try:
            
            query = query_true_data.format(id_kpi_visualizacion=selectedkpi
                                           ,fecha_desde=selectedFechaDesde, fecha_hasta=selectedFechaHasta)
            
            self.logger.debug(f"Query generada:\n{query}")

            cursor = self.db_connection.get_cursor()
            try:
                cursor.execute(query)
                df = cursor.fetchall_arrow().to_pandas()
                return df

            except Exception as e:
                self.logger.error(f"Error ejecutando query: {str(e)}")
                raise
            finally:
                cursor.close()

        except FileNotFoundError:
            raise

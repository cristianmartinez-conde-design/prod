from app.databricks.config.adherencia_geometrica import query_download_data, query_download_data_cierre_mes, query_download_data_ppto, query_download_data_ppto_fases
from app.db.databricks_connection import DbConnection

import logging

class AdherenciaGeometricaRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def fetch_data_df(self):
        cursor = self.db_connection.get_cursor()
        cursor.execute(query_download_data)
        df = cursor.fetchall_arrow().to_pandas()
        cursor.close()
        return df

    def fetch_data_cierre_mes_df(self):
        cursor = self.db_connection.get_cursor()
        cursor.execute(query_download_data_cierre_mes)
        df = cursor.fetchall_arrow().to_pandas()
        cursor.close()
        return df

    def fetch_data_ppto_df(self):
        """
        Devuelve un DataFrame con los datos de la tabla PPTO (output_data_adh_geo_ppto)
        """
        cursor = self.db_connection.get_cursor()
        cursor.execute(query_download_data_ppto)
        df = cursor.fetchall_arrow().to_pandas()
        cursor.close()
        return df

    def fetch_data_ppto_fases_df(self):
        """
        Devuelve un DataFrame con los datos de la tabla PPTO Fases (output_data_adh_geo_fases_ppto)
        """
        cursor = self.db_connection.get_cursor()
        cursor.execute(query_download_data_ppto_fases)
        df = cursor.fetchall_arrow().to_pandas()
        cursor.close()
        return df
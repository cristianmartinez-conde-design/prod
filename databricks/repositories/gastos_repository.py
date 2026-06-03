from app.databricks.config.gastos_queries import query_download_gold_gastos_realvppto, query_download_gold_gastos_realvo66, query_download_gold_gastos_realvppto_no_item_rel, query_download_gold_gastos_realvo66_no_item_rel, query_download_gold_contratos, query_download_gold_gastos_realvppto_detalles, query_download_gold_gastos_realvo66_detalles
from app.db.databricks_connection import DbConnection

import logging

class GastosRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def fetch_data_realvppto_df(self):
        cursor = self.db_connection.get_cursor()
        cursor.execute(query_download_gold_gastos_realvppto)
        df = cursor.fetchall_arrow().to_pandas()
        cursor.close()
        return df

    def fetch_data_realvo66_df(self):
        cursor = self.db_connection.get_cursor()
        cursor.execute(query_download_gold_gastos_realvo66)
        df = cursor.fetchall_arrow().to_pandas()
        cursor.close()
        return df
    
    def fetch_data_realvppto_noit_df(self):
        cursor = self.db_connection.get_cursor()
        cursor.execute(query_download_gold_gastos_realvppto_no_item_rel)
        df = cursor.fetchall_arrow().to_pandas()
        cursor.close()
        return df

    def fetch_data_realvo66_noit_df(self):
        cursor = self.db_connection.get_cursor()
        cursor.execute(query_download_gold_gastos_realvo66_no_item_rel)
        df = cursor.fetchall_arrow().to_pandas()
        cursor.close()
        return df

    def fetch_data_contratos_df(self):
        cursor = self.db_connection.get_cursor()
        cursor.execute(query_download_gold_contratos)
        df = cursor.fetchall_arrow().to_pandas()
        cursor.close()
        return df

    def fetch_data_realvppto_detalles(self):
        cursor = self.db_connection.get_cursor()
        cursor.execute(query_download_gold_gastos_realvppto_detalles)
        df = cursor.fetchall_arrow().to_pandas()
        cursor.close()
        return df

    def fetch_data_realvo66_detalles(self):
        cursor = self.db_connection.get_cursor()
        cursor.execute(query_download_gold_gastos_realvo66_detalles)
        df = cursor.fetchall_arrow().to_pandas()
        cursor.close()
        return df
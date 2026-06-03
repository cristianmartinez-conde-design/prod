import logging
import traceback
import pandas as pd
from app.databricks.repositories.gastos_repository import GastosRepository

class GastosService:
    def __init__(self):
        self.repository = GastosRepository()
        self.logger = logging.getLogger(__name__)

    def get_gastos_realvppto(self):
        try:
            self.logger.info("Consultando data de gold_real_ppto")
            df = self.repository.fetch_data_realvppto_df()  # Ya no recibe parámetros

            self.logger.debug(f"DataFrame gold_real_ppto obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")

            return df

        except Exception as e:
            self.logger.error(f"Error en get_gastos_realvppto: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

    def get_gastos_realvo66(self):
        try:
            self.logger.info("Consultando data de gold_real_o66")
            df = self.repository.fetch_data_realvo66_df()

            self.logger.debug(f"DataFrame gold_real_o66 obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")

            return df
        except Exception as e:
            self.logger.error(f"Error en get_gastos_realvo66: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

    def get_gastos_realvppto_noit(self):
        try:
            self.logger.info("Consultando data de gold_real_ppto")
            df = self.repository.fetch_data_realvppto_noit_df()  # Ya no recibe parámetros

            self.logger.debug(f"DataFrame gold_real_ppto obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")

            return df

        except Exception as e:
            self.logger.error(f"Error en get_gastos_realvppto_noit: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

    def get_gastos_realvo66_noit(self):
        try:
            self.logger.info("Consultando data de gold_real_o66")
            df = self.repository.fetch_data_realvo66_noit_df()

            self.logger.debug(f"DataFrame gold_real_o66 obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")

            return df
        except Exception as e:
            self.logger.error(f"Error en get_gastos_realvo66_noit: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise
        
    def get_gastos_contratos(self):
        try:
            self.logger.info("Consultando data de gold_contratos")
            df = self.repository.fetch_data_contratos_df()

            self.logger.debug(f"DataFrame gold_real_o66 obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")

            return df
        except Exception as e:
            self.logger.error(f"Error en get_gastos_contratos: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

    def get_gastos_realvppto_detalles(self):
        try:
            self.logger.info("Consultando data de gold_real_ppto_detalles")
            df = self.repository.fetch_data_realvppto_detalles()  

            self.logger.debug(f"DataFrame gold_real_ppto_detalles obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")

            return df

        except Exception as e:
            self.logger.error(f"Error en get_gastos_realvppto_detalles: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

    def get_gastos_realvo66_detalles(self):
        try:
            self.logger.info("Consultando data de gold_real_o66_detalles")
            df = self.repository.fetch_data_realvo66_detalles()

            self.logger.debug(f"DataFrame gold_real_o66_detalles obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")

            return df
        except Exception as e:
            self.logger.error(f"Error en get_gastos_realvo66_detalles: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise
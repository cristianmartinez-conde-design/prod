import logging
import traceback
import pandas as pd
from app.databricks.repositories.adherencia_geometrica_repository import AdherenciaGeometricaRepository
from app.cache import cache
import time

class AdherenciaGeometricaService:
    def __init__(self):
        self.repository = AdherenciaGeometricaRepository()
        self.logger = logging.getLogger(__name__)
    
    @cache.memoize(timeout=3600)
    def get_adherencia_geometrica(self):
        try:
            self.logger.info("Consultando toda la data de adherencia geométrica")
            df = self.repository.fetch_data_df()  # Ya no recibe parámetros

            self.logger.debug(f"DataFrame obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")

            return df

        except Exception as e:
            self.logger.error(f"Error en get_adherencia_geometrica: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

    def get_adherencia_geometrica_cierre_mes(self):
        try:
            self.logger.info("Consultando data de cierre mensual de adherencia geométrica")
            df = self.repository.fetch_data_cierre_mes_df()

            self.logger.debug(f"DataFrame cierre mes obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")

            return df
        except Exception as e:
            self.logger.error(f"Error en get_adherencia_geometrica_cierre_mes: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

    def get_adherencia_geometrica_ppto(self):
        try:
            self.logger.info("Consultando data de adherencia geométrica PPTO")
            df = self.repository.fetch_data_ppto_df()
            self.logger.debug(f"DataFrame PPTO obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")
            return df
        except Exception as e:
            self.logger.error(f"Error en get_adherencia_geometrica_ppto: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

    @cache.memoize(timeout=3600)
    def get_adherencia_geometrica_ppto_fases(self):
        try:
            self.logger.info("Consultando data de adherencia geométrica PPTO Fases")
            df = self.repository.fetch_data_ppto_fases_df()
            self.logger.debug(f"DataFrame PPTO Fases obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")
            return df
        except Exception as e:
            self.logger.error(f"Error en get_adherencia_geometrica_ppto_fases: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise
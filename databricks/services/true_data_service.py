from app.databricks.repositories.true_data_repository import TrueDataRepository
from app.utils.date_utils import get_today
import logging
import traceback
import pandas as pd
from datetime import datetime

class TrueDataService:
    def __init__(self):
        self.repository = TrueDataRepository()
        self.logger = logging.getLogger(__name__)

    def get_true_data(self,selectedkpi,selectedFechaDesde,selectedFechaHasta):
        try:
            
            self.logger.info(f"""
            Consultando datos con parámetros:    
            selectedkpi {selectedkpi}
            """)

            df = self.repository.fetch_data_df(selectedkpi=selectedkpi,
                                               selectedFechaDesde = selectedFechaDesde,
                                               selectedFechaHasta=selectedFechaHasta)

            self.logger.debug(f"DataFrame obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")

            return df

        except Exception as e:
            self.logger.error(f"Error en get_true_data: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

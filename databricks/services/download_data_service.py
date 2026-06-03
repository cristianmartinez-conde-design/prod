from app.databricks.repositories.download_data_repository import DownloadDataRepository
from app.utils.date_utils import get_today
import logging
import traceback
import pandas as pd
from datetime import datetime

class DownloadDataService:
    def __init__(self):
        self.repository = DownloadDataRepository()
        self.logger = logging.getLogger(__name__)

    def get_download_data(self,
            selectedGrupo,selectedkpi,selectedFechaDesde,selectedFechaHasta):
        try:
            
            self.logger.info(f"""
            Consultando datos con parámetros:                              
            selectedGrupo              {selectedGrupo}
            selectedkpi                {selectedkpi}
            selectedFechaDesde         {selectedFechaDesde}
            selectedFechaHasta         {selectedFechaHasta}                             
            """)

            df = self.repository.fetch_data_df(selectedGrupo=selectedGrupo
                                               ,selectedFechaDesde=selectedFechaDesde
                                               ,selectedFechaHasta=selectedFechaHasta
                                               ,selectedkpi=selectedkpi)

            self.logger.debug(f"DataFrame obtenido:\n{df.head() if not df.empty else 'DataFrame vacío'}")
            self.logger.debug(f"Columnas disponibles: {df.columns.tolist() if not df.empty else 'Sin columnas'}")

            return df

        except Exception as e:
            self.logger.error(f"Error en get_download_data: {str(e)}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

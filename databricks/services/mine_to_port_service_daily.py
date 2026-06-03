import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from app.databricks.repositories.mine_to_port_repository_daily import MineToPortRepositoryDaily

class MineToPortServiceDaily:
    """Servicio para procesar datos del reporte Mine to Port"""
    
    def __init__(self):
        self.repository = MineToPortRepositoryDaily()
        self.logger = logging.getLogger(__name__)
        
    def get_daily_value(self):
        try:
            df_turno_a, df_turno_b, df_turno_total = self.repository.get_daily_value()

            return {
                "df_turno_a": df_turno_a,
                "df_turno_b": df_turno_b,
                "df_turno_total": df_turno_total
            }
            
        except Exception as e:
            raise
    

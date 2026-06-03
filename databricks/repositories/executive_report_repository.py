import logging
from app.databricks.config.executive_report_queries import (
    EXECUTIVE_REPORT_MONTHLY_VIEW_QUERY,
    HOURLY_MP10_QUERY,
    MEDIO_AMBIENTE_REPORT_MONTHLY_VIEW_QUERY,
    METEOROLOGY_REPORT_MONTHLY_VIEW_QUERY,
    SEGUDIDAD_REPORT_MONTHLY_VIEW_QUERY,
    EXECUTIVE_REPORT_DAILY_VIEW_QUERY
)
from app.db.databricks_connection import DbConnection

class ExecutiveReportRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def get_executive_report_monthly_view_data(self, date_str, kpi_ids): 
        query = EXECUTIVE_REPORT_MONTHLY_VIEW_QUERY.format(date_str=date_str, kpi_ids=kpi_ids)
        
        try:
            cursor = self.db_connection.get_cursor()
            cursor.execute(query)
            df = cursor.fetchall_arrow().to_pandas()
            
            return df
        except Exception as e:
            self.logger.error(f"Error ejecutando query: {str(e)}")
            raise
        finally:
            cursor.close()
    
    def get_executive_report_daily_view_data(self, date_str, kpi_ids): 
        query = EXECUTIVE_REPORT_DAILY_VIEW_QUERY.format(date_str=date_str, kpi_ids=kpi_ids)
        
        try:
            cursor = self.db_connection.get_cursor()
            cursor.execute(query)
            df = cursor.fetchall_arrow().to_pandas()
            
            return df
        except Exception as e:
            self.logger.error(f"Error ejecutando query: {str(e)}")
            raise
        finally:
            cursor.close()
    
    def get_meteorology_data(self, date_str):
        query = METEOROLOGY_REPORT_MONTHLY_VIEW_QUERY.format(date_str=date_str)
        try:
            cursor = self.db_connection.get_cursor()
            cursor.execute(query)
            df_meteorology = cursor.fetchall_arrow().to_pandas()
            return df_meteorology
        
        except Exception as e:
            self.logger.error(f"Error ejecutando query: {str(e)}")
            raise
        finally:
            cursor.close()

    def get_medio_ambiente_data(self):
        try:
            cursor = self.db_connection.get_cursor()
            query = MEDIO_AMBIENTE_REPORT_MONTHLY_VIEW_QUERY
            cursor.execute(query)
            df_medio_ambiente = cursor.fetchall_arrow().to_pandas()
            df_medio_ambiente["kpi"] = df_medio_ambiente["kpi"].replace('MP10_HOTELMINA','MP10 MINA')
            df_medio_ambiente["kpi"] = df_medio_ambiente["kpi"].replace('MP10_CHACAY','MP10 CHACAY')
            return df_medio_ambiente
        except Exception as e:
                self.logger.error(f"Error ejecutando query: {str(e)}")
                raise
        finally:
            cursor.close()
    
    def get_seguridad_data(self):
        query = SEGUDIDAD_REPORT_MONTHLY_VIEW_QUERY
        cursor = self.db_connection.get_cursor()
        cursor.execute(query)
        df_seguridad = cursor.fetchall_arrow().to_pandas()
        return df_seguridad
    
    def get_hourly_mp10_data(self, date_str):
        query = HOURLY_MP10_QUERY.format(date_str=date_str)
        cursor = self.db_connection.get_cursor()
        cursor.execute(query)
        df_mp10 = cursor.fetchall_arrow().to_pandas()
        return df_mp10

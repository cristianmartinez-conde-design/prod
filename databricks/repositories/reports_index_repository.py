from app.databricks.config.reports_index_queries import EXECUTIVE_REPORT_DAILY_VIEW_QUERY, EXECUTIVE_REPORT_LAST_UPDATED_QUERY, WEEKLY_REPORT_CARD_QUERY
from app.db.databricks_connection import DbConnection
import logging

from app.utils.date_utils import getWeekForWeeklyReport
class ReportsIndexRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def get_index_reports_data(self, date_str, date_str_weekly):
            cursor = self.db_connection.get_cursor()
            try: 
                cursor.execute(EXECUTIVE_REPORT_LAST_UPDATED_QUERY)            
                result_last_update = cursor.fetchall_arrow().to_pandas()

                query_executive_cuff = EXECUTIVE_REPORT_DAILY_VIEW_QUERY.format(date_str=date_str)

                cursor.execute(query_executive_cuff)
                result_executive_report_cuff = cursor.fetchall_arrow().to_pandas()

                query_weekly_cuff = WEEKLY_REPORT_CARD_QUERY.format(date_str=date_str_weekly)
                cursor.execute(query_weekly_cuff)
                result_weekly_report_cuff = cursor.fetchall_arrow().to_pandas()            
                
                last_update = result_last_update['timestamp'].iloc[0].strftime('%d-%m-%Y')                

                return last_update, result_executive_report_cuff, result_weekly_report_cuff
            except Exception as e:
                self.logger.error(f"Error obteniendo los datos: {str(e)}")
                return None, None, None
            finally:
                cursor.close()
    
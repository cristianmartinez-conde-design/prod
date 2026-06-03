import logging
from app.databricks.config.weekly_report_queries import WEEKLY_REPORT_DATA_QUERY
from app.db.databricks_connection import DbConnection


class WeeklyReportRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def get_weekly_report_data(self, date_str):
        query = WEEKLY_REPORT_DATA_QUERY.format(date_str=date_str)
        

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
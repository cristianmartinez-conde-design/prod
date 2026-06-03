from app.databricks.repositories.reports_index_repository import ReportsIndexRepository
from app.utils.date_utils import getWeekForWeeklyReport


class ReportsIndexService:
    def __init__(self):
        self.repository = ReportsIndexRepository()

    def get_index_reports(self, date_str):
        try:
            [_, end_week] = getWeekForWeeklyReport()
            formatted_date = date_str[:10]
            last_update, result_daily, result_weekly = self.repository.get_index_reports_data(formatted_date, end_week.strftime('%Y-%m-%dT00:00:00.000+00:00'))
            
            # Handle daily data
            executive_cuff = 0
            if result_daily is not None and not result_daily.empty and 'valor_plan_day' in result_daily.columns and 'valor_real_day' in result_daily.columns:
                if result_daily['valor_plan_day'].iloc[0] != 0:
                    executive_cuff = ((result_daily['valor_real_day'].iloc[0] - result_daily['valor_plan_day'].iloc[0]) / result_daily['valor_plan_day'].iloc[0] * 100)
                else:
                    executive_cuff = 100 if result_daily['valor_real_day'].iloc[0] > 0 else 0
            
            # Handle weekly data
            weekly_cuff = 0
            if result_weekly is not None and not result_weekly.empty and 'value' in result_weekly.columns:
                weekly_cuff = result_weekly['value'].iloc[0] * 100
            
            formatted_end_week = end_week.strftime('%d-%m-%Y')

            return {
                "last_update": last_update if last_update else "No disponible",
                "last_updated_weekly": formatted_end_week,
                "daily_data": executive_cuff,
                "weekly_data": weekly_cuff
            }
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error en get_index_reports: {str(e)}")
            
            return {
                "last_update": "No disponible",
                "last_updated_weekly": "No disponible",
                "daily_data": 0,
                "weekly_data": 0
            }


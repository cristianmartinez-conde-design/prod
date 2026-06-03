from app.databricks.repositories.executive_report_repository import ExecutiveReportRepository
import pandas as pd


class ExecutiveReportService:
    def __init__(self):
        self.repository = ExecutiveReportRepository()

    async def get_executive_report(self, date_str, kpi_ids):
        print("DATE FOR THE MONTHLY REPORT: ", date_str)
        kpi_ids_str = ",".join(f"'{kpi_id}'" for kpi_id in kpi_ids)
        df = self.repository.get_executive_report_monthly_view_data(date_str, kpi_ids_str)
        print("TRA EL DATAFRAME PUNTO 2")
        # Calculate percentages for each value type (mtd, bmt, ytd)
        value_types = ['mtd', 'bmt', 'ytd']
        for value_type in value_types:
            real_col = f'valor_real_{value_type if value_type != "bmt" else "mtd"}'
            plan_col = f'valor_plan_{value_type}'
            percentage_col = f'percentage_{value_type}'
            
            # Calculate percentage, handling division by zero
            df[percentage_col] = df.apply(
            lambda row: ((row[real_col] - row[plan_col]) / row[plan_col] * 100) if row[plan_col] != 0 else 0,
            axis=1
        )
            
        return df

    async def get_executive_daily_view_report(self, date_str, kpi_ids):
        # Format date string to get only YYYY-MM-DD
        formatted_date = date_str[:10]
        kpi_ids_str = ",".join(f"'{kpi_id}'" for kpi_id in kpi_ids)
        df = self.repository.get_executive_report_daily_view_data(formatted_date, kpi_ids_str)

        # Calculate percentages for each value type (day, wtd, mtd)
        value_types = ['day', 'wtd', 'mtd']
        for value_type in value_types:
            real_col = f'valor_real_{value_type}'
            plan_col = f'valor_plan_{value_type}'
            percentage_col = f'percentage_{value_type}'
            
            # Calculate percentage using the same formula as monthly view
            df[percentage_col] = df.apply(
            lambda row: ((row[real_col] - row[plan_col]) / row[plan_col] * 100) if row[plan_col] != 0 else 0,
            axis=1
        )
        
        return df
    
    async def get_meteorology_data(self, date_str):
        df = self.repository.get_meteorology_data(date_str)
        
        return df
    
    async def get_medio_ambiente_data(self):
        df = self.repository.get_medio_ambiente_data()
        return df
    
    async def get_seguridad_data(self):
        # Simply return the DataFrame from the repository
        df_seguridad = self.repository.get_seguridad_data()
        return df_seguridad
    
    async def get_hourly_mp10_data(self, date_str):
        df = self.repository.get_hourly_mp10_data(date_str)
        return df
    



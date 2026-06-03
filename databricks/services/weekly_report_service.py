from app.databricks.repositories.weekly_report_repository import WeeklyReportRepository
from app.utils.date_utils import getWeekForWeeklyReport
from datetime import datetime, timedelta

class WeeklyReportService:
    # Define the order of indicators
    INDICATOR_ORDER = [
        # Mina section
        ('Total Extracción', 'kt'),
        ('Remanejo', 'kt'),
        ('Movimiento Mina', 'kt'),
        ('Movimiento Mina', 'ktpd'),
        # Concentradora section
        ('Mineral Procesado', 'kt'),
        ('Mineral Procesado', 'ktpd'),
        ('Ley Cu', '%'),
        ('Recuperación Cu', '%'),
        ('Cu Fino Producido', 'tmf'),
        ('Concentrado Filtrado', 'tms'),
        ('Concentrado Producido', 'tms'),
        ('Molibdeno Fino Pagable', 'tms'),
        ('Cu Fino Filtrado Pagable', 'tmf'),
        ('Ag Fino Filtrable Pagado', 'koz'),
        ('Au Fino Filtrable Pagado', 'koz'),
        # TFT section
        ('Arenas Depositadas', 'kt'),
        ('Arenas Compactadas', 'kt'),
    ]

    def __init__(self):
        self.repository = WeeklyReportRepository()

    def get_weekly_report_data(self):
        [start_week, end_week] = getWeekForWeeklyReport()
        
        # Try to get data for the current week
        df = self.repository.get_weekly_report_data(end_week.strftime('%Y-%m-%dT00:00:00.000+00:00'))
        
        # If DataFrame is empty, try previous week
        if df.empty:
            previous_end_week = end_week - timedelta(days=7)
            previous_start_week = start_week - timedelta(days=7)
            df = self.repository.get_weekly_report_data(previous_end_week.strftime('%Y-%m-%dT00:00:00.000+00:00'))
            if not df.empty:
                start_week, end_week = previous_start_week, previous_end_week
        
        return self._transform_data_for_table(df, start_week, end_week)

    def _get_value_for_filters(self, kpi_data, time_filter, plan_filter, plan_value):
        """Helper method to extract value based on filter conditions."""
        filtered_data = kpi_data[
            (kpi_data['filtro_time'] == time_filter) & 
            (kpi_data['filtro_plan'] == plan_filter) & 
            (kpi_data['plan'] == plan_value)
        ]
        return filtered_data['value'].iloc[0] if not filtered_data.empty else None

    def _get_variation_value(self, kpi_data, time_filter, variation_type):
        """Helper method to extract variation values."""
        filtered_data = kpi_data[
            (kpi_data['filtro_time'] == time_filter) & 
            (kpi_data['plan'] == variation_type)
        ]
        return filtered_data['value'].iloc[0] if not filtered_data.empty else None

    def _get_kpi_row_data(self, kpi_data):
        """Extract all values for a single KPI."""
        return {
            'indicador': kpi_data['kpi'].iloc[0],
            'unidad': kpi_data['unidad'].iloc[0],
            # FWTD values
            'fwtd_real': self._get_value_for_filters(kpi_data, 'FWTD', 'real', 'real'),
            'fwtd_mensual': self._get_value_for_filters(kpi_data, 'FWTD', 'plan_mensual', 'plan_mensual'),
            'fwtd_var': self._get_variation_value(kpi_data, 'FWTD', 'Real / plan_mensual'),
            # MTD values
            'mtd_real': self._get_value_for_filters(kpi_data, 'MTD', 'real', 'real'),
            'mtd_mensual': self._get_value_for_filters(kpi_data, 'MTD', 'plan_mensual', 'plan_mensual'),
            'mtd_ppto': self._get_value_for_filters(kpi_data, 'MTD', 'budget', 'budget'),
            'mtd_var_pm': self._get_variation_value(kpi_data, 'MTD', 'Real / plan_mensual'),
            'mtd_var_ppto': self._get_variation_value(kpi_data, 'MTD', 'Real / budget'),
            # YTD values
            'ytd_real': self._get_value_for_filters(kpi_data, 'YTD', 'real', 'real'),
            'ytd_ppto': self._get_value_for_filters(kpi_data, 'YTD', 'budget', 'budget'),
            'ytd_var': self._get_variation_value(kpi_data, 'YTD', 'Real / budget')
        }

    def _transform_data_for_table(self, df, start_week, end_week):
        """Transform raw DataFrame into structured format for the weekly report table."""
        table_data = []
        
        # Create a dictionary to store all KPI data
        kpi_dict = {}
        for _, group in df.groupby(['kpi', 'unidad']):
            kpi = group['kpi'].iloc[0]
            unit = group['unidad'].iloc[0]
            kpi_dict[(kpi, unit)] = self._get_kpi_row_data(group)
        
        # Add KPIs in the specified order
        for kpi, unit in self.INDICATOR_ORDER:
            if (kpi, unit) in kpi_dict:
                table_data.append(kpi_dict[(kpi, unit)])

        # Format dates in Spanish
        month_start = end_week.replace(day=1)
        year_start = end_week.replace(month=1, day=1)
        
        # Spanish month names
        MONTHS_ES = {
            'January': 'enero',
            'February': 'febrero',
            'March': 'marzo',
            'April': 'abril',
            'May': 'mayo',
            'June': 'junio',
            'July': 'julio',
            'August': 'agosto',
            'September': 'septiembre',
            'October': 'octubre',
            'November': 'noviembre',
            'December': 'diciembre'
        }
        
        yesterday = datetime.now() - timedelta(days=1)
        date_str = yesterday.strftime('%d de %B de %Y').lstrip('0')  # remove leading zeros
        for en, es in MONTHS_ES.items():
            date_str = date_str.replace(en, es)
        top_header = f"Actualizado {date_str.lower()}"
        
        spanish_months = {
            1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril',
            5: 'mayo', 6: 'junio', 7: 'julio', 8: 'agosto',
            9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre'
        }
        
        weekly_header = f"del {start_week.day} de {spanish_months[start_week.month]} al {end_week.day} de {spanish_months[end_week.month]}"
        monthly_header = f"Acum del 1 de {spanish_months[month_start.month]} al {end_week.day} de {spanish_months[end_week.month]}"
        yearly_header = f"Acum del 1 de {spanish_months[year_start.month]} al {end_week.day} de {spanish_months[end_week.month]}"
        
        return {
            'table_data': table_data,
            'table_group_headers': [
                weekly_header,
                monthly_header,
                yearly_header,
                top_header
            ]
        }

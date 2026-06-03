import logging
from app.db.databricks_connection import DbConnection

class TimeSeriesRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def fetch_time_series_data(self, selected_id_kpis, selected_proceso, selected_sub_proceso, start_date, end_date, period_group):
        
        self.logger.info(f"Fechas solicitadas: {start_date} a {end_date}")
        self.logger.info(f"KPIS Solicitados: {selected_id_kpis}")
        # Construir la query base
        query = """
        select 
            fecha,
            id_kpi,
            tipo_dato,
            valor,
            id_kpi_visualizacion,
            unidad,
            grupo
        from mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
        where fecha between '{start_date}' and '{end_date}'
        """.format(start_date=start_date, end_date=end_date)

        # Agregar filtros adicionales
        if period_group == 'semanal':
            query += "and grupo = 'semanal'\n"
        elif period_group == 'mensual':
            query += "and grupo = 'mensual'\n"
        elif period_group == 'diario':
            query += "and grupo = 'diario'\n"
        
        if selected_id_kpis:
            kpis_included = "('" + "','".join(selected_id_kpis) + "')"
            query += f"and id_kpi in {kpis_included}\n"

        if selected_proceso and selected_proceso.strip():
            query += f"and proceso = '{selected_proceso}'\n"

        if selected_sub_proceso and selected_sub_proceso.strip():
            query += f"and sub_proceso = '{selected_sub_proceso}'\n"
        
        # Agregar el order by al final
        query += "order by fecha asc"
        
        try:
            cursor = self.db_connection.get_cursor()
            cursor.execute(query)
            df = cursor.fetchall_arrow().to_pandas()
            
            
            self.logger.info(f"Total de registros obtenidos: {len(df)}")
            if not df.empty:
                self.logger.info(f"Rango de fechas en datos: {df['fecha'].min()} a {df['fecha'].max()}")
            
            return df
        except Exception as e:
            self.logger.error(f"Error ejecutando query: {str(e)}")
            raise
        finally:
            cursor.close()
from app.utils.date_utils import get_yesterday, get_last_day_of_month
from app.databricks.config.cartas_de_control_queries import KPI_DATA_DF
from databricks import sql
from app.db.databricks_connection import DbConnection, retry_connection
import logging

class CartasDeControlRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def fetch_data_df(self, selected_id_kpi, selected_proceso, selected_sub_proceso,
                     selected_item, selected_sub_item, start_date, end_date):
        
        self.logger.info(f"Fechas solicitadas: {start_date} a {end_date}")
        
        # Construir la query base con UNION para datos diarios, semanales y mensuales
        query = """
        WITH datos_combinados AS (
            -- Datos Reales (diarios)
            SELECT 
                fecha,
                id_kpi,
                id_kpi_visualizacion,
                'Real' as tipo_dato,
                valor,
                unidad,
                proceso,
                sub_proceso,
                grupo
            FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
            WHERE fecha between '{start_date}' and '{end_date}'
            AND grupo = 'diario'
            AND tipo_dato = 'Real'

            UNION ALL

            -- Plan Mensual (ST)
            SELECT 
                fecha,
                id_kpi,
                id_kpi_visualizacion,
                tipo_dato,  -- Ya viene como 'St'
                valor,
                unidad,
                proceso,
                sub_proceso,
                'diario' as grupo
            FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
            WHERE fecha between '{start_date}' and '{end_date}'
            AND grupo = 'diario'
            AND tipo_dato = 'St'

            UNION ALL

            -- Plan Semanal (PS)
            SELECT 
                fecha,
                id_kpi,
                id_kpi_visualizacion,
                tipo_dato,  -- Ya viene como 'Ps'
                valor,
                unidad,
                proceso,
                sub_proceso,
                'diario' as grupo
            FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
            WHERE fecha between '{start_date}' and '{end_date}'
            AND grupo = 'diario'
            AND tipo_dato = 'Ps'
        )
        SELECT *
        FROM datos_combinados
        WHERE 1=1
        """.format(start_date=start_date, end_date=end_date)

        # Agregar filtros adicionales
        if selected_id_kpi:
            query += f"\nAND (id_kpi = '{selected_id_kpi}' OR id_kpi_visualizacion = '{selected_id_kpi}')"

        if selected_proceso and selected_proceso.strip():
            query += f"\nAND proceso = '{selected_proceso}'"

        if selected_sub_proceso and selected_sub_proceso.strip():
            query += f"\nAND sub_proceso = '{selected_sub_proceso}'"

        if selected_item and selected_item.strip():
            query += f"\nAND item = '{selected_item}'"

        if selected_sub_item and selected_sub_item.strip():
            query += f"\nAND sub_item = '{selected_sub_item}'"
        
        # Agregar el order by al final
        query += "\nORDER BY fecha asc"
        
        self.logger.debug(f"Query generada:\n{query}")
        
        print("QUERY")
        print("QUERY")
        print("QUERY")
        print("QUERY")
        print("QUERY")
        print(query)
        
        try:
            cursor = self.db_connection.get_cursor()
            cursor.execute(query)
            df = cursor.fetchall_arrow().to_pandas()
            
            self.logger.info(f"Total de registros obtenidos: {len(df)}")
            if not df.empty:
                self.logger.info(f"Rango de fechas en datos: {df['fecha'].min()} a {df['fecha'].max()}")
                self.logger.info(f"Distribución por grupo:\n{df['grupo'].value_counts()}")
                self.logger.info(f"Tipos de datos:\n{df['tipo_dato'].value_counts()}")
            
            return df
        except Exception as e:
            self.logger.error(f"Error ejecutando query: {str(e)}")
            raise
        finally:
            cursor.close()
    

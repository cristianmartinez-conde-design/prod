from app.config import Config
from app.utils.date_utils import get_yesterday, get_last_day_of_month, get_home_relative_date, get_end_of_month, get_end_of_year
from app.databricks.config.home_queries import SECURITY_QUERY, TABLE_GENERAL_QUERY # TABLE_MLP_QUERY, TABLE_CEN_QUERY, TABLE_ANT_QUERY, TABLE_CMZ_QUERY, TEST_QUERY_TABLE, GENERAL_TABLE_QUERY, KPI_CARDS_QUERY,  KPI_CARD_AMSA_QUERY, KPI_CARD_MLP_QUERY, KPI_CARD_CEN_QUERY, KPI_CARD_ANT_QUERY, KPI_CARD_CMZ_QUERY,
from databricks import sql
from app.db.databricks_connection import DbConnection, retry_connection
import pandas as pd
from datetime import datetime
import pytz

class HomeRepository:
    def __init__(self):
        self.db_connection = DbConnection()

        self.kpi_general_amsa = [
            'EXTRACCION_MINA',
            'PLANTA_CONCENTRADORA_TRATAMIENTO',
            'PLANTA_CONCENTRADORA_LEY_CU',
            'PLANTA_CONCENTRADORA_RECUPERACION_CU',
            'PLANTA_CONCENTRADORA_CU_FINO_PRODUCIDO',
            'PUERTO_CU_FINO_FILTRADO_PAGABLE'
        ]

    @retry_connection(max_attempts=3, delay=1)
    def fetch_security_data(self):
        cursor = self.db_connection.get_cursor()
        try:
            cursor.execute(SECURITY_QUERY)
            df = cursor.fetchall_arrow().to_pandas()
            return df
        finally:
            cursor.close()

    def get_last_update_date(self):
        """
        Obtiene la fecha de la última actualización de datos en hora chilena.
        """
        cursor = self.db_connection.get_cursor()
        try:
            query = """
                DESCRIBE HISTORY delta.`/mnt/provisioning/amsa/vpst/reportabilidad/plataforma/cross/input_data_reportes_cross_data_vpst`
                LIMIT 1
            """
            cursor.execute(query)
            result = cursor.fetchall_arrow().to_pandas()
            
            if result.empty or pd.isna(result['timestamp'].iloc[0]):
                return None
                
            # Obtener el timestamp (asumimos que viene como datetime con tz UTC)
            ts_utc = result['timestamp'].iloc[0]
            
            # Convertir a zona horaria de Chile (America/Santiago)
            tz_chile = pytz.timezone('America/Santiago')
            ts_chile = ts_utc.astimezone(tz_chile)
            
            # Formatear como string
            last_update = ts_chile.strftime('%d-%m-%Y %H:%M:%S')
            
            return last_update
        except Exception as e:
            return None
        finally:
            cursor.close()

    def get_general_table_amsa(self):
        # yesterday = get_yesterday()
        yesterday = get_home_relative_date()
        end_of_month = get_end_of_month()
        end_of_year = get_end_of_year()
        kpi_list = ", ".join([f"'{kpi}'" for kpi in self.kpi_general_amsa])

        query = TABLE_GENERAL_QUERY.format(
            yesterday_date=yesterday.strftime('%Y-%m-%d'),
            end_of_month_date=end_of_month.strftime('%Y-%m-%d'),
            end_of_year_date=end_of_year.strftime('%Y-%m-%d'),
            kpi_amsa_list=kpi_list,
        )

        cursor = self.db_connection.get_cursor()
        try:
            cursor.execute(query)
            df = cursor.fetchall_arrow().to_pandas()

            # 🔍 DEBUG: Verifica que los datos sean correctos en Pandas
            # print("Ejemplo de kpi_nombre_grafico:")
            # print(df['kpi_nombre_grafico'].dropna().unique())

            return df

        except Exception as e:
            import traceback
            traceback.print_exc()
            return pd.DataFrame()

        finally:
            cursor.close()
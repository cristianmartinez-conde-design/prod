# app/databricks/repositories/projections_repository.py

from typing import Optional, TYPE_CHECKING
from datetime import date, timedelta
import pandas as pd

from app.utils.date_utils import get_start_of_year, get_end_of_month,get_end_of_year
from app.databricks.config.weekly_report_queries import WEEKLY_REPORT_DATA_QUERY, WEEKLY_BALANCE_LIBRO_MTDCB_QUERY
from app.db.databricks_connection import DbConnection

if TYPE_CHECKING:
    from app.db.cosmos_db_client import CosmosDBClient  # solo hinting

class ProjectionsRepository:
    def __init__(self, cosmos_client: Optional['CosmosDBClient'] = None):
        # conexión propia (NO dependemos de HomeRepository)
        self.db_connection = DbConnection()
        self.cosmos = cosmos_client
        # print("[PVRL][repo] INIT ProjectionsRepository: DbConnection OK", flush=True)

    def _get_cursor(self):
        return self.db_connection.get_cursor()

    def get_timeseries_all_levels(self, kpi_ids, year: int) -> pd.DataFrame:
        if not kpi_ids:
            # print("[PVRL][repo] kpi_ids vacío", flush=True)
            return pd.DataFrame(columns=["id_kpi","d","plan_reporte","nivel_reporte","valor"])

        kpi_list_sql = ", ".join([f"'{k}'" for k in kpi_ids])
        start_of_year = get_start_of_year()
        end_of_month  = get_end_of_month()
        end_of_year = get_end_of_year()


        query = WEEKLY_REPORT_DATA_QUERY.format(
            kpi_list=kpi_list_sql,
            start_of_year=start_of_year.strftime('%Y-%m-%d'),
            end_of_month=end_of_year.strftime('%Y-%m-%d'),
        )

        cur = self._get_cursor()
        try:
            cur.execute(query)
            df = cur.fetchall_arrow().to_pandas()
        finally:
            cur.close()

        if df is None or df.empty:
            # print("[PVRL][repo] DF vacío desde SQL", flush=True)
            return pd.DataFrame(columns=["id_kpi","d","plan_reporte","nivel_reporte","valor"])

        df = df.copy()
        df["d"] = pd.to_datetime(df["d"]).dt.date
        df["plan_reporte"] = df["plan_reporte"].astype(str).str.upper()
        df["nivel_reporte"] = df["nivel_reporte"].astype(str).str.upper()
        df["valor"] = pd.to_numeric(df["valor"], errors="coerce")

        for lvl in ("DAY","MTD","YTD"):
            sub = df[df["nivel_reporte"]==lvl]

        return df

    def get_overrides_day(self, target_date: date) -> pd.DataFrame:
        # si no se inyectó cliente cosmos, devolvemos DF vacío sin romper
        if self.cosmos is None:
            return pd.DataFrame(columns=["id_kpi","plan_reporte","valor","d"])

        try:
            container = self.cosmos.product_container  # ajusta si tu contenedor se llama distinto
            query = """
            SELECT c.id_kpi, c.plan_reporte, c.valor, c.date
            FROM c
            WHERE c.scope = 'DAY'
              AND c.plan_reporte IN ('REAL','PM')
              AND c.date = @d
            """
            params = [{"name":"@d","value": target_date.strftime("%Y-%m-%d")}]
            rows = list(container.query_items(query=query, parameters=params, enable_cross_partition_query=True))
            if not rows:
                return pd.DataFrame(columns=["id_kpi","plan_reporte","valor","d"])
            df = pd.DataFrame(rows)
            df["plan_reporte"] = df["plan_reporte"].astype(str).str.upper()
            df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
            df["d"] = pd.to_datetime(df["date"]).dt.date
            return df[["id_kpi","plan_reporte","valor","d"]]
        except Exception as e:
            return pd.DataFrame(columns=["id_kpi","plan_reporte","valor","d"])

    def get_balance_libro_mtdcb(self, kpi_ids, year: int) -> pd.DataFrame:
        """
        Trae MTDCB para REAL y BUDGET desde 'input_data_reportes_balance_libro_historico'.
        """
        if not kpi_ids:
            # print("[PVRL][repo][MTDCB] kpi_ids vacío", flush=True)
            return pd.DataFrame(columns=["id_kpi","d","plan_reporte","nivel_reporte","valor"])

        kpi_list_sql = ", ".join([f"'{k}'" for k in kpi_ids])
        start_of_year = get_start_of_year()
        end_of_month  = get_end_of_month()
        end_of_year = get_end_of_year()

        query = WEEKLY_BALANCE_LIBRO_MTDCB_QUERY.format(
            kpi_list=kpi_list_sql,
            start_of_year=start_of_year.strftime('%Y-%m-%d'),
            end_of_month=end_of_year.strftime('%Y-%m-%d'),
        )

        cur = self._get_cursor()
        try:
            cur.execute(query)
            df = cur.fetchall_arrow().to_pandas()
        finally:
            cur.close()

        if df is None or df.empty:
            # print("[PVRL][repo][MTDCB] DF vacío desde SQL", flush=True)
            return pd.DataFrame(columns=["id_kpi","d","plan_reporte","nivel_reporte","valor"])

        df = df.copy()
        df["d"] = pd.to_datetime(df["d"]).dt.date
        df["plan_reporte"] = df["plan_reporte"].astype(str).str.upper()
        df["nivel_reporte"] = df["nivel_reporte"].astype(str).str.upper()
        df["valor"] = pd.to_numeric(df["valor"], errors="coerce")

        sub = df[df["nivel_reporte"]=="MTDCB"]

        return df
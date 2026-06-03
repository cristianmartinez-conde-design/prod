from app.db.databricks_connection import DbConnection
import logging
import pandas as pd
from datetime import datetime

class PivotTableRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def fetch_real_vs_plan_data(self, kpis, start_date, end_date, proceso=None, subproceso=None):
        """
        Obtiene datos Real vs Plan para los KPIs seleccionados
        """
        try:
            # Asegurarnos que las fechas estén en el formato correcto
            if isinstance(start_date, datetime):
                start_date = start_date.strftime('%Y-%m-%d')
            if isinstance(end_date, datetime):
                end_date = end_date.strftime('%Y-%m-%d')

            query = """
            WITH datos_diarios AS (
                SELECT 
                    CAST(fecha AS DATE) as fecha,
                    id_kpi,
                    id_kpi_visualizacion,
                    tipo_dato,
                    CAST(valor AS FLOAT) as valor,
                    unidad,
                    proceso,
                    sub_proceso
                FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
                WHERE fecha BETWEEN DATEADD(day, -1, '{start_date}') AND '{end_date}'  -- Agregamos un día extra al inicio
                AND tipo_dato IN ('Real', 'St', 'Ps')
                AND grupo = 'diario'
                AND id_kpi IN ({kpi_list})
                AND fecha <= CURRENT_DATE - 1  -- Solo hasta ayer
            )
            SELECT 
                fecha,
                id_kpi,
                id_kpi_visualizacion,
                MAX(CASE WHEN tipo_dato = 'Real' THEN valor END) as real,
                MAX(CASE WHEN tipo_dato IN ('St', 'Ps') THEN valor END) as plan,
                MAX(unidad) as unidad,
                MAX(proceso) as proceso,
                MAX(sub_proceso) as sub_proceso
            FROM datos_diarios
            WHERE 1=1
            {proceso_filter}
            {subproceso_filter}
            GROUP BY fecha, id_kpi, id_kpi_visualizacion
            ORDER BY fecha ASC, id_kpi
            """.format(
                start_date=start_date,
                end_date=end_date,
                kpi_list=",".join(f"'{kpi}'" for kpi in kpis),
                proceso_filter=f"AND proceso = '{proceso}'" if proceso else "",
                subproceso_filter=f"AND sub_proceso = '{subproceso}'" if subproceso else ""
            )
            
            cursor = self.db_connection.get_cursor()
            cursor.execute(query)
            df = cursor.fetchall_arrow().to_pandas()
            
            if not df.empty and 'fecha' in df.columns:
                df['fecha'] = pd.to_datetime(df['fecha']).dt.date
            
            self.logger.info(f"Datos obtenidos para Real vs Plan: {len(df)} registros")
            return df
            
        except Exception as e:
            self.logger.error(f"Error ejecutando query Real vs Plan: {str(e)}")
            raise
        finally:
            if 'cursor' in locals():
                cursor.close()

    def fetch_wtd_mtd_ytd_data(self, kpis, proceso=None, subproceso=None):
        """
        Obtiene datos Diaria/WTD/MTD para los KPIs seleccionados
        """
        try:
            query = """
            WITH datos_base AS (
                SELECT 
                    id_kpi,
                    id_kpi_visualizacion,
                    unidad,
                    proceso,
                    sub_proceso,
                    tipo_dato,
                    CASE 
                        WHEN grupo = 'diario' THEN 'daily'
                        WHEN grupo = 'semanal' THEN 'wtd'
                        WHEN grupo = 'mensual' THEN 'mtd'
                        ELSE grupo 
                    END as grupo,
                    CAST(valor AS FLOAT) as valor,
                    fecha
                FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
                WHERE id_kpi IN ({kpi_list})
                AND (
                    -- Para datos diarios (últimos 7 días para tendencia)
                    (grupo = 'diario' AND fecha >= DATEADD(day, -7, CURRENT_DATE) AND fecha <= CURRENT_DATE - 1)
                    -- Para WTD
                    OR (grupo = 'semanal' AND fecha >= DATEADD(day, -7, CURRENT_DATE))
                    -- Para MTD
                    OR (grupo = 'mensual' AND fecha >= DATE_TRUNC('month', CURRENT_DATE))
                )
                AND tipo_dato IN ('Real', 'St', 'Ps')
            )
            SELECT *
            FROM datos_base
            WHERE 1=1
            {proceso_filter}
            {subproceso_filter}
            ORDER BY fecha ASC
            """.format(
                kpi_list=",".join(f"'{kpi}'" for kpi in kpis),
                proceso_filter=f"AND proceso = '{proceso}'" if proceso else "",
                subproceso_filter=f"AND sub_proceso = '{subproceso}'" if subproceso else ""
            )
            
            cursor = self.db_connection.get_cursor()
            cursor.execute(query)
            return cursor.fetchall_arrow().to_pandas()
            
        except Exception as e:
            self.logger.error(f"Error ejecutando query Diaria/WTD/MTD: {str(e)}")
            raise 
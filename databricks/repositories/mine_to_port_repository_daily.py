from app.utils.date_utils import get_yesterday, get_today
from databricks import sql
from app.db.databricks_connection import DbConnection
import logging
import pandas as pd
from datetime import datetime, timedelta

class MineToPortRepositoryDaily:
    """Repositorio para obtener datos del reporte Mine to Port"""
    
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)
        
    def get_daily_value(self):        
        
        query = f"""
            select 
                date
                ,fecha
                ,region
                ,cast(t as int) as t
                ,cast(fino_h as decimal(10,2)) as fino_h
                ,cast(cu as decimal(10,2)) as cu
                ,cast(mo as decimal(10,2)) as mo
                ,cast(fe as decimal(10,2)) as fe
                ,cast(ley_c as decimal(10,2)) as ley_c
                ,cast(rec as decimal(10,2)) as rec
                ,cast(rec_g as decimal(10,2)) as rec_g
                ,cast(concal as int) as concal
                ,cast(as as decimal(10,2)) as as
                ,cast(calcio as decimal(10,2)) as calcio
                ,cast(pirita as decimal(10,2)) as pirita
                ,cast(f80 as decimal(10,2)) as f80
                ,cast(min_duros as int) as min_duros
                ,cast(min_blandos as int) as min_blandos
                ,cast(rendimiento_modelo as int) as rendimiento_modelo
                ,cast(axb as decimal(10,2)) as axb
                ,cast(p80 as decimal(10,2)) as p80
                ,cast(cus_cut as decimal(10,2)) as cus_cut
                ,turno
                ,cast(porc_min_duros as decimal(10,2)) as porc_min_duros
                ,cast(consumo_cal_h as decimal(10,2)) as consumo_cal_h
            from mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_mtp_ppi
            where fecha = (select max(fecha) from mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_mtp_ppi)
            order by turno, region asc;       
        """
        
        try:
            cursor = self.db_connection.get_cursor()
            cursor.execute(query)
            
            df = cursor.fetchall_arrow().to_pandas()

            df_turno_a = df[df['turno'].isin(['a'])]
            df_turno_b = df[df['turno'].isin(['b'])]
            df_turno_total = df[df['turno'].isin(['total'])]
           
            return df_turno_a, df_turno_b, df_turno_total
        
        except Exception as e:
            raise
        finally:
            if cursor:
                cursor.close()
from app.databricks.repositories.oee_report_repository import OeeReportRepository
from app.utils.date_utils import getWeekForWeeklyReport
from datetime import datetime, timedelta

class OeeReportService:
    
    def __init__(self):
        self.repository = OeeReportRepository()
        
    def get_oee_report_data(self, fecha_actual):  
        
        print("ingreso en get_oee_srvice_data")    
        
        df_merged = self.repository.get_oee_report_data(fecha_actual)
        
        df_transporte = df_merged[df_merged['id_kpi'].isin(['DISPONIBILIDAD_FISICA_CAEX', 'UEBD_CAEX', 'RENDIMIENTO_CAEX'])]        
        df_chancado = df_merged[df_merged['id_kpi'].isin(['DISPONIBILIDAD_FISICA_CHANCADO', 'UEBD_CHANCADO', 'RENDIMIENTO_CHANCADO'])]        
        df_planta = df_merged[df_merged['id_kpi'].isin(['PLANTA_CONCENTRADORA_TRATAMIENTO','RENDIMIENTO', 'COEFICIENTE_DE_MARCHA', 'PLANTA_CONCENTRADORA_RECUPERACION_CU', 'LEY_CONCENTRADO_CU'])]

        return df_transporte, df_chancado, df_planta
    
    def get_adherencia_geometrica(self, mes=None, semana=None):
        from app.databricks.connection import spark  # Ajusta el import según tu proyecto

        query = "SELECT * FROM amsa_provisioning.reportabilidad_data_entry_adherencia_geometrica"
        filtros = []
        if mes:
            filtros.append(f"mes = '{mes}'")
        if semana:
            filtros.append(f"semana = '{semana}'")
        if filtros:
            query += " WHERE " + " AND ".join(filtros)

        df = spark.sql(query).toPandas()
        return df





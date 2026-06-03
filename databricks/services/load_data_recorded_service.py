from app.databricks.repositories.load_data_recorded_repository import ValueLoadRecordedData
import logging
import traceback
import pandas as pd
import os
import datetime

class LoadDataRecordedService:
    def __init__(self):
        self.repository = ValueLoadRecordedData()
        self.logger = logging.getLogger(__name__)

    def get_load_recorded_data(self):
        try:
            # Obtener la fecha y hora actual para la constante (con formato 'YYYY-MM-DD HH:MM:SS')
            fecha_actualizacion = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            df = self.repository.load_data_recorded_df()
            
            # Ordenar los datos por las columnas especificadas
            df = df.sort_values(
                by=[
                    'proceso', 'sub_proceso', 'item',  
                    'tipo_planificacion', 'tag', 'id_kpi_visualizacion','equipo'
                ],
                ascending=True
            )            
          
            # Convertir None o NaN a null para el archivo JS
            df = df.where(pd.notnull(df), None)
            
            kpi_recorded_data = df.to_dict(orient='records')
            
            # Crear la constante 'fecha_actualizacion' con fecha y hora
            js_content = "const fecha_actualizacion = '" + fecha_actualizacion + "';\n"
            js_content += "const kpiData = [\n"
            
            for record in kpi_recorded_data:
                js_content += "    {\n"
                for key, value in record.items():
                    if value is None:
                        js_content += f'        {key}: null,\n'
                    elif isinstance(value, str):
                        js_content += f'        {key}: "{value}",\n'
                    else:
                        js_content += f'        {key}: {value},\n'
                
                js_content = js_content.rstrip(',\n') + "\n"
                js_content += "    },\n"
            
            js_content = js_content.rstrip(',\n') + "\n"
            js_content += "];\n"
            js_content += "\nif (typeof window !== 'undefined') {\n"
            js_content += "    window.kpiData = kpiData;\n"
            js_content += "}\n"
            
            # Crear el directorio si no existe
            dir_path = os.path.join('app', 'static', 'js', 'data')
            os.makedirs(dir_path, exist_ok=True)
            
            # Ruta completa al archivo
            file_path = os.path.join(dir_path, 'kpi_recorded_data.js')
            
            # Eliminar el archivo previamente si existe
            if os.path.exists(file_path):
                os.remove(file_path)
                self.logger.info(f"Archivo 'kpi_recorded_data.js' eliminado previamente.")
            
            # Escribir el nuevo contenido en el archivo
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(js_content)

        except Exception as e:
            self.logger.error(f"Error al guardar el archivo kpi_recorded_data.js: {str(e)}")
            self.logger.error(traceback.format_exc())

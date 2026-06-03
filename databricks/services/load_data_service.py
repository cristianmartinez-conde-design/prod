from app.databricks.repositories.load_data_repository import ValueLoadData
import logging
import traceback
import pandas as pd
import os
import datetime

class LoadDataService:
    def __init__(self):
        self.repository = ValueLoadData()
        self.logger = logging.getLogger(__name__)

    def get_load_data(self):
        try:
            # Obtener la fecha y hora actual para la constante (con formato 'YYYY-MM-DD HH:MM:SS')
            fecha_actualizacion = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            df = self.repository.load_data_df()
            
            # Ordenar los datos por las columnas especificadas
            df = df.sort_values(
                by=[
                    'id_kpi'
                    ,'id_kpi_visualizacion'
                    ,'certificacion_final'
                    ,'comentario_certificacion'
                    ,'nombre_fabrica'
                    ,'tag'
                    ,'nombre_propuesto'
                    ,'temporalidad'
                    ,'tipo_planificacion'
                    ,'proceso'
                    ,'sub_proceso'
                    ,'item'
                    ,'sub_item'
                    ,'nombre_visualizacion'
                    ,'comentarios'
                    ,'equipo'
                    ,'validacion_criterio_experto'
                    ,'unidad_de_medida'
                    ,'dominio'
                    ,'descripcion'
                    ,'formula'
                    ,'sistema_fuente'
                    ,'responsable'
                    ,'tag_real'
                    ,'tag_real_reemplazo'
                    ,'tag_plan_semanal'
                    ,'tag_plan_mensual'
                    ,'query'
                ],
                ascending=True
            )
            
            # Asegurarnos de que la columna 'certificacion_final' sea de tipo entero
            if 'certificacion_final' in df.columns:
                df['certificacion_final'] = df['certificacion_final'].fillna(0).astype(int)
            
            # Convertir None o NaN a null para el archivo JS
            df = df.where(pd.notnull(df), None)
            
            kpi_data = df.to_dict(orient='records')
            
            # Crear la constante 'fecha_actualizacion' con fecha y hora
            js_content = "const fecha_actualizacion = '" + fecha_actualizacion + "';\n"
            js_content += "const kpiData = [\n"
            
            for record in kpi_data:
                js_content += "    {\n"
                for key, value in record.items():
                    if key == 'query':  # Comprobar si es la columna 'query'
                        if value is not None:
                            # Eliminar saltos de línea y otros caracteres no deseados en 'query'
                            value = str(value).replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
                        js_content += f'        {key}: "{value}",\n'
                    elif value is None:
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
            file_path = os.path.join(dir_path, 'kpi_data.js')
            
            # Eliminar el archivo previamente si existe
            if os.path.exists(file_path):
                os.remove(file_path)
                self.logger.info(f"Archivo 'kpi_data.js' eliminado previamente.")
            
            # Escribir el nuevo contenido en el archivo
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(js_content)

        except Exception as e:
            self.logger.error(f"Error al guardar el archivo kpi_data.js: {str(e)}")
            self.logger.error(traceback.format_exc())

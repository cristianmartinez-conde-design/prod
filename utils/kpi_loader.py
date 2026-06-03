import json
import os

def load_kpis():
    """Carga los KPIs desde el archivo kpi_data_series_time.js"""
    try:
        # Obtener la ruta del archivo kpi_data_series_time.js
        current_dir = os.path.dirname(os.path.abspath(__file__))
        kpi_file = os.path.join(current_dir, '..', 'static', 'js', 'data', 'kpi_data_series_time.js')
        
        # Leer el archivo
        with open(kpi_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Extraer solo el array de KPIs
        start = content.find('[')
        end = content.rfind(']') + 1
        kpi_array = content[start:end]
        
        # Convertir a JSON y cargar
        kpis = json.loads(kpi_array)
        
        # Convertir al formato necesario
        formatted_kpis = []
        for kpi in kpis:
            formatted_kpis.append({
                'id': kpi['id_kpi'],
                'name': kpi['id_kpi_visualizacion'],
                'proceso': kpi['proceso'],
                'sub_proceso': kpi['sub_proceso'],
                'certificacion': kpi['certificacion_final']
            })
            
        return formatted_kpis
        
    except Exception as e:
        print(f"Error cargando KPIs: {str(e)}")
        return [] 
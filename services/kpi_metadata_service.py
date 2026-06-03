from typing import Dict
from app.databricks.services.home_service import HomeService

def get_kpi_metadata() -> Dict:
    """
    Obtiene la metadata de los KPIs para configuración del dashboard
    """
    # Obtener datos del servicio de Home
    home_service = HomeService()
    data = home_service.get_kpi_metadata()
    
    # Procesar metadata
    metadata = {
        'kpis': data.get('kpis', []),
        'procesos': data.get('procesos', []),
        'subprocesos': data.get('subprocesos', []),
        'items': data.get('items', []),
        'subitems': data.get('subitems', []),
        'config': data.get('config', {})
    }
    
    return metadata 
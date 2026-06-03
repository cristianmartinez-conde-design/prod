from datetime import datetime

class Presentation:
    """Modelo para presentaciones"""
    def __init__(self, data=None):
        data = data or {}
        self.id = data.get('id')
        self.title = data.get('title', 'Nueva Presentación')
        self.slides = data.get('slides', [])
        self.created_at = data.get('created_at', datetime.utcnow().isoformat())
        self.updated_at = data.get('updated_at', datetime.utcnow().isoformat())
        self.user_id = data.get('user_id')
        self.type = 'presentation'  # Para identificar el tipo de documento en Cosmos

    def to_dict(self):
        """Convierte el objeto a un diccionario para Cosmos"""
        return {
            'id': self.id,
            'title': self.title,
            'slides': self.slides,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'user_id': self.user_id,
            'type': self.type
        }

    @staticmethod
    def from_dict(data):
        """Crea una instancia desde un diccionario de Cosmos"""
        return Presentation(data)

class Visualization:
    """Modelo para visualizaciones"""
    def __init__(self, data=None):
        data = data or {}
        self.id = data.get('id')
        self.name = data.get('name')
        self.type = data.get('type')
        self.config = data.get('config', {})
        self.created_at = data.get('created_at', datetime.utcnow().isoformat())
        self.updated_at = data.get('updated_at', datetime.utcnow().isoformat())
        self.user_id = data.get('user_id')
        self.doc_type = 'visualization'  # Para identificar el tipo de documento en Cosmos

    def to_dict(self):
        """Convierte el objeto a un diccionario para Cosmos"""
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'config': self.config,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'user_id': self.user_id,
            'type': self.doc_type
        }

    @staticmethod
    def from_dict(data):
        """Crea una instancia desde un diccionario de Cosmos"""
        return Visualization(data)

class ControlChart:
    """Modelo para cartas de control"""
    def __init__(self, data=None):
        data = data or {}
        self.id = data.get('id')
        self.name = data.get('name', 'Nueva Carta de Control')
        self.type = 'control_chart'
        self.folder = data.get('folder', 'General')  # Carpeta por defecto
        self.kpi = data.get('kpi')
        self.description = data.get('description', '')
        self.created_at = data.get('created_at', datetime.utcnow().isoformat())
        self.updated_at = data.get('updated_at', datetime.utcnow().isoformat())
        self.user_id = data.get('user_id')
        self.created_by = data.get('created_by')
        self.charts = {
            'periodoA': data.get('charts', {}).get('periodoA'),
            'periodoB': data.get('charts', {}).get('periodoB'),
            'estadisticas': data.get('charts', {}).get('estadisticas')
        }
        self.config = {
            'periodoA': data.get('config', {}).get('periodoA'),
            'periodoB': data.get('config', {}).get('periodoB'),
            'criterios': data.get('config', {}).get('criterios'),
            'apariencia': data.get('config', {}).get('apariencia')
        }

    def to_dict(self):
        """Convierte el objeto a un diccionario para Cosmos"""
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'folder': self.folder,
            'kpi': self.kpi,
            'description': self.description,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'user_id': self.user_id,
            'created_by': self.created_by,
            'charts': self.charts,
            'config': self.config
        }

    @staticmethod
    def from_dict(data):
        """Crea una instancia desde un diccionario de Cosmos"""
        return ControlChart(data)

class SavedControlChart:
    """Modelo para cartas de control guardadas"""
    def __init__(self, data=None):
        data = data or {}
        self.id = data.get('id')
        self.title = data.get('title', 'Nueva Carta de Control')
        self.description = data.get('description', '')
        self.kpi = data.get('kpi')
        self.chart_image = data.get('chart_image')
        self.created_at = data.get('created_at', datetime.utcnow().isoformat())
        self.updated_at = data.get('updated_at', datetime.utcnow().isoformat())
        self.user_id = data.get('user_id')
        self.type = 'saved_control_chart'  # Para identificar el tipo de documento en Cosmos

    def to_dict(self):
        """Convierte el objeto a un diccionario para Cosmos"""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'kpi': self.kpi,
            'chart_image': self.chart_image,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'user_id': self.user_id,
            'type': self.type
        }

    @staticmethod
    def from_dict(data):
        """Crea una instancia desde un diccionario de Cosmos"""
        return SavedControlChart(data)

class SavedTimeSeries:
    """Modelo para series de tiempo guardadas"""
    def __init__(self, data=None):
        data = data or {}
        self.id = data.get('id')
        self.title = data.get('title', 'Nueva Serie de Tiempo')
        self.description = data.get('description', '')
        self.kpis = data.get('kpis', [])  # Lista de KPIs incluidos
        self.created_at = data.get('created_at', datetime.utcnow().isoformat())
        self.updated_at = data.get('updated_at', datetime.utcnow().isoformat())
        self.user_id = data.get('user_id')
        self.type = 'time_series'  # Para identificar el tipo de documento en Cosmos

    def to_dict(self):
        """Convierte el objeto a un diccionario para Cosmos"""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'kpis': self.kpis,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'user_id': self.user_id,
            'type': self.type
        }

    @staticmethod
    def from_dict(data):
        """Crea una instancia desde un diccionario de Cosmos"""
        return SavedTimeSeries(data)

class SavedTrueData:
    """Modelo para datos de streaming guardados"""
    def __init__(self, data=None):
        data = data or {}
        self.id = data.get('id')
        self.title = data.get('title', 'Nuevo Data Streaming')
        self.description = data.get('description', '')
        self.kpis = data.get('kpis', [])  # Lista de KPIs incluidos
        self.created_at = data.get('created_at', datetime.utcnow().isoformat())
        self.updated_at = data.get('updated_at', datetime.utcnow().isoformat())
        self.user_id = data.get('user_id')
        self.type = 'true_data'  # Para identificar el tipo de documento en Cosmos

    def to_dict(self):
        """Convierte el objeto a un diccionario para Cosmos"""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'kpis': self.kpis,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'user_id': self.user_id,
            'type': self.type
        }

    @staticmethod
    def from_dict(data):
        """Crea una instancia desde un diccionario de Cosmos"""
        return SavedTrueData(data) 
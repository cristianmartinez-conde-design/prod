from datetime import datetime

class KPI:
    """Modelo para representar un KPI (Key Performance Indicator)"""
    
    def __init__(self, id=None, name=None, description=None, process=None, subprocess=None, 
                 unit=None, target=None, upper_limit=None, lower_limit=None, 
                 created_at=None, updated_at=None):
        """
        Inicializa un nuevo KPI
        
        Args:
            id (str): Identificador único del KPI
            name (str): Nombre del KPI
            description (str): Descripción del KPI
            process (str): Proceso al que pertenece el KPI
            subprocess (str): Subproceso al que pertenece el KPI
            unit (str): Unidad de medida del KPI
            target (float): Valor objetivo del KPI
            upper_limit (float): Límite superior del KPI
            lower_limit (float): Límite inferior del KPI
            created_at (datetime): Fecha de creación
            updated_at (datetime): Fecha de última actualización
        """
        self.id = id
        self.name = name
        self.description = description
        self.process = process
        self.subprocess = subprocess
        self.unit = unit
        self.target = target
        self.upper_limit = upper_limit
        self.lower_limit = lower_limit
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()

    def to_dict(self):
        """Convierte el KPI a un diccionario"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'process': self.process,
            'subprocess': self.subprocess,
            'unit': self.unit,
            'target': self.target,
            'upper_limit': self.upper_limit,
            'lower_limit': self.lower_limit,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    @staticmethod
    def from_dict(data):
        """
        Crea una instancia de KPI desde un diccionario
        
        Args:
            data (dict): Diccionario con los datos del KPI
            
        Returns:
            KPI: Nueva instancia de KPI
        """
        return KPI(
            id=data.get('id'),
            name=data.get('name'),
            description=data.get('description'),
            process=data.get('process'),
            subprocess=data.get('subprocess'),
            unit=data.get('unit'),
            target=data.get('target'),
            upper_limit=data.get('upper_limit'),
            lower_limit=data.get('lower_limit'),
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else None,
            updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else None
        )

    def validate(self):
        """Valida que el KPI tenga los campos requeridos"""
        required_fields = ['id', 'name', 'unit', 'process', 'subprocess']
        for field in required_fields:
            if not getattr(self, field):
                return False
        return True

    def get_full_name(self):
        """Obtiene el nombre completo del KPI incluyendo proceso y subproceso"""
        parts = [self.process, self.subprocess, self.name]
        return ' - '.join(filter(None, parts))

    def get_path(self):
        """Obtiene la ruta jerárquica del KPI"""
        parts = [self.process, self.subprocess, self.item, self.sub_item]
        return '/'.join(filter(None, parts))

    def has_limits(self):
        """Verifica si el KPI tiene límites definidos"""
        return any(value is not None for value in self.limites.values())

    def is_certified(self):
        """Verifica si el KPI está certificado"""
        return self.certificacion >= 2

    def is_percentage(self):
        """Verifica si el KPI es un porcentaje"""
        return self.unit == '%' 
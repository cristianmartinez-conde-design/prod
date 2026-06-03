class ColumnConfig:
    """Modelo de configuración de visibilidad de columnas"""
    def __init__(self, table, column_name, visible=True):
        self.table = table
        self.column_name = column_name
        self.visible = visible

    @classmethod
    def from_dict(cls, data):
        return cls(
            table=data.get('table'),
            column_name=data.get('column_name'),
            visible=data.get('visible', True)
        )

    def to_dict(self):
        return {
            'id': f"{self.table}_{self.column_name}",  # ID único
            'table': self.table,
            'column_name': self.column_name,
            'visible': self.visible,
            'type': 'config'
        }

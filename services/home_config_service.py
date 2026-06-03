from flask import current_app, has_app_context
from ..models.home_config import ColumnConfig

class ConfigService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ConfigService, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance

    def __init__(self):
        if not self.initialized:
            if not has_app_context():
                raise RuntimeError("ConfigService requiere contexto de aplicación Flask.")
            try:
                self.cosmos_client = current_app.cosmos_client
                self.database = self.cosmos_client.get_database_client(current_app.config['DATABASE_NAME'])
                self.container = self.database.get_container_client('config_home')
                self.initialized = True
            except Exception as e:
                current_app.logger.error(f"Error inicializando ConfigService: {e}")
                self.container = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = ConfigService()
        return cls._instance

    def get_columns(self, table):
        """Obtiene la visibilidad de todas las columnas de una tabla"""
        if not self.container:
            return []
        query = "SELECT * FROM c WHERE c.table = @table AND c.type = 'config'"
        parameters = [{"name": "@table", "value": table}]
        items = list(self.container.query_items(query=query, parameters=parameters, enable_cross_partition_query=True))
        return [ColumnConfig.from_dict(i) for i in items]

    def save_columns(self, table, columns):
        """Guarda la visibilidad de columnas"""
        if not self.container:
            return False
        for col_name, visible in columns.items():
            cfg = ColumnConfig(table=table, column_name=col_name, visible=visible)
            try:
                self.container.upsert_item(cfg.to_dict())
            except Exception as e:
                current_app.logger.warning(f"Fallo al guardar configuración columna {col_name}: {e}")
        return True

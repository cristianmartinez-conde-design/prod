from flask import current_app, has_app_context
from ..models.home_config import ColumnConfig
from datetime import datetime

class HomeValidationervice:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(HomeValidationervice, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance

    def __init__(self):
        if not self.initialized:
            if not has_app_context():
                raise RuntimeError("HomeValidationervice requiere contexto de aplicación Flask.")
            try:
                self.cosmos_client = current_app.cosmos_client
                self.database = self.cosmos_client.get_database_client(current_app.config['DATABASE_NAME'])
                self.container = self.database.get_container_client('cia_data_validation')
                self.initialized = True
            except Exception as e:
                current_app.logger.error(f"Error inicializando HomeValidationervice: {e}")
                self.container = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = HomeValidationervice()
        return cls._instance

    def get_columns(self, table):
        """Obtiene la visibilidad de todas las columnas de una tabla"""
        if not self.container:
            return []
        query = "SELECT * FROM c WHERE c.table = @table AND c.type = 'config'"
        parameters = [{"name": "@table", "value": table}]
        items = list(self.container.query_items(query=query, parameters=parameters, enable_cross_partition_query=True))
        return [ColumnConfig.from_dict(i) for i in items]

    def save_table_snapshot_home(self, nombre_vista, payload):
        """
        Guarda el snapshot con ID fijo terminado en _vpst.
        La distinción de CIA ahora viene dentro del array 'data'.
        """
        if self.container is None:
            current_app.logger.warning("Contenedor no inicializado.")
            return None

        try:
            # ID fijo para la vista general
            doc_id = f"snapshot_{nombre_vista.lower().strip()}_CEN"

            snapshot_data = {
                'id': doc_id,
                'table': nombre_vista,
                'type': 'snapshot_validacion_home',
                'area': 'CEN',  # Volvemos a valor fijo como solicitaste
                'data': payload.get('data', []), # Aquí dentro viene la col "CIA"
                'timestamp': datetime.utcnow().isoformat(),
                'details': {
                    'filas_totales': len(payload.get('data', []))
                }
            }

            created_item = self.container.upsert_item(body=snapshot_data)
            
            print(f"✅ ¡ÉXITO! Guardado snapshot global: {doc_id}")
            return created_item

        except Exception as e:
            print(f"❌ Error capturado en save_table_snapshot_home: {e}")
            current_app.logger.warning(f"Fallo al crear/actualizar snapshot: {e}")
            return None
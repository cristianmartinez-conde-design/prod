from flask import current_app, has_app_context
from datetime import datetime
import uuid
from ..models.log import UserLog

class LogService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(LogService, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance

    def __init__(self):
        if not self.initialized:
            if not has_app_context():
                raise RuntimeError("LogService requiere contexto de aplicación Flask.")
            try:
                self.cosmos_client = current_app.cosmos_client
                self.database = self.cosmos_client.get_database_client(current_app.config['DATABASE_NAME'])
                self.container = self.database.get_container_client('logs')
                self.initialized = True
            except Exception as e:
                current_app.logger.error(f"Error inicializando LogService: {e}")
                self.container = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = LogService()
        return cls._instance

    def create_log(self, user, action, route, details=None):
        """Crea un nuevo registro de log"""
        if self.container is None:
            current_app.logger.warning("LogService no inicializado correctamente. Log no registrado.")
            return None
        # print(user.area)
        try:
            log_data = {
                'user_id': getattr(user, 'id', 'unknown'),
                'email': getattr(user, 'email', 'unknown'),
                'name': getattr(user, 'name', ''),
                'role': getattr(user, 'role', ''),
                'action': action,
                'route': route,
                'details': details or {},
                'timestamp': datetime.utcnow().isoformat(),
                'type': 'log'
            }

            log = UserLog(log_data)
            self.container.create_item(body=log.to_dict())
            return log
        except Exception as e:
            current_app.logger.warning(f"Fallo al crear log: {e}")
            return None

    def get_user_logs(self, user_id, limit=100):
        """Obtiene los logs de un usuario específico"""
        query = """
        SELECT * FROM c 
        WHERE c.user_id = @user_id 
        ORDER BY c.timestamp DESC 
        OFFSET 0 LIMIT @limit
        """
        parameters = [
            {"name": "@user_id", "value": user_id},
            {"name": "@limit", "value": limit}
        ]
        
        logs = list(self.container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        return [UserLog(log) for log in logs]

    def get_all_logs(self, filters=None, limit=1000000):
        """Obtiene todos los logs con opción de filtrado"""
        query = "SELECT * FROM c WHERE c.type = 'log'"
        parameters = []
        
        if filters:
            if filters.get('email'):
                query += " AND c.email = @email"
                parameters.append({"name": "@email", "value": filters['email']})
            if filters.get('role'):
                query += " AND c.role = @role"
                parameters.append({"name": "@role", "value": filters['role']})
            if filters.get('group'):
                query += " AND c.group = @group"
                parameters.append({"name": "@group", "value": filters['group']})
            if filters.get('area'):
                query += " AND c.area = @area"
                parameters.append({"name": "@area", "value": filters['area']})
            if filters.get('date_from'):
                query += " AND c.timestamp >= @date_from"
                parameters.append({"name": "@date_from", "value": filters['date_from']})
            if filters.get('date_to'):
                query += " AND c.timestamp <= @date_to"
                parameters.append({"name": "@date_to", "value": filters['date_to']})
            if filters.get('action'):
                query += " AND c.action = @action"
                parameters.append({"name": "@action", "value": filters['action']})
        
        query += " ORDER BY c.timestamp DESC OFFSET 0 LIMIT @limit"
        parameters.append({"name": "@limit", "value": limit})
        
        logs = list(self.container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        return [UserLog(log) for log in logs]
    
    def get_logs_by_emails(self, emails, limit=1000):
        """Obtiene logs por lista de emails"""
        if not emails:
            return self.get_all_logs(limit=limit)
        
        query = "SELECT * FROM c WHERE ARRAY_CONTAINS(@emails, c.email)"
        parameters = [{"name": "@emails", "value": emails}]
        
        logs = list(self.container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        return [UserLog(log) for log in logs]
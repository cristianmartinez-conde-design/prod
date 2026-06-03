from flask import current_app
from ..models.role import Role, SYSTEM_ROLES
import uuid

class RoleService:
    def __init__(self):
        self.cosmos_client = current_app.cosmos_client
        self.database = self.cosmos_client.get_database_client(current_app.config['DATABASE_NAME'])
        self.container = self.database.get_container_client('roles')

    def get_all_roles(self):
        """Obtiene todos los roles (sistema + personalizados)"""
        try:
            query = "SELECT * FROM c WHERE c.type = 'role'"
            custom_roles = list(self.container.query_items(
                query=query,
                enable_cross_partition_query=True
            ))
        except Exception as e:
            current_app.logger.error(f"Error querying custom roles: {str(e)}")
            custom_roles = []
        
        # Combinar roles del sistema con roles personalizados
        all_roles = [Role.from_dict(role) for role in custom_roles]
        all_roles.extend(SYSTEM_ROLES.values())
        return all_roles

    def get_role_by_id(self, role_id):
        """Obtiene un rol por su ID"""
        if role_id in SYSTEM_ROLES:
            return SYSTEM_ROLES[role_id]
            
        query = "SELECT * FROM c WHERE c.id = @id AND c.type = 'role'"
        params = [{"name": "@id", "value": role_id}]
        roles = list(self.container.query_items(
            query=query,
            parameters=params,
            enable_cross_partition_query=True
        ))
        return Role.from_dict(roles[0]) if roles else None

    def create_role(self, role_data):
        """Crea un nuevo rol personalizado"""
        role_id = str(uuid.uuid4())
        role_dict = {
            'id': role_id,
            'type': 'role',  # Para distinguir documentos de roles
            'name': role_data['name'],
            'description': role_data.get('description', ''),
            'permissions': role_data.get('permissions', []),
            'is_system_role': False
        }
        
        return self.container.create_item(body=role_dict)

    def update_role(self, role_id, role_data):
        """Actualiza un rol existente"""
        if role_id in SYSTEM_ROLES:
            raise ValueError("No se pueden modificar roles del sistema")
            
        role = self.get_role_by_id(role_id)
        if role:
            role_dict = role.to_dict()
            role_dict.update({
                'name': role_data.get('name', role.name),
                'description': role_data.get('description', role.description),
                'permissions': role_data.get('permissions', role.permissions)
            })
            return self.container.upsert_item(body=role_dict)
        return None

    def delete_role(self, role_id):
        """Elimina un rol personalizado"""
        if role_id in SYSTEM_ROLES:
            raise ValueError("No se pueden eliminar roles del sistema")
            
        try:
            self.container.delete_item(item=role_id, partition_key=role_id)
            return True
        except Exception as e:
            current_app.logger.error(f"Error deleting role: {str(e)}")
            return False 
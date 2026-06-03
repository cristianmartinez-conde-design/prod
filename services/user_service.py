# app/services/user_service.py
import requests
from flask import current_app
from azure.cosmos import CosmosClient, PartitionKey
from datetime import datetime
import uuid
from ..models.role import UserRole
from ..models.user import User

print("🔍 Módulo user_service cargado")

def get_user_info(email=None, id=None):
	print(f"Getting user info - email: {email}, id: {id}")
	try:
		cosmos_client = current_app.cosmos_client
		database = cosmos_client.get_database_client(current_app.config['DATABASE_NAME'])
		container = database.get_container_client('users')
		
		if email:
			query = "SELECT * FROM c WHERE c.email = @email"
			params = [{"name": "@email", "value": email}]
		else:
			query = "SELECT * FROM c WHERE c.id = @id"
			params = [{"name": "@id", "value": id}]
			
		items = list(container.query_items(
			query=query,
			parameters=params,
			enable_cross_partition_query=True
		))
		
		if items:
			print(f"User found: {items[0]}")
			return items[0]
		print("No user found")
		return None
	except Exception as e:
		print(f"Error getting user info: {str(e)}")
		current_app.logger.error(f"Error getting user info: {str(e)}")
		return None

def create_user(user_data):
	# Por ahora, solo retornamos los datos del usuario
	return {
		'id': '1',  # En una implementación real, esto sería generado
		'email': user_data.get('email'),
		'name': user_data.get('name'),
		'role': user_data.get('role', 'user')
	} 

class UserService:
	_instance = None

	def __new__(cls):
		if cls._instance is None:
			print("🏗️ Creando nueva instancia de UserService (sin inicializar)")
			cls._instance = super(UserService, cls).__new__(cls)
		return cls._instance

	def __init__(self):
		# El __init__ NO debe hacer nada que dependa de Flask.
		if not hasattr(self, 'initialized'):
			self.initialized = False
			print("UserService instanciado, pendiente de inicialización con app.")

	def initialize_with_app(self, app):
		"""
		Inicializa el servicio con la aplicación Flask.
		"""
		if self.initialized:
			return # Ya fue inicializado

		print("⚙️ Inicializando UserService con el contexto de la App...")
		self.app = app
		
		try:
			# Usamos 'app' (el argumento) en lugar de 'current_app'
			self.cosmos_client = app.cosmos_client 
			self.database = self.cosmos_client.get_database_client(app.config['DATABASE_NAME'])
			self.container = self.database.get_container_client('users')
			self.initialized = True
		
			# Usamos 'with app.app_context():' para asegurar que 
			# 'current_app' funcione dentro de las funciones de restauración.
			with app.app_context():
				self.ensure_bootstrap_admin()
				self.restore_admin_permissions()
		
			print("✅ UserService inicializado y admins restaurados.")
		
		except Exception as e:
			print(f"Error fatal durante la inicialización de UserService: {str(e)}")
			app.logger.error(f"Error fatal durante la inicialización de UserService: {str(e)}")
			self.initialized = False

	@classmethod
	def get_instance(cls):
		if cls._instance is None:
			cls._instance = UserService()
		return cls._instance

	def ensure_bootstrap_admin(self):
		"""
		Garantiza que el usuario 'semilla' exista y tenga rol admin.
		- Si no existe: lo crea como admin.
		- Si existe y no es admin: lo promociona a admin.
		Idempotente y seguro.
		"""
		try:
			bootstrap_email = current_app.config.get("BOOTSTRAP_ADMIN_EMAIL")
			bootstrap_name = current_app.config.get("BOOTSTRAP_ADMIN_NAME", "Bootstrap Admin")

			if not bootstrap_email:
				return  # nada que hacer

			existing_user = self.get_user_by_email(bootstrap_email)

			# Caso A: no existe → crear admin
			if not existing_user:
				now = datetime.utcnow().isoformat()
				new_user = {
					"id": str(uuid.uuid4()),
					"type": "user",
					"email": bootstrap_email,
					"name": bootstrap_name,
					"role": "admin",
					# permisos se resuelven por SYSTEM_ROLES en el modelo
					"permissions": [],
					"settings": {},
					"is_active": True,
					"created_at": now,
					"last_login": now,
				}
				self.container.create_item(body=new_user)
				current_app.logger.info(f"🛡️ Bootstrap admin creado: {bootstrap_email}")
				return

			# Caso B: existe → promocionar si no es admin
			if existing_user.role != "admin":
				user_dict = existing_user.to_dict()
				user_dict["role"] = "admin"
				# Mantener settings y demás campos
				self.container.upsert_item(body=user_dict)
				current_app.logger.info(f"🛡️ Bootstrap admin promocionado: {bootstrap_email}")

		except Exception as e:
			current_app.logger.error(f"Error en ensure_bootstrap_admin: {str(e)}")

	def get_or_create_user(self, email, name):
		"""Obtiene un usuario existente o crea uno nuevo basado en el login de Microsoft"""
		try:
			user = self.get_user_by_email(email)
			
			if not user:
				# ========== CREAR NUEVO USUARIO ==========
				is_first_user = len(list(self.get_all_users())) == 0
				
				from ..models.user_settings import UserSettings
				settings = UserSettings()
				
				user_data = {
					'id': str(uuid.uuid4()),
					'type': 'user',
					'email': email,
					'name': name,
					'role': 'admin' if is_first_user else 'user',
					'created_at': datetime.utcnow().isoformat(),
					'last_login': datetime.utcnow().isoformat(),
					'settings': settings.to_dict(),
					'permissions': []
				}
				user = self.container.create_item(body=user_data)
				current_app.logger.info(f"✅ Nuevo usuario creado: {email}")
				return user
			
			user_dict = self.container.read_item(item=user.id, partition_key=user.id)
			
			# Actualizar last_login
			user_dict['last_login'] = datetime.utcnow().isoformat()
			
			if 'settings' not in user_dict:
				user_dict['settings'] = {}
			
			# Definir campos requeridos y sus valores por defecto
			campos_requeridos = {
				'favorite_reports': [],
				'favorite_kpis': [],
				# Si en el futuro agregas más campos, los agregas aquí:
				# 'favorite_dashboards': [],
				# 'saved_filters': [],
			}
			
			for campo, valor_default in campos_requeridos.items():
				if campo not in user_dict['settings']:
					user_dict['settings'][campo] = valor_default
					current_app.logger.info(f"🔄 Migrando usuario {email}: agregando campo '{campo}'")
			
			updated_user = self.container.upsert_item(body=user_dict)
			current_app.logger.info(f"✅ Login actualizado para: {email}")
			return updated_user
			
		except Exception as e:
			current_app.logger.error(f"Error in get_or_create_user: {str(e)}")
			return None

	def get_user_by_email(self, email):
		"""Obtiene un usuario por su email"""
		query = "SELECT * FROM c WHERE c.email = @email"
		parameters = [{"name": "@email", "value": email}]
		users = list(self.container.query_items(
			query=query,
			parameters=parameters,
			enable_cross_partition_query=True
		))
		return User(users[0]) if users else None

	def get_user_by_id(self, user_id):
		"""Obtiene un usuario por su ID"""
		try:
			user = self.container.read_item(item=user_id, partition_key=user_id)
			return User(user)
		except Exception as e:
			current_app.logger.error(f"Error getting user by ID: {str(e)}")
			return None

	def get_all_users(self):
		"""Obtiene todos los usuarios y los convierte en objetos User"""
		query = "SELECT * FROM c WHERE c.type = 'user'"
		users_data = list(self.container.query_items(
			query=query,
			enable_cross_partition_query=True
		))
		
		# Debug para ver los datos antes de la conversión
		for user in users_data:
			print(f"Usuario raw data: {user}")
		
		users = []
		for user_data in users_data:
			try:
				user = User(user_data)
				users.append(user)
				print(f"Usuario convertido - email: {user.email}, rol: {user.role}")
			except Exception as e:
				print(f"Error convirtiendo usuario {user_data.get('email')}: {str(e)}")
			
		return users

	def create_user(self, user_data):
		"""Crea un nuevo usuario"""
		user_id = user_data.get('id', str(uuid.uuid4()))
		now = datetime.utcnow().isoformat()
		
		new_user = {
			'id': user_id,
			'type': 'user',  # Agregar tipo para filtrar
			'email': user_data.get('email'),
			'name': user_data.get('name'),
			'role': user_data.get('role', UserRole.USER.value),
			'permissions': user_data.get('permissions', []),
			'settings': user_data.get('settings', {}),
			'is_active': user_data.get('is_active', True),
			'created_at': user_data.get('created_at', now),
			'last_login': user_data.get('last_login', now)
		}
		
		created_user = self.container.create_item(body=new_user)
		return User(created_user)

	def update_user(self, user_id, update_data):
		"""Actualiza un usuario"""
		try:
			# Obtener el usuario actual
			user = self.get_user_by_id(user_id)
			if not user:
				return None

			# Convertir el usuario a diccionario
			user_dict = user.to_dict()
			
			# Asegurarse que los campos requeridos existan
			if 'type' not in user_dict:
				user_dict['type'] = 'user'
			if 'settings' not in user_dict:
				user_dict['settings'] = {}
			
			# Actualizar settings si existen en los datos de actualización
			if 'settings' in update_data:
				user_dict['settings'].update(update_data['settings'])
				del update_data['settings']
			
			# Actualizar el resto de campos
			for key, value in update_data.items():
				user_dict[key] = value
			
			# Asegurarse que el rol sea válido
			if 'role' in update_data:
				if update_data['role'] not in UserRole.values():
					return None
			
			# Asegurarse que el ID esté presente
			if 'id' not in user_dict:
				user_dict['id'] = user_id
			
			# Guardar en la base de datos
			try:
				updated_user = self.container.upsert_item(
					body=user_dict
				)
				return User(updated_user)
			except Exception as e:
				current_app.logger.error(f"Error en upsert_item: {str(e)}")
				raise e
		
		except Exception as e:
			current_app.logger.error(f"Error actualizando usuario: {str(e)}")
			raise e

	def delete_user(self, user_id):
		"""Elimina un usuario"""
		try:
			self.container.delete_item(item=user_id, partition_key=user_id)
			return True
		except Exception as e:
			current_app.logger.error(f"Error eliminando usuario: {str(e)}")
			return False

	def update_last_login(self, user_id):
		user = self.get_user_by_id(user_id)
		if user:
			user['last_login'] = datetime.utcnow().isoformat()
			self.container.upsert_item(body=user)

	def filter_users(self, group=None, area=None, role=None):
		query = "SELECT * FROM c WHERE 1=1"
		parameters = []
		
		if group:
			query += " AND c.settings.group = @group"
			parameters.append({"name": "@group", "value": group})
		
		if area:
			query += " AND c.settings.area = @area"
			parameters.append({"name": "@area", "value": area})
		
		if role:
			query += " AND c.role = @role"
			parameters.append({"name": "@role", "value": role})
		
		users = list(self.container.query_items(
			query=query,
			parameters=parameters,
			enable_cross_partition_query=True
		))
		return [User(user_data) for user_data in users]

	def bulk_update_users(self, user_ids, role=None, group=None):
		"""
		Actualiza varios usuarios en lote
		"""
		updated_count = 0
		try:
			for user_id in user_ids:
				update_data = {}
				if role:
					update_data['role'] = role
				if group:
					if 'settings' not in update_data:
						update_data['settings'] = {}
					update_data['settings']['group'] = group
				
				if update_data:
					result = self.update_user(user_id, update_data)
					if result:
						updated_count += 1
			
			return {'updated': updated_count, 'total': len(user_ids)}
		except Exception as e:
			current_app.logger.error(f"Error en bulk_update_users: {str(e)}")
			return {'updated': updated_count, 'total': len(user_ids), 'error': str(e)}

	def restore_admin_permissions(self):
		"""
		Restaura los permisos de administrador para usuarios específicos
		"""
		try:
			# Lista específica de emails de administradores
			admin_emails = [
				current_app.config.get("BOOTSTRAP_ADMIN_EMAIL"),  # ✅ incluye el semilla si existe
				'admin@local.dev',
				'cchirino.glo@aminerals.cl'

			]
			# Filtrar posibles None/"" del semilla
			admin_emails = [e for e in admin_emails if e]
			
			for email in admin_emails:
				try:
					# Verificar si el usuario existe
					existing_user = self.get_user_by_email(email)
					
					if existing_user:
						# Actualizar a admin si no lo es
						if existing_user.role != 'admin':
							# Solo actualizamos el rol, manteniendo todo lo demás igual
							user_data = existing_user.to_dict()
							user_data['role'] = 'admin'
							
							# Actualizar en la base de datos
							self.container.upsert_item(body=user_data)
							current_app.logger.info(f"✅ Rol restaurado a admin para: {email}")
				
				except Exception as user_error:
					current_app.logger.error(f"Error restaurando rol para {email}: {str(user_error)}")
					continue
		
		except Exception as e:
			current_app.logger.error(f"Error en restauración de roles admin: {str(e)}")

	# Función _initialize_predefined_admins eliminada para evitar cambios en permisos

from ..models.user import User
from ..models.role import UserRole, Permission, SYSTEM_ROLES
from ..services.user_service import UserService
from datetime import datetime, timedelta
import random
import uuid

def create_test_users():
    user_service = UserService()
    
    # Datos de ejemplo
    areas = ["Producción", "Calidad", "Mantenimiento", "Logística", "IT", "RRHH"]
    groups = ["Grupo A", "Grupo B", "Grupo C", "Equipo 1", "Equipo 2"]
    
    # Lista de usuarios de prueba con admins garantizados
    test_users = [
        {
            'id': str(uuid.uuid4()),
            'email': 'admin@local.dev',  # Admin principal de desarrollo
            'name': 'Local Dev Admin',
            'role': UserRole.ADMIN.value,
            'settings': {
                'group': 'Desarrollo',
                'area': 'IT',
                'theme': 'dark',
                'language': 'es'
            },
            'permissions': list(SYSTEM_ROLES['admin'].permissions),
            'is_active': True,
            'created_at': datetime.utcnow().isoformat(),
            'last_login': datetime.utcnow().isoformat(),
            'type': 'user'  # Asegurarnos que tiene el tipo correcto
        },
        {
            'id': str(uuid.uuid4()),
            'email': 'admin@test.com',
            'name': 'Administrador Test',
            'role': UserRole.ADMIN.value,
            'settings': {
                'group': 'Administración',
                'area': 'IT',
                'theme': 'dark',
                'language': 'es'
            },
            'permissions': list(SYSTEM_ROLES['admin'].permissions),
            'is_active': True,
            'created_at': datetime.utcnow().isoformat(),
            'last_login': datetime.utcnow().isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'email': 'dev@localhost',  # Admin local de desarrollo
            'name': 'Developer Admin',
            'role': UserRole.ADMIN.value,
            'settings': {
                'group': 'Desarrollo',
                'area': 'IT',
                'theme': 'dark',
                'language': 'es'
            },
            'permissions': list(SYSTEM_ROLES['admin'].permissions),
            'is_active': True,
            'created_at': datetime.utcnow().isoformat(),
            'last_login': datetime.utcnow().isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'email': 'supervisor@test.com',
            'name': 'Supervisor Principal',
            'role': UserRole.USER.value,
            'settings': {
                'group': 'Grupo A',
                'area': 'Producción',
                'theme': 'light',
                'language': 'es'
            },
            'permissions': list(SYSTEM_ROLES['user'].permissions),
            'is_active': True
        }
    ]
    
    # Generar 20 usuarios aleatorios adicionales
    for i in range(20):
        random_user = {
            'id': str(uuid.uuid4()),
            'email': f'usuario{i}@test.com',
            'name': f'Usuario de Prueba {i}',
            'role': random.choice([UserRole.USER.value, UserRole.GUEST.value]),
            'settings': {
                'group': random.choice(groups),
                'area': random.choice(areas),
                'theme': random.choice(['light', 'dark']),
                'language': 'es',
                'notifications_enabled': random.choice([True, False])
            },
            'is_active': True,
            'created_at': (datetime.utcnow() - timedelta(days=random.randint(1, 365))).isoformat(),
            'last_login': (datetime.utcnow() - timedelta(days=random.randint(0, 30))).isoformat()
        }
        # Asignar permisos según el rol
        if random_user['role'] == UserRole.USER.value:
            random_user['permissions'] = list(SYSTEM_ROLES['user'].permissions)
        else:
            random_user['permissions'] = list(SYSTEM_ROLES['guest'].permissions)
            
        test_users.append(random_user)
    
    # Crear usuarios en la base de datos
    created_users = []
    for user_data in test_users:
        try:
            # Primero intentar eliminar si existe
            try:
                existing_user = user_service.get_user_by_email(user_data['email'])
                if existing_user:
                    user_service.delete_user(existing_user['id'])
                    print(f"Usuario existente eliminado: {user_data['email']}")
            except:
                pass
            
            # Crear el nuevo usuario
            created_user = user_service.create_user(user_data)
            created_users.append(created_user)
            print(f"Usuario creado: {user_data['email']}")
        except Exception as e:
            print(f"Error creando usuario {user_data['email']}: {str(e)}")
    
    return created_users 
from flask_login import UserMixin
from .role import UserRole, SYSTEM_ROLES
from .user_settings import UserSettings
from dataclasses import dataclass
from flask import current_app

class User(UserMixin):
    def __init__(self, data):
        self.id = data.get('id')
        self.email = data.get('email')
        self.name = data.get('name')
        self._role = data.get('role')  # Rol almacenado
        self.created_at = data.get('created_at')
        self.last_login = data.get('last_login')
        self._is_active = data.get('is_active', True)
        
        # Inicializar permisos
        self._permissions = set()  # Inicializar como conjunto vacío
        
        # Si es un rol del sistema, usar SOLO sus permisos predefinidos
        if self._role in SYSTEM_ROLES:
            self._permissions = set(SYSTEM_ROLES[self._role].permissions)
        else:
            # Si es un rol personalizado, usar los permisos proporcionados
            self._permissions.update(data.get('permissions', []))
        
        # Inicializar settings de manera segura
        settings_data = data.get('settings', {})
        if isinstance(settings_data, dict):
            self.settings = UserSettings.from_dict(settings_data)
        else:
            self.settings = UserSettings()
            

    @property
    def permissions(self):
        """Obtener permisos del usuario"""
        if self._role in SYSTEM_ROLES:
            # Para roles del sistema, siempre retornar los permisos del rol
            return SYSTEM_ROLES[self._role].permissions
        return self._permissions

    @permissions.setter
    def permissions(self, value):
        """Establecer permisos adicionales solo para roles personalizados"""
        if self._role not in SYSTEM_ROLES:
            self._permissions = set(value)

    @property
    def role(self):
        """Asegura que siempre haya un rol válido"""
        if not self._role:
            self._role = UserRole.GUEST.value  # Rol por defecto si no hay ninguno
        return self._role

    @role.setter
    def role(self, value):
        """Actualiza el rol y sus permisos correspondientes"""
        old_role = self._role
        self._role = value
        
        # Si cambia a un rol del sistema, actualizar permisos
        if value in SYSTEM_ROLES:
            self._permissions = set(SYSTEM_ROLES[value].permissions)
        else:
            # Si cambia a un rol personalizado, mantener permisos vacíos hasta que se asignen
            self._permissions = set()

    def has_permission(self, permission):
        """Verifica si el usuario tiene un permiso específico"""
        return permission in self.permissions

    def is_admin(self):
        """Verifica si el usuario es administrador"""
        return self.role == UserRole.ADMIN.value

    @property
    def is_active(self):
        return self._is_active

    @is_active.setter
    def is_active(self, value):
        self._is_active = value

    def to_dict(self):
        """Convierte el usuario a diccionario para almacenamiento"""
        return {
            'id': self.id,
            'type': 'user',
            'email': self.email,
            'name': self.name,
            'role': self.role,  # Usa la propiedad que valida
            'permissions': list(self.permissions),  # Convertir set a list
            'settings': self.settings.to_dict() if self.settings else {},
            'is_active': self._is_active,
            'created_at': self.created_at,
            'last_login': self.last_login
        }

    @staticmethod
    def create_guest():
        return User({
            'id': 'guest',
            'email': None,
            'name': 'Invitado',
            'role': UserRole.GUEST.value
        }) 
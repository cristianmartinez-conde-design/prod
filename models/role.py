from enum import Enum
from typing import List, Set
from dataclasses import dataclass

class Permission(Enum):
	# === EXISTENTES (se mantienen) ===
	VER_REPORTES = "ver_reportes"
	EDITAR_REPORTES = "editar_reportes"
	VER_DASHBOARD = "ver_dashboard"
	VER_ANALISIS = "ver_analisis"
	DESCARGAR_DATOS = "descargar_datos"
	CARGAR_DATOS = "cargar_datos"
	GESTIONAR_USUARIOS = "gestionar_usuarios"
	GESTIONAR_ROLES = "gestionar_roles"
	GESTIONAR_CONFIGURACION = "gestionar_configuracion"
	VER_LOGS = "ver_logs"

	# === NUEVOS: Secciones (ver/entrar) ===
	VER_VIDEO_WALL = "ver_video_wall"
	VER_HOME = "ver_home"
	VER_CATALOGO = "ver_catalogo"
	VER_REPORTE_CIA = "ver_reporte_cia"
	VER_DESCARGA_DATOS_SECCION = "ver_descarga_datos_seccion"
	VER_CARGA_DATOS_SECCION = "ver_carga_datos_seccion" 
	VER_ARBOLES = "ver_arboles"
	VER_PROYECCIONES = "ver_proyecciones"
	VER_ADHERENCIA = "ver_adherencia"
	VER_GASTOS = "ver_gastos"
	VER_SERIES_DE_TIEMPO = "ver_series_de_tiempo"
	VER_SERIES_RESULTADOS = "ver_series_gastos"
	# === NUEVOS: Acciones específicas ===
	VIDEO_WALL_PLAY_PAUSE = "video_wall_play_pause"

	HOME_EDITAR_VALORES   = "home_editar_valores"
	HOME_MENU_OPCIONES    = "home_menu_opciones"   # Ver menú opciones / Exportar
	HOME_EDITAR_CARDS     = "home_editar_cards"
	HOME_PLAY_PAUSE       = "home_play_pause"

@dataclass
class Role:
	id: str
	name: str
	description: str
	permissions: Set[str]
	is_system_role: bool = False
	
	def __init__(self, id, name, description="", permissions=None, is_system_role=False):
		self.id = id
		self.name = name
		self.description = description
		self.permissions = set(permissions or [])
		self.is_system_role = is_system_role

	def __str__(self):
		return self.name

	def __repr__(self):
		return self.name
	
	@classmethod
	def from_dict(cls, data: dict):
		return cls(
			id=data.get('id'),
			name=data.get('name'),
			description=data.get('description', ''),
			permissions=set(data.get('permissions', [])),
			is_system_role=data.get('is_system_role', False)
		)
	
	def to_dict(self):
		return {
			'id': self.id,
			'name': self.name,
			'description': self.description,
			'permissions': list(self.permissions),
			'is_system_role': self.is_system_role
		}

class UserRole(Enum):
	ADMIN = "admin"
	USER = "user"
	GUEST = "guest"
	CEN = "cen"

	@classmethod
	def values(cls):
		return [role.value for role in cls]

# Roles del sistema predefinidos
SYSTEM_ROLES = {
	'admin': Role(
		id='admin',
		name='Administrador',
		description='Acceso completo al sistema',
		permissions={p.value for p in Permission},
		is_system_role=True
	),
	'cen': Role(
		id='cen',
		name='cen',
		description='Usuario estándar con acceso básico CEN',
		permissions={
			Permission.VER_DASHBOARD.value,
			Permission.VER_REPORTES.value,
			Permission.VER_ANALISIS.value,
			Permission.DESCARGAR_DATOS.value,
			Permission.CARGAR_DATOS.value,
			Permission.VER_VIDEO_WALL.value,
			Permission.VER_HOME.value,
			Permission.VER_CATALOGO.value,
			Permission.VER_DESCARGA_DATOS_SECCION.value,
			Permission.VER_CARGA_DATOS_SECCION.value,
			Permission.VER_ARBOLES.value,
			Permission.VER_ADHERENCIA.value,
			Permission.VER_GASTOS.value,
			Permission.VER_PROYECCIONES.value,
			Permission.VER_SERIES_DE_TIEMPO.value,
			Permission.VER_SERIES_RESULTADOS.value
		},
		is_system_role=True
	),
	'user': Role(
		id='user',
		name='Usuario',
		description='Usuario estándar con acceso básico',
		permissions={
			Permission.VER_DASHBOARD.value,
			Permission.VER_REPORTES.value,
			Permission.VER_ANALISIS.value,
			Permission.DESCARGAR_DATOS.value,
			Permission.CARGAR_DATOS.value,
			Permission.VER_VIDEO_WALL.value,
			Permission.VER_HOME.value,
			Permission.VER_CATALOGO.value,
			Permission.VER_DESCARGA_DATOS_SECCION.value,
			Permission.VER_CARGA_DATOS_SECCION.value,
			Permission.VER_ARBOLES.value,
			Permission.VER_ADHERENCIA.value,
			Permission.VER_SERIES_DE_TIEMPO.value,
			Permission.VER_SERIES_RESULTADOS.value
		},
		is_system_role=True
	),
	'guest': Role(
		id='guest',
		name='Invitado',
		description='Acceso limitado solo a visualización',
		permissions={
			Permission.VER_DASHBOARD.value,
			# Permission.VER_REPORTES.value
		},
		is_system_role=True
	)
} 
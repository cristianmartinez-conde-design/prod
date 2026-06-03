# app/utils/security.py
from flask_login import current_user
from typing import Set

# Mapa de implicaciones (compatibilidad y herencias lógicas)
IMPLIES = {
    "ver_dashboard": {"ver_home", "ver_video_wall"},
    "ver_analisis": {"ver_arboles"},
    # "descargar_datos": {"home_menu_opciones"},  # exportar vive en el menú de Home
    # Puedes añadir otras implicaciones si lo deseas
}

def _with_implications(perms: Set[str]) -> Set[str]:
    effective = set(perms)
    # aplica una expansión transitiva simple
    changed = True
    while changed:
        changed = False
        for p in list(effective):
            for implied in IMPLIES.get(p, set()):
                if implied not in effective:
                    effective.add(implied)
                    changed = True
    return effective

def get_user_permissions_set() -> Set[str]:
    if not getattr(current_user, "is_authenticated", False):
        return set()
    raw = set(getattr(current_user, "permissions", []) or [])
    # Intenta tomar del rol si el modelo User lo expone:
    role_perms = set()
    try:
        role_perms = set(getattr(current_user, "role_permissions", []) or [])
    except Exception:
        pass
    return _with_implications(raw | role_perms)

def user_has_permission(perm: str) -> bool:
    return perm in get_user_permissions_set()

def has_perm(perm_enum_or_str) -> bool:
    """
    Helper seguro para templates:
    - Acepta Permission.VER_HOME o 'ver_home'
    """
    try:
        perm = getattr(perm_enum_or_str, "value", perm_enum_or_str)
        return user_has_permission(perm)
    except Exception:
        return False

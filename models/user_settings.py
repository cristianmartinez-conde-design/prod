from dataclasses import dataclass
from typing import List, Optional, Dict

@dataclass
class UserSettings:
    theme: str = "light"
    language: str = "es"
    notifications_enabled: bool = True
    dashboard_layout: Dict = None
    favorite_kpis: List[str] = None
    group: str = None
    area: str = None
    favorite_reports: List[str] = None
    
    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            theme=data.get('theme', 'light'),
            language=data.get('language', 'es'),
            notifications_enabled=data.get('notifications_enabled', True),
            dashboard_layout=data.get('dashboard_layout', {}),
            favorite_kpis=data.get('favorite_kpis', []),
            group=data.get('group'),
            area=data.get('area'),
            favorite_reports=data.get('favorite_reports', [])
        )
    
    def to_dict(self):
        return {
            'theme': self.theme,
            'language': self.language,
            'notifications_enabled': self.notifications_enabled,
            'dashboard_layout': self.dashboard_layout or {},
            'favorite_kpis': self.favorite_kpis or [],
            'group': self.group,
            'area': self.area,
            'favorite_reports': self.favorite_reports or []
        } 
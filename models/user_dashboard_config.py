# app/models/user_dashboard_config.py
from dataclasses import dataclass
from typing import List, Dict, Any
import json

@dataclass
class UserKPIConfig:
    kpi_id: str
    title_override: str = None
    cia: str = "AMSA"
    icon: str = "chart-bar"
    color: str = "primary"
    visible: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            'kpi_id': self.kpi_id,
            'title_override': self.title_override,
            'cia': self.cia,
            'icon': self.icon,
            'color': self.color,
            'visible': self.visible
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        return cls(
            kpi_id=data.get('kpi_id'),
            title_override=data.get('title_override'),
            cia=data.get('cia', 'AMSA'),
            icon=data.get('icon', 'chart-bar'),
            color=data.get('color', 'primary'),
            visible=data.get('visible', True)
        )
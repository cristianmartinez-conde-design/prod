from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Ticket:
    id: str
    tipo: str  # 'usabilidad', 'datos', 'otro'
    descripcion: str
    usuario: str
    fecha_creacion: str
    kpi: Optional[str] = None  # Solo para tickets de tipo 'datos'
    resuelto: bool = False
    fecha_resolucion: Optional[str] = None
    
    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            id=data.get('id'),
            tipo=data.get('tipo'),
            descripcion=data.get('descripcion'),
            usuario=data.get('usuario'),
            fecha_creacion=data.get('fecha_creacion'),
            kpi=data.get('kpi'),
            resuelto=data.get('resuelto', False),
            fecha_resolucion=data.get('fecha_resolucion')
        )
    
    def to_dict(self):
        return {
            'id': self.id,
            'type': 'ticket',  # Para Cosmos DB
            'tipo': self.tipo,
            'descripcion': self.descripcion,
            'usuario': self.usuario,
            'fecha_creacion': self.fecha_creacion,
            'kpi': self.kpi,
            'resuelto': self.resuelto,
            'fecha_resolucion': self.fecha_resolucion
        } 
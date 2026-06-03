import json
from sqlalchemy.types import JSON
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid

from app.db import db

class Report(db.Model):
    """Modelo para almacenar reportes automáticos generados"""
    
    __tablename__ = 'reports'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    report_data = db.Column(JSON, nullable=True)
    
    def __init__(self, id=None, title=None, created_at=None, report_data=None):
        self.id = id or str(uuid.uuid4())
        self.title = title
        self.created_at = created_at or datetime.now()
        self.report_data = report_data
    
    def __repr__(self):
        return f'<Report {self.title}>' 
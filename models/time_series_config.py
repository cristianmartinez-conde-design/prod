import uuid
from datetime import datetime

class TimeSeriesConfig:
    def __init__(self, title, description, config, user_id, created_by=None, id=None, created_at=None):
        self.id = id or str(uuid.uuid4())
        self.title = title
        self.description = description
        self.config = config  # dict with all config (kpis, chart types, design, etc)
        self.created_at = created_at or datetime.utcnow().isoformat()
        self.created_by = created_by or user_id
        self.user_id = user_id
        self.type = 'time_series_config'

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'config': self.config,
            'created_at': self.created_at,
            'created_by': self.created_by,
            'user_id': self.user_id,
            'type': self.type
        }

    @staticmethod
    def from_dict(data):
        return TimeSeriesConfig(
            id=data.get('id'),
            title=data.get('title'),
            description=data.get('description'),
            config=data.get('config'),
            created_at=data.get('created_at'),
            created_by=data.get('created_by'),
            user_id=data.get('user_id')
        )

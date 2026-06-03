from datetime import datetime
import uuid

class UserLog:
    def __init__(self, data):
        self.id = data.get('id', str(uuid.uuid4()))
        self.user_id = data['user_id']
        self.email = data['email']
        self.name = data.get('name', '')
        self.role = data.get('role', 'user')
        self.group = data.get('group', '')
        self.area = data.get('area', '')
        self.action = data['action']
        self.route = data['route']
        self.timestamp = data.get('timestamp', datetime.utcnow().isoformat())
        self.details = data.get('details', {})

    def to_dict(self):
        return {
            'id': self.id,
            'type': 'log',
            'user_id': self.user_id,
            'email': self.email,
            'name': self.name,
            'role': self.role,
            'group': self.group,
            'area': self.area,
            'action': self.action,
            'route': self.route,
            'timestamp': self.timestamp,
            'details': self.details
        }
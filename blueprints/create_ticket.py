from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required, current_user
from app.utils.cosmos_helpers import get_tickets_container
from app.models.ticket import Ticket
from datetime import datetime
import uuid

ticket_bp = Blueprint('create_ticket', __name__, url_prefix='/create_ticket')

@ticket_bp.route('/')
@login_required
def index():
    try:
        container = get_tickets_container()
        
        # Base query
        query = "SELECT * FROM c WHERE c.usuario = @usuario"
        parameters = [{"name": "@usuario", "value": current_user.name}]
        
        # Add filters
        filters = []
        
        # Tipo filter
        tipo = request.args.get('tipo')
        if tipo:
            filters.append("c.tipo = @tipo")
            parameters.append({"name": "@tipo", "value": tipo})
        
        # Estado (resuelto) filter
        estado = request.args.get('estado')
        if estado:
            resuelto = estado == 'resuelto'
            filters.append("c.resuelto = @resuelto")
            parameters.append({"name": "@resuelto", "value": resuelto})
        
        # Date range filter
        fecha_inicio = request.args.get('fecha_inicio')
        fecha_fin = request.args.get('fecha_fin')
        if fecha_inicio and fecha_fin:
            filters.append("c.fecha_creacion >= @fecha_inicio AND c.fecha_creacion <= @fecha_fin")
            parameters.extend([
                {"name": "@fecha_inicio", "value": fecha_inicio},
                {"name": "@fecha_fin", "value": fecha_fin + "T23:59:59"}  # Include entire day
            ])
        
        if filters:
            query += " AND " + " AND ".join(filters)
        
        # Add ordering
        query += " ORDER BY c.fecha_creacion DESC"
        
        tickets = []
        for item in container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ):
            tickets.append(Ticket.from_dict(item))
    except Exception as e:
        current_app.logger.error(f"Error fetching tickets: {str(e)}")
        tickets = []

    return render_template('ticket/create_ticket.html', tickets=tickets)
@ticket_bp.route('/', methods=['POST'])
@login_required
def create_ticket():
    try:
        data = request.get_json()
        
        if not data or 'tipo' not in data or 'descripcion' not in data:
            return jsonify({"error": "Datos incompletos"}), 400
        
        ticket = Ticket(
            id=str(uuid.uuid4()),
            tipo=data['tipo'],
            descripcion=data['descripcion'],
            usuario=current_user.name,
            fecha_creacion=datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            resuelto=False,
            kpi=data.get('kpi')
        )
        
        container = get_tickets_container()
        container.upsert_item(body=ticket.to_dict())
        
        return jsonify({"message": "Ticket creado exitosamente"}), 201
        
    except Exception as e:
        return jsonify({"error": "Error al crear el ticket"}), 500
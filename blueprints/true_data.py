from flask import Blueprint, render_template, g, redirect, url_for, request, jsonify, current_app
from flask import jsonify
from scipy.signal import find_peaks
import numpy as np

import pandas as pd
import json
import csv
import uuid
from datetime import datetime

from flask_login import login_required, current_user
from app.databricks.services.true_data_service import TrueDataService
from app.utils.cosmos_helpers import get_slides_container


true_data_bp = Blueprint('true_data', __name__)

@true_data_bp.route('/true_data')
@login_required
def index():

    csv_file_path = 'app/static/js/data/datamart_recorded.csv'

    lista_kpi = []
    
    lista_fecha_a = ['Ultimas 4 hrs.','Ultimas 6 hrs.','Ultimas 12 hrs.','Ultimas 24 hrs.','Últimos 3 días.','Últimos 8 días.']
    # lista_fecha_d = ['Ultimas 4 hrs.','Ultimas 6 hrs.','Ultimas 12 hrs.']
    # lista_color = ['Rojo','Verde','Azul','Amarillo','Cian','Magenta','Naranja','Púrpura','Negro']
    
    with open(csv_file_path, mode='r', newline='', encoding='utf-8') as file:
        reader = csv.reader(file)

        next(reader)  

        for row in reader:
            lista_kpi.extend([cell.strip().replace("'", "").replace('"', '') for cell in row])

    return render_template('true_data/true_data.html',
                           lista_kpi=lista_kpi,
                           lista_fecha_a=lista_fecha_a,
                        #    lista_fecha_d=lista_fecha_d,
                        #    lista_color=lista_color
                           ) 

@true_data_bp.route('/api/get_true_data', methods=['POST'])
@login_required
def get_true_data():
    try:
        
        data = request.get_json()        
        listkpi = data.get('selectedKpis')        
        selectedkpi = ', '.join([f"'{kpi}'" for kpi in listkpi])        
        selectedFechaDesde = data.get('selectedFechaDesde')
        selectedFechaHasta = data.get('selectedFechaHasta')

        service = TrueDataService()
        data = service.get_true_data(selectedkpi, selectedFechaDesde, selectedFechaHasta)   
        
        filtered_data_list = data.to_dict(orient='records')  

        return jsonify({
            'filtered_data': filtered_data_list
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@true_data_bp.route('/api/true-data/save', methods=['POST'])
@login_required
def save_true_data():
    """Guarda datos de streaming con sus imágenes"""
    try:
        if not current_user.is_authenticated:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        data = request.get_json()
        container = get_slides_container()
        
        # Validar datos requeridos
        if not data.get('title'):
            return jsonify({'error': 'El título es requerido'}), 400

        if not data.get('charts') or not data.get('charts').get('overview'):
            return jsonify({'error': 'No se encontraron imágenes para guardar'}), 400

        # Crear nuevo elemento guardado
        true_data_id = str(uuid.uuid4())
        saved_true_data = {
            'id': true_data_id,
            'title': data.get('title'),
            'description': data.get('description', ''),
            'kpis': data.get('kpis', []),
            'type': 'true_data',
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat(),
            'user_id': current_user.id
        }

        # Guardar el elemento base primero
        container.create_item(body=saved_true_data)

        # Guardar cada imagen como un documento separado
        saved_images = []
        for chart_type, chart_data in data.get('charts', {}).items():
            try:
                # Validar que la imagen sea base64 válido
                if not chart_data.get('image'):
                    continue

                image_id = str(uuid.uuid4())
                image_doc = {
                    'id': image_id,
                    'type': 'saved_true_data_image',
                    'true_data_id': true_data_id,
                    'image_type': chart_type,
                    'title': chart_data.get('title'),
                    'image': chart_data.get('image'),
                    'created_at': datetime.utcnow().isoformat(),
                    'user_id': current_user.id
                }
                container.create_item(body=image_doc)
                saved_images.append({
                    'id': image_id,
                    'type': chart_type
                })
            except Exception as e:
                current_app.logger.error(f'Error al guardar imagen {chart_type}: {str(e)}')
                continue
        
        return jsonify({
            'id': true_data_id,
            'message': 'Datos de streaming guardados exitosamente',
            'images': saved_images
        })
        
    except Exception as e:
        current_app.logger.error(f'Error al guardar datos de streaming: {str(e)}')
        return jsonify({'error': str(e)}), 500

@true_data_bp.route('/api/true-data/list')
@login_required
def list_true_data():
    """Lista todos los datos de streaming guardados del usuario actual"""
    try:
        if not current_user.is_authenticated:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        container = get_slides_container()
        
        # Obtener todos los elementos guardados del usuario
        query = """
            SELECT * FROM c 
            WHERE c.type = 'true_data' 
            AND c.user_id = @user_id 
            ORDER BY c.created_at DESC
        """
        parameters = [{"name": "@user_id", "value": current_user.id}]
        
        true_data_items = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        
        # Obtener todas las imágenes asociadas a los elementos del usuario
        true_data_ids = [item['id'] for item in true_data_items]
        if true_data_ids:
            images_query = """
                SELECT * FROM c 
                WHERE c.type = 'saved_true_data_image' 
                AND ARRAY_CONTAINS(@true_data_ids, c.true_data_id)
            """
            images = list(container.query_items(
                query=images_query,
                parameters=[{"name": "@true_data_ids", "value": true_data_ids}],
                enable_cross_partition_query=True
            ))
            
            # Organizar las imágenes por true_data_id
            images_by_true_data = {}
            for image in images:
                if image['true_data_id'] not in images_by_true_data:
                    images_by_true_data[image['true_data_id']] = {}
                images_by_true_data[image['true_data_id']][image['image_type']] = {
                    'image': image['image'],
                    'title': image['title']
                }
            
            # Organizar los elementos
            true_data_list = []
            for item in true_data_items:
                item_data = {
                    'id': item['id'],
                    'title': item['title'],
                    'kpis': item.get('kpis', []),
                    'description': item.get('description', ''),
                    'created_at': item['created_at'],
                    'updated_at': item.get('updated_at', item['created_at']),
                    'charts': images_by_true_data.get(item['id'], {})
                }
                true_data_list.append(item_data)
            
            return jsonify(true_data_list)
        
        return jsonify([])
        
    except Exception as e:
        current_app.logger.error(f'Error al listar datos de streaming guardados: {str(e)}')
        return jsonify({'error': str(e)}), 500

@true_data_bp.route('/api/true-data/<true_data_id>', methods=['GET', 'DELETE'])
@login_required
def manage_true_data(true_data_id):
    """Obtiene o elimina un elemento de datos de streaming guardado"""
    try:
        if not current_user.is_authenticated:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        container = get_slides_container()
        
        # Obtener el elemento
        query = """
            SELECT * FROM c 
            WHERE c.id = @true_data_id 
            AND c.type = 'true_data'
            AND c.user_id = @user_id
        """
        parameters = [
            {"name": "@true_data_id", "value": true_data_id},
            {"name": "@user_id", "value": current_user.id}
        ]
        
        items = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        
        if not items:
            return jsonify({'error': 'Datos de streaming no encontrados'}), 404
            
        true_data_item = items[0]

        # Si es una petición DELETE, eliminar el elemento y sus imágenes
        if request.method == 'DELETE':
            try:
                # Primero obtener todas las imágenes asociadas
                images_query = """
                    SELECT * FROM c 
                    WHERE c.type = 'saved_true_data_image' 
                    AND c.true_data_id = @true_data_id
                    AND c.user_id = @user_id
                """
                images = list(container.query_items(
                    query=images_query,
                    parameters=parameters,
                    enable_cross_partition_query=True
                ))

                # Eliminar cada imagen
                for image in images:
                    container.delete_item(
                        item=image['id'],
                        partition_key=image['id']
                    )

                # Finalmente eliminar el elemento
                container.delete_item(
                    item=true_data_id,
                    partition_key=true_data_id
                )

                return jsonify({'message': 'Datos de streaming eliminados exitosamente'})
            except Exception as e:
                current_app.logger.error(f'Error al eliminar datos de streaming y sus imágenes: {str(e)}')
                return jsonify({'error': 'Error al eliminar los datos de streaming'}), 500
        
        # Para peticiones GET, obtener las imágenes asociadas
        images_query = """
            SELECT * FROM c 
            WHERE c.type = 'saved_true_data_image' 
            AND c.true_data_id = @true_data_id
            AND c.user_id = @user_id
        """
        images = list(container.query_items(
            query=images_query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        
        # Organizar las imágenes en la estructura esperada
        true_data_item['charts'] = {}
        for image in images:
            true_data_item['charts'][image['image_type']] = {
                'image': image['image'],
                'title': image['title']
            }
        
        return jsonify(true_data_item)
        
    except Exception as e:
        current_app.logger.error(f'Error al obtener datos de streaming guardados: {str(e)}')
        return jsonify({'error': str(e)}), 500




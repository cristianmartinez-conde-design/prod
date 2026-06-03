from flask import Blueprint, jsonify, request, render_template, current_app, redirect, url_for
from app.models.slides import Presentation, Visualization, SavedControlChart
from app.utils.cosmos_helpers import get_slides_container
from datetime import datetime
import uuid
import base64
import io
from PIL import Image
import traceback
from flask_login import current_user
import time

slides_bp = Blueprint('slides', __name__)

@slides_bp.route('/slides')
def slides_landing():
    """Renderiza la página de inicio de slides"""
    return render_template('slides/landing.html')

@slides_bp.route('/slides/editor')
def slides_editor():
    """Renderiza el editor de slides"""
    presentation_id = request.args.get('id')
    return render_template('slides/index.html', presentation_id=presentation_id)

@slides_bp.route('/slides/present/<presentation_id>')
def present_slides(presentation_id):
    """Renderiza el modo presentación"""
    return render_template('slides/present.html', presentation_id=presentation_id)

@slides_bp.route('/control-charts')
def control_charts_page():
    """Renderiza la página de cartas de control"""
    return render_template('control_charts/index.html')

@slides_bp.route('/api/slides/list')
def list_presentations():
    """Lista todas las presentaciones del usuario actual"""
    try:
        container = get_slides_container()
        user_id = current_user.id if current_user.is_authenticated else None
        
        # Filtrar por usuario
        query = """
            SELECT * FROM c 
            WHERE c.type = 'presentation' 
            AND c.user_id = @user_id 
            ORDER BY c.updated_at DESC
        """
        parameters = [{"name": "@user_id", "value": user_id}]
        
        presentations = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        
        return jsonify([{
            'id': p['id'],
            'title': p['title'],
            'slides': p['slides'],
            'created_at': p['created_at'],
            'updated_at': p['updated_at']
        } for p in presentations])
        
    except Exception as e:
        current_app.logger.error(f'Error al listar presentaciones: {str(e)}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/slides/save', methods=['POST'])
def save_presentation():
    """Guarda una presentación"""
    try:
        if not current_user.is_authenticated:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        data = request.json
        container = get_slides_container()
        
        # Si la presentación ya existe, verificar que pertenezca al usuario
        if data.get('id'):
            presentation = container.read_item(
                item=data['id'],
                partition_key=data['id']
            )
            if presentation.get('user_id') != current_user.id:
                return jsonify({'error': 'No autorizado'}), 403
            presentation = Presentation.from_dict(presentation)
        else:
            # Crear nueva presentación
            presentation = Presentation({
                'id': str(uuid.uuid4()),
                'title': data.get('title', 'Nueva Presentación'),
                'created_at': datetime.utcnow().isoformat(),
                'user_id': current_user.id
            })
        
        # Actualizar datos
        presentation.title = data.get('title', presentation.title)
        presentation.slides = data.get('slides', [])
        presentation.updated_at = datetime.utcnow().isoformat()
        
        # Guardar en Cosmos
        container.upsert_item(body=presentation.to_dict())
        
        return jsonify({
            'id': presentation.id,
            'message': 'Presentación guardada exitosamente'
        })
        
    except Exception as e:
        current_app.logger.error(f'Error al guardar presentación: {str(e)}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/slides/<presentation_id>', methods=['DELETE'])
def delete_presentation(presentation_id):
    """Elimina una presentación"""
    try:
        container = get_slides_container()
        container.delete_item(item=presentation_id, partition_key=presentation_id)
        return jsonify({'message': 'Presentación eliminada exitosamente'})
    except Exception as e:
        current_app.logger.error(f'Error al eliminar presentación: {str(e)}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/slides/save-control-chart', methods=['POST'])
def save_control_chart():
    """Guarda una carta de control con sus imágenes"""
    try:
        if not current_user.is_authenticated:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        data = request.json
        container = get_slides_container()
        
        # Validar datos requeridos
        if not data.get('title') or not data.get('kpi'):
            return jsonify({'error': 'Título y KPI son requeridos'}), 400

        if not data.get('images'):
            return jsonify({'error': 'No se encontraron imágenes para guardar'}), 400

        # Crear nueva carta guardada
        saved_chart = SavedControlChart({
            'id': str(uuid.uuid4()),
            'title': data.get('title'),
            'description': data.get('description', ''),
            'kpi': data.get('kpi'),
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat(),
            'user_id': current_user.id
        })

        # Guardar la carta base primero
        container.create_item(body=saved_chart.to_dict())

        # Guardar cada imagen como un documento separado
        saved_images = []
        for img_data in data.get('images', []):
            try:
                # Validar que la imagen sea base64 válido
                if not img_data.get('image'):
                    continue

                image_id = str(uuid.uuid4())
                image_doc = {
                    'id': image_id,
                    'type': 'saved_chart_image',
                    'chart_id': saved_chart.id,
                    'image_type': img_data.get('type'),
                    'title': img_data.get('title'),
                    'image': img_data.get('image'),
                    'created_at': datetime.utcnow().isoformat(),
                    'user_id': current_user.id  # Agregar user_id también a las imágenes
                }
                container.create_item(body=image_doc)
                saved_images.append({
                    'id': image_id,
                    'type': img_data.get('type')
                })
            except Exception as e:
                current_app.logger.error(f'Error al guardar imagen {img_data.get("type")}: {str(e)}')
                continue
        
        return jsonify({
            'id': saved_chart.id,
            'message': 'Carta de control guardada exitosamente',
            'images': saved_images
        })
        
    except Exception as e:
        current_app.logger.error(f'Error al guardar carta de control: {str(e)}')
        current_app.logger.error(f'Detalles del error: {traceback.format_exc()}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/slides/save-value-tree', methods=['POST'])
def save_value_tree():
    """Guarda un árbol de valor con su imagen"""
    try:
        if not current_user.is_authenticated:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        data = request.json
        container = get_slides_container()
        
        # Validar datos requeridos
        if not data.get('title'):
            return jsonify({'error': 'El título es requerido'}), 400

        if not data.get('image'):
            return jsonify({'error': 'No se encontró la imagen para guardar'}), 400

        # Crear nuevo árbol guardado
        tree_id = str(uuid.uuid4())
        saved_tree = {
            'id': tree_id,
            'title': data.get('title'),
            'description': data.get('description', ''),
            'type': 'value_tree',
            'image': data.get('image'),
            'elements': data.get('elements', []),
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat(),
            'user_id': current_user.id
        }

        # Guardar el árbol en Cosmos DB
        container.create_item(body=saved_tree)
        
        return jsonify({
            'id': tree_id,
            'message': 'Árbol de valor guardado exitosamente'
        })
        
    except Exception as e:
        current_app.logger.error(f'Error al guardar árbol de valor: {str(e)}')
        current_app.logger.error(f'Detalles del error: {traceback.format_exc()}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/slides/saved-control-charts')
def list_saved_control_charts():
    """Lista todas las cartas de control guardadas del usuario actual"""
    t1 = time.time()
    try:
        if not current_user.is_authenticated:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        container = get_slides_container()
        
        # Obtener todas las cartas guardadas del usuario
        query = """
            SELECT * FROM c 
            WHERE c.type = 'saved_control_chart' 
            AND c.user_id = @user_id 
            ORDER BY c.created_at DESC
        """
        parameters = [{"name": "@user_id", "value": current_user.id}]
        
        charts = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        
        # Obtener todas las imágenes asociadas a las cartas del usuario
        chart_ids = [chart['id'] for chart in charts]
        if chart_ids:
            images_query = """
                SELECT * FROM c 
                WHERE c.type = 'saved_chart_image' 
                AND ARRAY_CONTAINS(@chart_ids, c.chart_id)
            """
            images = list(container.query_items(
                query=images_query,
                parameters=[{"name": "@chart_ids", "value": chart_ids}],
                enable_cross_partition_query=True
            ))
            
            # Organizar las imágenes por chart_id
            images_by_chart = {}
            for image in images:
                if image['chart_id'] not in images_by_chart:
                    images_by_chart[image['chart_id']] = {}
                images_by_chart[image['chart_id']][image['image_type']] = {
                    'image': image['image'],
                    'title': image['title']
                }
            
            # Organizar las cartas
            chart_list = []
            for chart in charts:
                chart_data = {
                    'id': chart['id'],
                    'title': chart['title'],
                    'kpi': chart['kpi'],
                    'created_at': chart['created_at'],
                    'updated_at': chart['updated_at'],
                    'images': images_by_chart.get(chart['id'], {})
                }
                chart_list.append(chart_data)
            
            return jsonify(chart_list)
        t2 = time.time()   
        # print(f"Tiempo de carga de cartas: {t2 - t1} segundos")
        return jsonify([])
        
    except Exception as e:
        current_app.logger.error(f'Error al listar cartas guardadas: {str(e)}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/control-charts/list')
def list_control_charts():
    """Lista todas las cartas de control guardadas con sus imágenes del usuario actual"""
    try:
        if not current_user.is_authenticated:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        container = get_slides_container()
        
        # Obtener todas las cartas guardadas del usuario actual
        query = """
            SELECT * FROM c 
            WHERE c.type = 'saved_control_chart' 
            AND c.user_id = @user_id 
            ORDER BY c.created_at DESC
        """
        parameters = [{"name": "@user_id", "value": current_user.id}]
        
        charts = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        
        # Si hay cartas, obtener sus imágenes
        chart_list = []
        if charts:
            # Obtener los IDs de las cartas
            chart_ids = [chart['id'] for chart in charts]
            
            # Obtener todas las imágenes asociadas a las cartas del usuario
            images_query = """
                SELECT * FROM c 
                WHERE c.type = 'saved_chart_image' 
                AND ARRAY_CONTAINS(@chart_ids, c.chart_id)
                AND c.user_id = @user_id
            """
            images = list(container.query_items(
                query=images_query,
                parameters=[
                    {"name": "@chart_ids", "value": chart_ids},
                    {"name": "@user_id", "value": current_user.id}
                ],
                enable_cross_partition_query=True
            ))
            
            # Organizar las imágenes por chart_id
            images_by_chart = {}
            for image in images:
                if image['chart_id'] not in images_by_chart:
                    images_by_chart[image['chart_id']] = {}
                images_by_chart[image['chart_id']][image['image_type']] = {
                    'image': image['image'],
                    'title': image['title']
                }
            
            # Organizar las cartas
            for chart in charts:
                # Obtener las imágenes de esta carta
                chart_images = images_by_chart.get(chart['id'], {})
                
                # Crear la estructura de la carta
                chart_data = {
                    'id': chart['id'],
                    'name': chart.get('title', chart.get('kpi', 'Carta sin nombre')),
                    'kpi': chart['kpi'],
                    'description': chart.get('description', ''),
                    'created_at': chart['created_at'],
                    'updated_at': chart.get('updated_at', chart['created_at']),
                    'charts': chart_images,
                    'config': {}  # Estructura vacía para mantener compatibilidad
                }
                
                # Mantener compatibilidad con el formato anterior
                if 'periodoA' in chart_images:
                    chart_data['chart_image'] = chart_images['periodoA']['image']
                
                chart_list.append(chart_data)
        
        current_app.logger.info(f"Total de cartas guardadas recuperadas para el usuario {current_user.id}: {len(charts)}")
        
        return jsonify(chart_list)
        
    except Exception as e:
        current_app.logger.error(f'Error al listar cartas guardadas: {str(e)}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/slides/saved-control-charts/<chart_id>', methods=['GET', 'POST', 'DELETE'])
def get_saved_control_chart(chart_id):
    """Obtiene, actualiza o elimina una carta de control guardada específica con sus imágenes"""
    try:
        if not current_user.is_authenticated:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        container = get_slides_container()
        
        # Obtener la carta base
        query = """
            SELECT * FROM c 
            WHERE c.id = @chart_id 
            AND c.type = 'saved_control_chart'
            AND c.user_id = @user_id
        """
        parameters = [
            {"name": "@chart_id", "value": chart_id},
            {"name": "@user_id", "value": current_user.id}
        ]
        
        items = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        
        if not items:
            return jsonify({'error': 'Carta de control no encontrada'}), 404
            
        chart = items[0]

        # Si es una petición DELETE, eliminar la carta y sus imágenes
        if request.method == 'DELETE':
            try:
                # Primero obtener todas las imágenes asociadas
                images_query = """
                    SELECT * FROM c 
                    WHERE c.type = 'saved_chart_image' 
                    AND c.chart_id = @chart_id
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

                # Finalmente eliminar la carta
                container.delete_item(
                    item=chart_id,
                    partition_key=chart_id
                )

                return jsonify({'message': 'Carta eliminada exitosamente'})
            except Exception as e:
                current_app.logger.error(f'Error al eliminar carta y sus imágenes: {str(e)}')
                return jsonify({'error': 'Error al eliminar la carta'}), 500
        
        # Para peticiones GET y POST, obtener las imágenes asociadas
        images_query = """
            SELECT * FROM c 
            WHERE c.type = 'saved_chart_image' 
            AND c.chart_id = @chart_id
            AND c.user_id = @user_id
        """
        images = list(container.query_items(
            query=images_query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        
        # Organizar las imágenes en la estructura esperada
        chart['images'] = {}
        for image in images:
            chart['images'][image['image_type']] = {
                'image': image['image'],
                'title': image['title']
            }
        
        # Si es una petición POST, verificar el tipo de imagen solicitado
        if request.method == 'POST':
            data = request.json
            image_type = data.get('image_type')
            
            # Verificar que la imagen solicitada existe
            if not image_type or image_type not in chart['images']:
                return jsonify({'error': 'Tipo de imagen no encontrado'}), 404
        
        current_app.logger.info(f"Carta guardada recuperada con {len(images)} imágenes")
        return jsonify(chart)
        
    except Exception as e:
        current_app.logger.error(f'Error al obtener carta guardada: {str(e)}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/slides/visualizations/<type>')
def list_visualizations(type):
    """Lista las visualizaciones guardadas por tipo"""
    try:
        container = get_slides_container()
        query = f"SELECT * FROM c WHERE c.type = 'visualization' AND c.visualization_type = '{type}'"
        visualizations = list(container.query_items(
            query=query,
            enable_cross_partition_query=True
        ))
        
        return jsonify([{
            'id': v['id'],
            'name': v['name'],
            'type': v['visualization_type'],
            'config': v['config'],
            'chart_image': v.get('chart_image')
        } for v in visualizations])
        
    except Exception as e:
        current_app.logger.error(f'Error al listar visualizaciones: {str(e)}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/slides/visualization/<visualization_id>')
def get_visualization(visualization_id):
    """Obtiene una visualización específica"""
    try:
        container = get_slides_container()
        visualization = container.read_item(
            item=visualization_id,
            partition_key=visualization_id
        )
        
        if not visualization:
            return jsonify({'error': 'Visualización no encontrada'}), 404
            
        return jsonify({
            'id': visualization['id'],
            'name': visualization['name'],
            'type': visualization['visualization_type'],
            'config': visualization['config'],
            'chart_image': visualization.get('chart_image')
        })
        
    except Exception as e:
        current_app.logger.error(f'Error al obtener visualización: {str(e)}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/slides/presentation/<presentation_id>')
def get_presentation(presentation_id):
    """Obtiene una presentación específica"""
    try:
        container = get_slides_container()
        presentation = container.read_item(
            item=presentation_id,
            partition_key=presentation_id
        )
        
        if not presentation:
            return jsonify({'error': 'Presentación no encontrada'}), 404
            
        return jsonify(presentation)
        
    except Exception as e:
        current_app.logger.error(f'Error al obtener presentación: {str(e)}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/slides/saved-value-trees')
def list_saved_value_trees():
    """Lista todos los árboles de valor guardados del usuario actual"""
    try:
        if not current_user.is_authenticated:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        container = get_slides_container()
        
        # Obtener todos los árboles guardados del usuario
        query = """
            SELECT * FROM c 
            WHERE c.type = 'value_tree' 
            AND c.user_id = @user_id 
            ORDER BY c.created_at DESC
        """
        parameters = [{"name": "@user_id", "value": current_user.id}]
        
        trees = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        
        # Formatear la respuesta
        tree_list = []
        for tree in trees:
            tree_data = {
                'id': tree['id'],
                'title': tree['title'],
                'description': tree.get('description', ''),
                'created_at': tree['created_at'],
                'updated_at': tree.get('updated_at', tree['created_at']),
                'image': tree['image']
            }
            tree_list.append(tree_data)
        
        current_app.logger.info(f"Total de árboles guardados recuperados para el usuario {current_user.id}: {len(trees)}")
        
        return jsonify(tree_list)
        
    except Exception as e:
        current_app.logger.error(f'Error al listar árboles guardados: {str(e)}')
        return jsonify({'error': str(e)}), 500

@slides_bp.route('/api/slides/saved-value-trees/<tree_id>', methods=['GET', 'DELETE'])
def manage_saved_value_tree(tree_id):
    """Obtiene o elimina un árbol de valor guardado específico"""
    try:
        if not current_user.is_authenticated:
            return jsonify({'error': 'Usuario no autenticado'}), 401

        container = get_slides_container()
        
        # Obtener el árbol
        query = """
            SELECT * FROM c 
            WHERE c.id = @tree_id 
            AND c.type = 'value_tree'
            AND c.user_id = @user_id
        """
        parameters = [
            {"name": "@tree_id", "value": tree_id},
            {"name": "@user_id", "value": current_user.id}
        ]
        
        items = list(container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        
        if not items:
            return jsonify({'error': 'Árbol de valor no encontrado'}), 404
            
        tree = items[0]

        # Si es una petición DELETE, eliminar el árbol
        if request.method == 'DELETE':
            try:
                container.delete_item(
                    item=tree_id,
                    partition_key=tree_id
                )
                return jsonify({'message': 'Árbol eliminado exitosamente'})
            except Exception as e:
                current_app.logger.error(f'Error al eliminar árbol: {str(e)}')
                return jsonify({'error': 'Error al eliminar el árbol'}), 500
        
        # Para peticiones GET, devolver el árbol
        return jsonify(tree)
        
    except Exception as e:
        current_app.logger.error(f'Error al obtener árbol guardado: {str(e)}')
        return jsonify({'error': str(e)}), 500 
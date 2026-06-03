from flask import Blueprint, render_template, request, jsonify, send_file
from flask_login import login_required
import json
import os
import uuid
from datetime import datetime, timedelta
import base64
import io
from PIL import Image
from matplotlib import pyplot as plt
import numpy as np
import pandas as pd
import traceback

from ..utils.decorators import permission_required
from ..models.role import Permission
from app.databricks.services.mine_to_port_service import MineToPortService
from app.databricks.services.mine_to_port_service_tree import MineToPortServiceTree
from app.databricks.services.mine_to_port_service_daily import MineToPortServiceDaily
from flask import current_app
from app.utils.cosmos_helpers import get_slides_container
from flask_login import current_user

# Crear el blueprint
mine_to_port_bp = Blueprint('mine_to_port', __name__)

@mine_to_port_bp.route('/mine-to-port')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def index():
    """Página principal de Mine to Port"""
    return render_template('mine_to_port/landing.html')

@mine_to_port_bp.route('/mine-to-port/dashboard')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def dashboard():
    """Tablero principal de Mine to Port"""
    return render_template('reports/mine_to_port.html')

@mine_to_port_bp.route('/mine-to-port/tree')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def tree():
    """Árbol de Valor de Mine to Port"""
    
    service = MineToPortServiceTree()
    data = service.get_mine_to_port_tree()
    
    fecha_hoy = datetime.now()
    fecha_dia_anterior = fecha_hoy + timedelta(days=1)
    fecha_formateada = fecha_dia_anterior.strftime("Plan Diario %d de %B %Y")
    
    # Convertir cada DataFrame a una lista de diccionarios
    df_mina_list = data['df_mina'].to_dict(orient='records')
    df_concentradora_list = data['df_concentradora'].to_dict(orient='records')
    df_puerto_list = data['df_puerto'].to_dict(orient='records')
    df_transporte_list = data['df_transporte'].to_dict(orient='records')
    df_chancado_list = data['df_chancado'].to_dict(orient='records')
    
    # Ahora puedes pasar estos datos a la plantilla
    return render_template(
        'mine_to_port/tree.html',
        df_mina=df_mina_list,
        df_concentradora=df_concentradora_list,
        df_puerto=df_puerto_list,
        df_transporte=df_transporte_list,
        df_chancado=df_chancado_list,
        fecha_formateada=fecha_formateada
    )

@mine_to_port_bp.route('/mine-to-port/daily-program')
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def daily_program():
    """Programa Diario de Mine to Port"""
    
    service = MineToPortServiceDaily()
    data = service.get_daily_value()    
        
    #fecha = data["df_turno_a"]["fecha"].iloc[0]    
    #fecha_insert = data["df_turno_a"]["date"].iloc[0]
      
    # Convertir los DataFrames a listas de diccionarios y eliminar las columnas 'date' y 'fecha'
    df_turno_a_list = (data["df_turno_a"].to_dict(orient='records') if data["df_turno_a"] is not None else [])
    df_turno_b_list = (data["df_turno_b"].to_dict(orient='records') if data["df_turno_b"] is not None else [])
    df_turno_total_list = (data["df_turno_total"].to_dict(orient='records') if data["df_turno_total"] is not None else [])
    
    # Verificar si hay datos disponibles
    if not df_turno_a_list and not df_turno_b_list and not df_turno_total_list:
        return render_template('mine_to_port/daily_program.html', 
                               df_turno_a_list=[], 
                               df_turno_b_list=[], 
                               df_turno_total_list=[],
                               fecha="No hay datos disponibles",
                               fecha_insert="No hay datos disponibles")
    
    # Solo realizar acciones si hay datos disponibles
    fecha = data["df_turno_a"]["fecha"].iloc[0] if df_turno_a_list else "No hay datos disponibles"
    fecha_insert = data["df_turno_a"]["date"].iloc[0] if df_turno_a_list else "No hay datos disponibles"
    
    return render_template('mine_to_port/daily_program.html', 
                           df_turno_a_list=df_turno_a_list, 
                           df_turno_b_list=df_turno_b_list, 
                           df_turno_total_list=df_turno_total_list,
                           fecha=fecha,
                           fecha_insert=fecha_insert)


@mine_to_port_bp.route('/api/mine-to-port/edited-values', methods=['GET'])
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def get_edited_values():
    """Obtiene los valores editados almacenados en Cosmos DB"""
    try:
        from app.utils.cosmos_helpers import get_slides_container
        
        # Obtener el contenedor
        container = get_slides_container()
        
        # Consultar valores editados por tipo
        query = """
        SELECT * FROM c 
        WHERE c.type = 'mine_to_port_edit' 
        AND c.status = 'active'
        ORDER BY c.edited_at DESC
        """
        
        # Ejecutar consulta
        items = list(container.query_items(
            query=query,
            enable_cross_partition_query=True
        ))
        
        return jsonify(items)
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener valores editados: {str(e)}")
        return jsonify({'error': str(e)}), 500

@mine_to_port_bp.route('/api/mine-to-port/data', methods=['GET'])
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def get_data():
    """Obtiene los datos para la tabla Mine to Port"""
    try:
        # Obtener parámetros de fecha
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Validar fechas
        if not start_date or not end_date:
            current_app.logger.error("Faltan parámetros de fecha requeridos")
            return jsonify({'error': 'Se requieren fechas de inicio y fin'}), 400
            
        # Verificar formato de fechas
        try:
            datetime.strptime(start_date, '%Y-%m-%d')
            datetime.strptime(end_date, '%Y-%m-%d')
        except ValueError as e:
            current_app.logger.error(f"Formato de fecha inválido: {e}")
            return jsonify({'error': f'Formato de fecha inválido: {str(e)}'}), 400
        
        # Log para debugging
        current_app.logger.info(f"Consultando datos para el rango: {start_date} a {end_date}")
        
        # Crear servicio y obtener datos
        try:
            service = MineToPortService()
            result = service.get_mine_to_port_data(start_date, end_date)
        except Exception as e:
            current_app.logger.error(f"Error al crear servicio o obtener datos: {str(e)}")
            import traceback
            current_app.logger.error(traceback.format_exc())
            return jsonify({'error': f'Error al cargar los datos: {str(e)}'}), 500
        
        # Aplicar valores editados almacenados en Cosmos DB
        try:
            # Solo procesar ediciones si tenemos una estructura válida con headers y sections
            if result and 'headers' in result and result['headers'] and 'sections' in result and result['sections']:
                # Obtener valores editados
                from app.utils.cosmos_helpers import get_slides_container
                
                # Obtener el contenedor
                container = get_slides_container()
                
                # Consultar valores editados por tipo
                query = """
                SELECT * FROM c 
                WHERE c.type = 'mine_to_port_edit' 
                AND c.status = 'active'
                ORDER BY c.edited_at DESC
                """
                
                # Ejecutar consulta
                edited_values = list(container.query_items(
                    query=query,
                    enable_cross_partition_query=True
                ))
                
                current_app.logger.info(f"Encontrados {len(edited_values)} valores editados en Cosmos DB")
                
                if edited_values:
                    # Para cada valor editado, actualizar el valor correspondiente en los datos
                    for edit in edited_values:
                        # Verificar todos los elementos necesarios
                        if not all(k in edit for k in ['indicator_id', 'date', 'value_type', 'value']):
                            continue
                        
                        current_indicator_id = edit['indicator_id']
                        value_type = edit['value_type']
                        value = edit['value']
                        
                        current_app.logger.debug(f"Aplicando edición: {current_indicator_id} - {edit['date']} - {value_type} = {value}")
                        
                        try:
                            # Convertir la fecha del formato ISO a DD MMM
                            edit_date = datetime.fromisoformat(edit['date'].replace('Z', '+00:00'))
                            # Probar con diferentes formatos de fecha
                            formats = [
                                '%d %b',      # Sin punto (ej: 09 abr)
                                '%d %b.',     # Con punto (ej: 09 abr.)
                                '%d %B',      # Mes completo (ej: 09 abril)
                                '%d-%m'       # Numérico (ej: 09-04)
                            ]
                            
                            # Generar todas las posibles representaciones de la fecha
                            date_formats = []
                            for fmt in formats:
                                try:
                                    date_str = edit_date.strftime(fmt)
                                    # Eliminar posible punto final si existe
                                    date_str = date_str.replace('.', '')
                                    date_formats.append(date_str)
                                except:
                                    pass
                            
                            # Para debugging
                            current_app.logger.debug(f"Fecha original: {edit['date']}")
                            current_app.logger.debug(f"Posibles formatos de fecha: {date_formats}")
                            current_app.logger.debug(f"Headers disponibles: {result['headers']}")
                            
                            # Buscar la sección y el indicador
                            found = False
                            affected_indicators = []  # Lista para almacenar indicadores afectados por la edición
                            
                            for section_name, indicators in result['sections'].items():
                                for indicator in indicators:
                                    # Verificar si este es el indicador correcto
                                    current_indicator_id = indicator.get('factory_name')
                                    if current_indicator_id == edit['indicator_id']:
                                        current_app.logger.debug(f"Encontrado indicador: {current_indicator_id}")
                                        affected_indicators.append(indicator)
                                        
                                        # Buscar índice de la fecha en los headers
                                        date_index = -1
                                        
                                        # Probar con todas las posibles representaciones de fecha
                                        for date_format in date_formats:
                                            for i, header in enumerate(result['headers']):
                                                # Normalizar el header (eliminar puntos)
                                                header_normalized = header.replace('.', '')
                                                
                                                # Comparar ignorando mayúsculas/minúsculas y puntos
                                                if header_normalized.lower() == date_format.lower():
                                                    date_index = i
                                                    current_app.logger.debug(f"Fecha encontrada en headers: '{header}' coincide con '{date_format}'")
                                                    break
                                            
                                            if date_index >= 0:
                                                break
                                        
                                        if date_index >= 0:
                                            # Actualizar el valor según el tipo
                                            value_type = edit['value_type']
                                            value = edit['value']
                                            
                                            if value_type == 'Real':
                                                # Actualizar el valor real
                                                indicator['real'][date_index] = value
                                                # Actualizar también en el array de filas
                                                for row in indicator.get('rows', []):
                                                    if row['name'] == 'Real':
                                                        row['values'][date_index] = value
                                                        found = True
                                                        current_app.logger.debug(f"✓ Actualizado valor Real para {current_indicator_id} en fecha {result['headers'][date_index]}")
                                                        break
                                            
                                                # Recalcular acumulado de 7 días con el nuevo valor
                                                # Obtener método de cálculo del documento editado o usar el predeterminado
                                                calculation_method = edit.get('calculation_method', None)
                                                
                                                if calculation_method is None:
                                                    # Si no se especificó en la edición, usar el método de la tabla
                                                    # Crear una nueva instancia del servicio para obtener el método de cálculo
                                                    calc_service = MineToPortService()
                                                    calculation_method = calc_service._get_calculation_method(current_indicator_id)
                                                
                                                current_app.logger.debug(f"Recalculando acumulado 7 días para {current_indicator_id} usando método: {calculation_method}")
                                                
                                                # Aplicar el cálculo según el método
                                                if calculation_method == 'sum':
                                                    # Suma simple de valores reales
                                                    valid_reals = [v for v in indicator['real'] if v is not None]
                                                    indicator['acumulado_7dias'] = sum(valid_reals) if valid_reals else None
                                                    current_app.logger.debug(f"Nuevo acumulado (suma): {indicator['acumulado_7dias']}")
                                                
                                                elif calculation_method == 'avg':
                                                    # Promedio de valores reales
                                                    valid_reals = [v for v in indicator['real'] if v is not None]
                                                    indicator['acumulado_7dias'] = sum(valid_reals) / len(valid_reals) if valid_reals else None
                                                    current_app.logger.debug(f"Nuevo acumulado (promedio): {indicator['acumulado_7dias']}")
                                                
                                                elif calculation_method == 'last':
                                                    # Último valor disponible
                                                    for val in reversed(indicator['real']):
                                                        if val is not None:
                                                            indicator['acumulado_7dias'] = val
                                                            break
                                                    current_app.logger.debug(f"Nuevo acumulado (último): {indicator['acumulado_7dias']}")
                                                
                                                elif calculation_method == 'custom':
                                                    # Para métodos personalizados, usar suma simple por ahora
                                                    valid_reals = [v for v in indicator['real'] if v is not None]
                                                    indicator['acumulado_7dias'] = sum(valid_reals) if valid_reals else None
                                                    current_app.logger.debug(f"Nuevo acumulado (personalizado): {indicator['acumulado_7dias']}")
                                                
                                                # Recalcular cumplimiento
                                                indicator['cumplimiento'] = None
                                                valid_pairs = 0
                                                sum_compliance = 0
                                                
                                                for i in range(len(indicator['real'])):
                                                    if indicator['real'][i] is not None and indicator['plan_mensual'][i] is not None and indicator['plan_mensual'][i] > 0:
                                                        compliance = (indicator['real'][i] / indicator['plan_mensual'][i]) * 100
                                                        sum_compliance += compliance
                                                        valid_pairs += 1
                                                
                                                if valid_pairs > 0:
                                                    indicator['cumplimiento'] = round(sum_compliance / valid_pairs, 1)
                                                    current_app.logger.debug(f"Nuevo cumplimiento: {indicator['cumplimiento']}")
                                            
                                            elif value_type == 'Plan':
                                                # Actualizar el valor del plan
                                                indicator['plan_mensual'][date_index] = value
                                                # Actualizar también en el array de filas
                                                for row in indicator.get('rows', []):
                                                    if row['name'] == 'Plan':
                                                        row['values'][date_index] = value
                                                        found = True
                                                        current_app.logger.debug(f"✓ Actualizado valor Plan para {current_indicator_id} en fecha {result['headers'][date_index]}")
                                                        break
                                            
                                                # Recalcular cumplimiento solamente
                                                indicator['cumplimiento'] = None
                                                valid_pairs = 0
                                                sum_compliance = 0
                                                
                                                for i in range(len(indicator['real'])):
                                                    if indicator['real'][i] is not None and indicator['plan_mensual'][i] is not None and indicator['plan_mensual'][i] > 0:
                                                        compliance = (indicator['real'][i] / indicator['plan_mensual'][i]) * 100
                                                        sum_compliance += compliance
                                                        valid_pairs += 1
                                                
                                                if valid_pairs > 0:
                                                    indicator['cumplimiento'] = round(sum_compliance / valid_pairs, 1)
                                                    current_app.logger.debug(f"Nuevo cumplimiento: {indicator['cumplimiento']}")
                                        else:
                                            current_app.logger.warning(f"❌ Fecha no encontrada en headers. Probados: {date_formats}")
                                            current_app.logger.warning(f"Headers disponibles: {result['headers']}")
                        except Exception as e:
                            current_app.logger.error(f"Error al procesar edición para {edit['indicator_id']}: {str(e)}")
                    
                    current_app.logger.info(f"Aplicados {len(edited_values)} valores editados")
            else:
                current_app.logger.warning("No se procesaron ediciones porque la estructura de datos no es válida")
                
        except Exception as e:
            current_app.logger.error(f"Error al aplicar valores editados: {str(e)}")
            current_app.logger.error(traceback.format_exc())
            # Continuar con el flujo normal, aunque falle la aplicación de ediciones
        
        return jsonify(result)
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener datos Mine to Port: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({
            'error': str(e),
            'headers': [],
            'sections': {},
            'message': 'Error interno del servidor al procesar la solicitud. Por favor, intente nuevamente más tarde o contacte al administrador del sistema.'
        }), 500

@mine_to_port_bp.route('/api/mine-to-port/export', methods=['POST'])
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def export_table():
    """Exportación simplificada sin uso de Matplotlib ni Tkinter para evitar errores de threading"""
    try:
        # Crear una respuesta JSON simple
        return jsonify({
            'success': True, 
            'message': 'Exportación deshabilitada en el backend. Por favor utilice la exportación del lado del cliente.',
            'sections': []
        })
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

def generate_table_image(data):
    """
    Genera una imagen de la tabla Mine to Port utilizando matplotlib
    
    Args:
        data: Datos de la tabla en formato JSON
        
    Returns:
        Objeto PIL Image con la tabla renderizada
    """
    # Extraer datos de la solicitud
    headers = data.get('headers', [])
    sections = data.get('sections', {})
    
    # Filtrar indicadores que no tienen datos (vacíos)
    filtered_sections = {}
    for section_name, indicators in sections.items():
        valid_indicators = []
        for indicator in indicators:
            # Verificar si hay al menos un valor real o un valor de plan
            if not indicator.get('rows', []):
                continue
                
            has_real_data = False
            has_plan_data = False
            
            for row in indicator.get('rows', []):
                if row['name'] == 'Real':
                    has_real_data = any(value is not None for value in row['values'])
                elif row['name'] == 'Plan':
                    has_plan_data = any(value is not None for value in row['values'])
            
            if has_real_data or has_plan_data:
                valid_indicators.append(indicator)
        
        if valid_indicators:
            filtered_sections[section_name] = valid_indicators
    
    # Usar secciones filtradas en lugar de las originales
    sections = filtered_sections
    
    # Si no hay secciones después de filtrar, devolver una imagen en blanco
    if not sections:
        fig, ax = plt.subplots(figsize=(12, 5))
        ax.text(0.5, 0.5, "No hay datos disponibles para mostrar", 
                ha='center', va='center', fontsize=14)
        ax.axis('off')
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight', pad_inches=0.1)
        buf.seek(0)
        plt.close(fig)
        return Image.open(buf)
    
    # Calcular el número total de filas para dimensionar la figura
    total_rows = 0
    for section_name, indicators in sections.items():
        # Cada indicador tiene dos filas: Real y Plan
        total_rows += len(indicators) * 2
    
    # Crear figura con dimensiones apropiadas
    fig_width = 12
    row_height = 0.4  # Altura de cada fila en pulgadas
    fig_height = (total_rows * row_height) + 1  # Añadir espacio para encabezados
    
    # Colores principales
    HEADER_BG = '#006064'  # Color verde-azulado para encabezados
    SECTION_BG = '#006064'  # Color para títulos de sección
    PLAN_ROW_BG = '#f9fafb'  # Color para filas de Plan
    REAL_ROW_BG = '#ffffff'  # Color para filas de Real
    
    # Colores para cumplimiento
    GREEN_BG = '#c6efce'  # Verde (≥100%)
    YELLOW_BG = '#ffeb9c'  # Amarillo (≥95% y <100%)
    RED_BG = '#ffc7ce'  # Rojo (<95%)
    
    # Crear figura
    fig, ax = plt.subplots(figsize=(fig_width, fig_height))
    ax.axis('off')  # Ocultar ejes
    
    # Preparar datos para la tabla
    table_data = []
    cell_colors = []
    
    # Encabezados de columna
    column_labels = ['KPI', 'Tipo'] + headers + ['Real vs Plan', '7 días', 'Cumpl.']
    
    # Variable para seguir la posición actual en la tabla
    current_row = 0
    section_indices = {}  # Para recordar las filas de inicio y fin de cada sección
    
    # Mapa para rastrear celdas que abarcan múltiples filas
    rowspan_cells = {}
    
    # Procesar cada sección y sus indicadores
    for section_name, indicators in sections.items():
        section_start_row = current_row
        
        for indicator in indicators:
            # Índices para las filas Real y Plan del indicador actual
            real_row_idx = current_row
            plan_row_idx = current_row + 1
            
            # Obtener valores para Real y Plan
            real_values = []
            plan_values = []
            
            # Obtener datos para Plan y Real de las filas estructuradas
            for row in indicator.get('rows', []):
                if row['name'] == 'Plan':
                    plan_values = row['values']
                elif row['name'] == 'Real':
                    real_values = row['values']
            
            # --- Fila para REAL ---
            real_row = []
            
            # Nombre del indicador (ocupará 2 filas)
            real_row.append(indicator['name'])
            
            # Tipo "Real"
            real_row.append('Real')
            
            # Valores reales para cada fecha
            for value in real_values:
                real_row.append(format_value(value, indicator['unit']) if value is not None else '')
            
            # Dejar espacio para Real vs Plan (se añadirá como imagen y ocupará 2 filas)
            real_row.append('')
            
            # Acumulado de 7 días (ocupará 2 filas)
            real_row.append(format_value(indicator.get('acumulado_7dias'), indicator['unit']) if indicator.get('acumulado_7dias') is not None else '')
            
            # Cumplimiento (ocupará 2 filas)
            if indicator.get('cumplimiento') is not None:
                real_row.append(f"{indicator['cumplimiento']}%")
            else:
                real_row.append('')
            
            # Colores para la fila Real
            real_colors = [REAL_ROW_BG] * len(column_labels)
            
            # --- Fila para PLAN ---
            plan_row = []
            
            # Celda vacía porque KPI abarca 2 filas
            plan_row.append('')  # Esta celda se compartirá con la de Real
            
            # Tipo "Plan"
            plan_row.append('Plan')
            
            # Valores plan para cada fecha
            for value in plan_values:
                plan_row.append(format_value(value, indicator['unit']) if value is not None else '')
            
            # Celdas vacías para Real vs Plan, 7 días y Cumplimiento
            # Estas celdas se compartirán con las de Real
            plan_row.extend(['', '', ''])
            
            # Colores para la fila Plan
            plan_colors = [PLAN_ROW_BG] * len(column_labels)
            
            # Aplicar color al cumplimiento según valor
            if indicator.get('cumplimiento') is not None:
                cumplimiento = indicator['cumplimiento']
                if cumplimiento >= 100:
                    real_colors[-1] = GREEN_BG
                elif cumplimiento >= 95:
                    real_colors[-1] = YELLOW_BG
                else:
                    real_colors[-1] = RED_BG
                # La celda de cumplimiento se compartirá entre Real y Plan
                plan_colors[-1] = real_colors[-1]
            
            # Añadir filas a los datos de la tabla
            table_data.append(real_row)
            table_data.append(plan_row)
            
            # Añadir colores a la matriz de colores
            cell_colors.append(real_colors)
            cell_colors.append(plan_colors)
            
            # Registrar las celdas que abarcan múltiples filas
            rowspan_cells[f"{real_row_idx},{0}"] = 2  # KPI abarca 2 filas
            
            # Columnas que abarcan 2 filas en cada indicador (Real vs Plan, 7 días, Cumplimiento)
            col_rvp = len(headers) + 2  # Índice de columna para Real vs Plan
            col_7d = col_rvp + 1        # Índice de columna para 7 días
            col_comp = col_7d + 1       # Índice de columna para Cumplimiento
            
            rowspan_cells[f"{real_row_idx},{col_rvp}"] = 2  # Real vs Plan abarca 2 filas
            rowspan_cells[f"{real_row_idx},{col_7d}"] = 2   # 7 días abarca 2 filas
            rowspan_cells[f"{real_row_idx},{col_comp}"] = 2 # Cumplimiento abarca 2 filas
            
            # Actualizar contador de filas
            current_row += 2
        
        # Guardar el rango de filas para esta sección
        section_indices[section_name] = (section_start_row, current_row - 1)
    
    # Verificar si hay datos para mostrar
    if not table_data:
        fig, ax = plt.subplots(figsize=(12, 5))
        ax.text(0.5, 0.5, "No hay datos disponibles para mostrar", 
                ha='center', va='center', fontsize=14)
        ax.axis('off')
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight', pad_inches=0.1)
        buf.seek(0)
        plt.close(fig)
        return Image.open(buf)
    
    # Crear la tabla completa
    table = ax.table(
        cellText=table_data,
        colLabels=column_labels,
        cellColours=cell_colors,
        cellLoc='center',
        loc='center',
        colWidths=[0.15, 0.08] + [0.06] * len(headers) + [0.10, 0.08, 0.08]
    )
    
    # Aplicar estilo a la tabla
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    
    # Estilo para encabezados de columna
    for j, cell in enumerate(table.get_celld()[(0, j)] for j in range(len(column_labels))):
        cell.set_facecolor(HEADER_BG)
        cell.set_text_props(color='white', fontweight='bold')
    
    # Aplicar rowspan a las celdas que lo necesitan
    for cell_key, rowspan in rowspan_cells.items():
        i, j = map(int, cell_key.split(','))
        if i == 0:  # Saltarse la fila de encabezados
            continue
            
        # Ajustar índice de fila para tener en cuenta la fila de encabezados
        i += 1
        
        # Obtener la celda actual
        if (i, j) in table.get_celld():
            cell = table.get_celld()[(i, j)]
            
            # Si es una celda que abarca múltiples filas, ajustar su altura
            if rowspan > 1:
                # Calcular la altura original de una celda
                orig_height = cell.get_height()
                
                # Establecer la nueva altura para abarcar múltiples filas
                new_height = orig_height * rowspan
                
                # Ajustar el tamaño y posición de la celda
                bbox = cell.get_bbox()
                cell.set_bounds(bbox.x0, bbox.y0, bbox.width, new_height)
                
                # Ocultar las celdas que están siendo abarcadas
                for r in range(1, rowspan):
                    if (i + r, j) in table.get_celld():
                        table.get_celld()[(i + r, j)].set_visible(False)
                        
    # Añadir títulos de sección verticales y aplicar estilos a las celdas
    current_section = None
    for (i, j), cell in table.get_celld().items():
        if i == 0:  # Saltarse la fila de encabezados
            continue
            
        # Encontrar a qué sección pertenece esta fila
        section_row = i - 1  # Restar 1 porque i comienza en 1 (fila de encabezados)
        
        for section_name, (start, end) in section_indices.items():
            if start <= section_row <= end:
                if current_section != section_name:
                    current_section = section_name
                break
        
        # Si la celda no es visible (por rowspan), continuar
        if not cell.get_visible():
            continue
            
        # Aplicar estilo según el tipo de celda
        if j == 0:  # Primera columna (KPI)
            # Aplicar estilo al nombre del indicador
            cell.set_text_props(ha='left', x=0.05, fontweight='bold')
        elif j == 1:  # Segunda columna (Tipo)
            cell_text = cell.get_text().get_text()
            if cell_text == 'Plan':
                # Aplicar estilo a la etiqueta "Plan"
                cell.set_text_props(ha='left', x=0.1, color='#4b5563')
            else:
                # Aplicar estilo a la etiqueta "Real"
                cell.set_text_props(ha='left', x=0.1, fontweight='500')
        else:
            # Alineación para valores numéricos
            row_type = 'real' if i % 2 == 1 else 'plan'
            
            if j == len(column_labels) - 1:  # Columna de cumplimiento
                cell.set_text_props(ha='center')
            elif j == len(column_labels) - 2:  # Columna de 7 días
                cell.set_text_props(ha='right')
            elif j == len(column_labels) - 3:  # Columna de Real vs Plan
                cell.set_text_props(ha='center')
            else:
                cell.set_text_props(ha='right')
            
            # Aplicar color de texto según tipo de fila
            if row_type == 'plan':
                cell.set_text_props(color='#4b5563')
            else:
                cell.set_text_props(color='#111827')
    
    # Añadir los gráficos de diferencia Real vs Plan
    indicators_list = []
    for section_indicators in sections.values():
        indicators_list.extend(section_indicators)
        
    for i, indicator in enumerate(indicators_list):
        # Índice de fila en la tabla (sumar 1 para saltarse encabezados, *2 porque cada indicador ocupa 2 filas)
        row_idx = i * 2 + 1
        
        # Obtener valores reales y plan
        real_values = []
        plan_values = []
        
        for row in indicator.get('rows', []):
            if row['name'] == 'Real':
                real_values = row['values']
            elif row['name'] == 'Plan':
                plan_values = row['values']
        
        # Crear gráfico de diferencias si hay datos
        diff_chart = create_diff_chart(real_values, plan_values)
        
        if diff_chart:
            # Convertir el gráfico a imagen
            buff = io.BytesIO()
            diff_chart.savefig(buff, format='png', dpi=100, transparent=True)
            buff.seek(0)
            diff_img = Image.open(buff)
            
            # Obtener la celda para el gráfico de diferencia
            cell = table.get_celld()[(row_idx, len(headers) + 2)]
            bbox = cell.get_bbox()
            
            # Calcular posición y tamaño para la imagen
            scale = 0.7  # Factor de escala para controlar el tamaño
            img_width = bbox.width * scale
            img_height = bbox.height * scale
            
            # Posición x, y
            x = (bbox.x0 + bbox.x1) / 2 - img_width / 2
            y = (bbox.y0 + bbox.y1) / 2 - img_height / 2
            
            # Modificar la celda para que sea transparente
            cell.set_text_props(alpha=0)
            
            # Añadir la imagen a la figura
            ax_img = fig.add_axes([x, y, img_width, img_height])
            ax_img.imshow(np.array(diff_img))
            ax_img.axis('off')
    
    # Añadir títulos de sección vertical
    for section_name, (start, end) in section_indices.items():
        # Calcular posición para el título vertical
        y_start = table.get_celld()[(start+1, 0)].get_y()  # +1 para compensar el encabezado
        y_end = table.get_celld()[(end+1, 0)].get_y() + table.get_celld()[(end+1, 0)].get_height()
        y_mid = (y_start + y_end) / 2
        
        # Añadir texto rotado para la sección
        ax.text(-0.05, y_mid, section_name, 
               rotation=90, 
               ha='center', 
               va='center', 
               fontsize=10, 
               fontweight='bold', 
               transform=ax.transAxes,
               color='white',
               bbox=dict(facecolor=SECTION_BG, boxstyle='round,pad=0.4'))
    
    # Ajustar layout y guardar
    plt.subplots_adjust(left=0.05)
    plt.tight_layout()
    
    # Convertir figura a imagen PIL
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight', pad_inches=0.1)
    buf.seek(0)
    
    # Crear imagen PIL
    image = Image.open(buf)
    
    # Cerrar figura para liberar memoria
    plt.close(fig)
    
    return image

# Función simplificada que no usa matplotlib/tkinter
def create_diff_chart(real_values, plan_values):
    """
    Versión simplificada que solo calcula diferencias sin generar gráficos
    """
    # Verificar si hay al menos una diferencia no nula
    valid_diff_exists = False
    
    diffs = []
    for i in range(len(real_values)):
        if real_values[i] is not None and plan_values[i] is not None:
            diff = real_values[i] - plan_values[i]
            diffs.append(diff)
            if diff != 0:  # Verificar si hay al menos una diferencia no nula
                valid_diff_exists = True
        else:
            diffs.append(None)
    
    # Devolver simplemente una indicación de si hay diferencias
    return valid_diff_exists

def format_value(value, unit):
    """
    Formatea un valor según su unidad, mostrando valores completos sin abreviaciones
    
    Args:
        value: Valor numérico
        unit: Unidad de medida
        
    Returns:
        Valor formateado como string
    """
    if value is None:
        return ''
    
    # Aplicar formato según la unidad
    if unit == '%':
        return f"{value:.1f}"
    elif unit in ['kt', 't', 'tmf']:
        # Mostrar valor completo sin abreviación
        return f"{value:.0f}"
    elif unit == 'Hm3':
        return f"{value:.2f}"
    else:
        # Formato general para otras unidades
        if isinstance(value, (int, float)):
            if value % 1 == 0:
                return f"{int(value)}"
            else:
                return f"{value:.1f}"
        return str(value)

@mine_to_port_bp.route('/api/mine-to-port/save-edits', methods=['POST'])
@login_required
@permission_required(Permission.VER_ANALISIS.value)
def save_edits():
    """Guarda los valores editados por el usuario en Cosmos DB"""
    try:
        # Obtener los datos de la solicitud
        data = request.json
        current_app.logger.info(f"Datos recibidos para edición: {data}")
        
        date = data.get('date')
        indicator_id = data.get('indicator_id')
        value_type = data.get('value_type')  # 'Real' o 'Plan'
        new_value = data.get('value')
        
        # Obtener método de cálculo para acumulado de 7 días (para recalcular después)
        calc_method = data.get('calculation_method', 'sum')  # Default a suma simple
        current_app.logger.info(f"Método de cálculo para acumulado: {calc_method}")
        
        # Validar datos recibidos
        if not all([date, indicator_id, value_type, new_value is not None]):
            current_app.logger.error(f"Faltan datos requeridos: date={date}, indicator_id={indicator_id}, value_type={value_type}, value={new_value}")
            return jsonify({'error': 'Faltan datos requeridos'}), 400
            
        # Convertir valor a número si es necesario
        try:
            new_value = float(new_value)
            current_app.logger.info(f"Valor convertido a número: {new_value}")
        except ValueError:
            current_app.logger.error(f"Error al convertir valor a número: {new_value}")
            return jsonify({'error': 'El valor debe ser numérico'}), 400
            
        # Convertir la fecha del formato de visualización al formato ISO
        try:
            # Extraer el día y mes
            day, month_abbr = date.split(' ')
            current_app.logger.debug(f"Día: {day}, Mes abreviado: {month_abbr}")
            
            # Mapeo de abreviaturas de mes a número
            month_map = {
                'Ene': 1, 'ene': 1, 'Ene.': 1, 'ene.': 1,
                'Feb': 2, 'feb': 2, 'Feb.': 2, 'feb.': 2,
                'Mar': 3, 'mar': 3, 'Mar.': 3, 'mar.': 3,
                'Abr': 4, 'abr': 4, 'Abr.': 4, 'abr.': 4,
                'May': 5, 'may': 5, 'May.': 5, 'may.': 5,
                'Jun': 6, 'jun': 6, 'Jun.': 6, 'jun.': 6,
                'Jul': 7, 'jul': 7, 'Jul.': 7, 'jul.': 7,
                'Ago': 8, 'ago': 8, 'Ago.': 8, 'ago.': 8,
                'Sep': 9, 'sep': 9, 'Sep.': 9, 'sep.': 9,
                'Oct': 10, 'oct': 10, 'Oct.': 10, 'oct.': 10,
                'Nov': 11, 'nov': 11, 'Nov.': 11, 'nov.': 11,
                'Dic': 12, 'dic': 12, 'Dic.': 12, 'dic.': 12
            }
            
            # Obtener número de mes
            month = month_map.get(month_abbr, 1)  # Default a enero si no se encuentra
            current_app.logger.debug(f"Número de mes: {month}")
            
            # Usar el año actual
            year = datetime.now().year
            
            # Crear fecha completa y convertir a ISO
            date_obj = datetime(year, month, int(day))
            iso_date = date_obj.isoformat()
            
            current_app.logger.info(f"Fecha convertida: {date} -> {iso_date}")
        except Exception as e:
            current_app.logger.error(f"Error al convertir la fecha: {e}")
            current_app.logger.error(traceback.format_exc())
            return jsonify({'error': f'Error al convertir la fecha: {e}'}), 400
        
        # Importar el helper para Cosmos DB
        from app.utils.cosmos_helpers import get_slides_container
        import uuid
        
        try:
            # Obtener el contenedor de Cosmos DB
            container = get_slides_container()
            
            # Verificar si ya existe una edición para este indicador y fecha
            query = f"""
            SELECT * FROM c 
            WHERE c.type = 'mine_to_port_edit' 
            AND c.indicator_id = '{indicator_id}' 
            AND c.date = '{iso_date}' 
            AND c.value_type = '{value_type}'
            AND c.status = 'active'
            """
            
            existing_edits = list(container.query_items(
                query=query,
                enable_cross_partition_query=True
            ))
            
            current_app.logger.info(f"Verificando ediciones existentes: {len(existing_edits)} encontradas")
            
            # Si ya existe, actualizar el valor
            if existing_edits:
                edit_doc = existing_edits[0]
                edit_doc['value'] = new_value
                edit_doc['edited_by'] = current_user.id
                edit_doc['edited_at'] = datetime.utcnow().isoformat()
                edit_doc['calculation_method'] = calc_method
                
                container.replace_item(
                    item=edit_doc['id'],
                    body=edit_doc
                )
                current_app.logger.info(f"Actualizada edición existente con ID: {edit_doc['id']}")
            else:
                # Crear documento para guardar en Cosmos
                edit_doc = {
                    'id': str(uuid.uuid4()),
                    'type': 'mine_to_port_edit',
                    'date': iso_date,
                    'indicator_id': indicator_id,
                    'value_type': value_type,
                    'value': new_value,
                    'edited_by': current_user.id,
                    'edited_at': datetime.utcnow().isoformat(),
                    'calculation_method': calc_method,
                    'status': 'active'
                }
                
                # Guardar en Cosmos DB
                container.create_item(body=edit_doc)
                current_app.logger.info(f"Creada nueva edición con ID: {edit_doc['id']}")
            
            # Recalcular valor acumulado de 7 días si es necesario
            # Esta lógica se aplicará cuando se carguen los datos en get_data
            
            return jsonify({'success': True, 'message': 'Valor actualizado correctamente'})
            
        except Exception as e:
            current_app.logger.error(f"Error al guardar en Cosmos DB: {str(e)}")
            current_app.logger.error(traceback.format_exc())
            return jsonify({'error': f'Error al guardar en Cosmos DB: {str(e)}'}), 500
            
    except Exception as e:
        import traceback
        current_app.logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500 
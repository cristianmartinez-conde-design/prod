import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from app.databricks.repositories.mine_to_port_repository import MineToPortRepository
import locale
from collections import OrderedDict

class MineToPortService:
    """Servicio para procesar datos del reporte Mine to Port"""
    
    def __init__(self):
        self.repository = MineToPortRepository()
        self.logger = logging.getLogger(__name__)
        
        # Configuración de la estructura de la tabla Mine to Port
        self.sections = {
            'Mina': [
                {'display_name': 'Extracción Mina (Ex Pit)', 'kpi_id': 'EXTRACCION_MINA', 'unit': 'kt'},
                {'display_name': 'Remanejo', 'kpi_id': 'REMANEJO', 'unit': 'kt'},
                {'display_name': 'Movimiento Mina', 'kpi_id': 'MOVIMIENTO_MINA', 'unit': 'kt'},
                {'display_name': 'Movimiento F9SE', 'kpi_id': 'MOVIMIENTO_F9SE', 'unit': 'kt'},
                {'display_name': 'Movimiento F10N', 'kpi_id': 'MOVIMIENTO_F10N', 'unit': 'kt'},
                {'display_name': 'Movimiento F11W', 'kpi_id': 'MOVIMIENTO_F11W', 'unit': 'kt'},
                {'display_name': 'Movimiento F12', 'kpi_id': 'MOVIMIENTO_F12N', 'unit': 'kt'},
                {'display_name': 'DF CAEX', 'kpi_id': 'DISPONIBILIDAD_FISICA_CAEX', 'unit': '%'},
                {'display_name': 'Rendimiento CAEX', 'kpi_id': 'RENDIMIENTO_CAEX', 'unit': 'Tph'},
                {'display_name': 'Factor de Carga', 'kpi_id': 'FACTOR_DE_CARGA', 'unit': 'kt'},
                {'display_name': 'UEBD CAEX', 'kpi_id': 'UEBD_CAEX', 'unit': '%'},
                {'display_name': 'Metros Perforados', 'kpi_id': None, 'unit': 'm'},
                {'display_name': 'Distancia Equivalente', 'kpi_id': 'DISTANCIA_EQUIVALENTE', 'unit': 'Km'},
                {'display_name': 'Velocidad', 'kpi_id': 'VELOCIDAD_CAEX', 'unit': 'km/h'},
                {'display_name': 'Transportado STMG', 'kpi_id': 'TRANSPORTADO_STMG', 'unit': 'kt'},
                {'display_name': 'Stockpile Planta', 'kpi_id': 'STOCKPILE_PLANTA', 'unit': 'kt'},
                {'display_name': 'Ley Cu Mina - Blockgrade', 'kpi_id': 'LEY_CU_MINA_CONCILIADO', 'unit': '%'}
            ],
            'Concentradora': [
                {'display_name': 'Tratamiento', 'kpi_id': 'PLANTA_CONCENTRADORA_TRATAMIENTO', 'unit': 'kt'},
                {'display_name': 'Rendimiento', 'kpi_id': 'RENDIMIENTO', 'unit': 'tph'},
                {'display_name': 'Coeficiente Marcha', 'kpi_id': 'COEFICIENTE_DE_MARCHA', 'unit': '%'},
                {'display_name': 'AxB', 'kpi_id': 'AXB', 'unit': '-'},
                {'display_name': 'F80', 'kpi_id': 'F80', 'unit': 'pulg'},
                {'display_name': 'Ley Cu - Laboratorio', 'kpi_id': 'PLANTA_CONCENTRADORA_LEY_CU', 'unit': '%'},
                {'display_name': 'Ley Mo- Laboratorio', 'kpi_id': 'PLANTA_CONCENTRADORA_LEY_MO', 'unit': 'ppm'},
                {'display_name': 'Recuperación Cu', 'kpi_id': 'PLANTA_CONCENTRADORA_RECUPERACION_CU', 'unit': '%'},
                {'display_name': 'Recuperación Global Mo', 'kpi_id': 'PLANTA_CONCENTRADORA_RECUPERACION_MO', 'unit': '%'},
                {'display_name': 'P80', 'kpi_id': 'P80', 'unit': 'μm'},
                {'display_name': 'Ley Concentrado Cu', 'kpi_id': 'LEY_CONCENTRADO_CU', 'unit': '%'},
                {'display_name': 'Concentrado Producido', 'kpi_id': 'CONCENTRADO_PRODUCIDO', 'unit': 't'},
                {'display_name': 'Cu fino producido', 'kpi_id': 'PLANTA_CONCENTRADORA_CU_FINO_PRODUCIDO', 'unit': 'tmf'},
                {'display_name': 'Fino Moly producido', 'kpi_id': 'PLANTA_CONCENTRADORA_MO_FINO_PRODUCIDO', 'unit': 'tmf'},
                {'display_name': 'Fino moly env pagable', 'kpi_id': 'PUERTO_FINO_MOLY_ENV_PAGABLE', 'unit': 'tmf'}
            ],
            'Aguas y Tranques': [
                {'display_name': 'Transportado STC', 'kpi_id': 'TRANSPORTADO_STC', 'unit': 't'},
                {'display_name': '% Sólidos STC', 'kpi_id': 'PORC_SOLIDOS_STC', 'unit': '%'},
                {'display_name': '% Sólidos STR', 'kpi_id': 'PORC_SOLIDOS_STR', 'unit': '%'},
                {'display_name': 'Captación Total', 'kpi_id': 'CAPTACION_TOTAL', 'unit': 'l/s'},
                {'display_name': 'Captación Sist. Choapa', 'kpi_id': 'CAPTACION_SIST_CHOAPA', 'unit': 'l/s'},
                {'display_name': 'Pozos SCR', 'kpi_id': 'POZOS_SCR', 'unit': 'l/s'},
                {'display_name': 'Envío Aguas Mina- Planta', 'kpi_id': 'ENVIO_AGUAS_MINA_PLANTA', 'unit': 'l/s'},
                {'display_name': 'Agua Fresca a Proceso', 'kpi_id': 'AGUA_FRESCA_A_PROCESO', 'unit': 'l/s'},
                {'display_name': 'Batimetría Mauro', 'kpi_id': 'BATIMETRIA_MAURO', 'unit': 'Hm3'},
                {'display_name': 'Recirculación Mauro', 'kpi_id': 'RECIRCULACION_MAURO', 'unit': 'l/s'},
                {'display_name': 'CM EB1', 'kpi_id': 'CM_EB1', 'unit': 'hr'},
                {'display_name': 'Arenas Producidas', 'kpi_id': 'ARENAS_PRODUCIDAS', 'unit': 't'},
                {'display_name': 'Arenas Compactadas', 'kpi_id': 'ARENAS_COMPACTADAS', 'unit': 't'}
            ],
            'Puerto': [
                {'display_name': 'Envío Desaladora Promedio Día', 'kpi_id': 'ENVIO_DESALADORA_PROMEDIO_DIA', 'unit': 'l/s'},
                {'display_name': 'Cu fino filtrado pagable', 'kpi_id': 'PUERTO_CU_FINO_FILTRADO_PAGABLE', 'unit': 'tmf'}
            ]
        }
    
    def get_mine_to_port_data(self, start_date, end_date):
        """
        Obtiene datos de mina a puerto para el periodo especificado.
        
        Args:
            start_date (str): Fecha inicial en formato ISO (YYYY-MM-DD)
            end_date (str): Fecha final en formato ISO (YYYY-MM-DD)
            
        Returns:
            dict: Datos procesados para mostrar en el reporte
        """
        self.logger.info(f"Obteniendo datos de mina a puerto desde {start_date} hasta {end_date}")
        
        # Verificar si se está solicitando datos para fechas futuras
        is_future_date = False
        try:
            today = datetime.now().date()
            end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
            is_future_date = end_dt > today
            if is_future_date:
                self.logger.info(f"Se están solicitando datos para fechas futuras: {end_date}")
        except Exception as e:
            self.logger.warning(f"Error al verificar si es fecha futura: {str(e)}")
        
        # Obtener datos crudos
        try:
            raw_data = self.repository.get_daily_indicators(start_date, end_date)
        except Exception as repo_error:
            self.logger.error(f"Error al obtener datos del repositorio: {str(repo_error)}")
            import traceback
            self.logger.error(traceback.format_exc())
            return self._get_empty_response(start_date, end_date, is_future=is_future_date)
        
        # Verificar si hay datos
        if raw_data.empty:
            self.logger.warning(f"No se encontraron datos para el periodo {start_date} a {end_date}")
            return self._get_empty_response(start_date, end_date, is_future=is_future_date)
        
        # Convertir columna de fecha a datetime si no lo es ya
        if not pd.api.types.is_datetime64_dtype(raw_data['fecha']):
            raw_data['fecha'] = pd.to_datetime(raw_data['fecha'])
        
        # Procesar los datos para obtener la estructura base
        result = self._process_raw_data(raw_data)
        
        # Si es fecha futura y el resultado tiene el flag correspondiente, 
        # devolver una estructura especial con secciones vacías
        if 'future_date' in result and result['future_date']:
            self.logger.info("Devolviendo estructura para fechas futuras con secciones vacías")
            # Añadir secciones vacías pero con la estructura correcta
            sections = {}
            
            # Crear secciones vacías para mantener la estructura
            for section_name, indicators in self.sections.items():
                section_data = []
                
                for indicator in indicators:
                    indicator_id = indicator['kpi_id']
                    indicator_name = indicator['display_name']
                    indicator_unit = indicator['unit']
                    
                    if not indicator_id:
                        continue
                    
                    # Crear estructura vacía para este indicador
                    empty_indicator = {
                        'name': indicator_name,
                        'unit': indicator_unit,
                        'factory_name': indicator_id,
                        'real': [None] * len(result['headers']),
                        'plan_semanal': [None] * len(result['headers']),
                        'plan_mensual': [None] * len(result['headers']),
                        'cumplimiento': None,
                        'rows': [
                            {'name': 'Plan', 'values': [None] * len(result['headers'])},
                            {'name': 'Real', 'values': [None] * len(result['headers'])}
                        ]
                    }
                    
                    section_data.append(empty_indicator)
                
                if section_data:
                    sections[section_name] = section_data
            
            result['sections'] = sections
            return result
        
        # Para fechas no futuras, procesamos normalmente
        # Para cada sección e indicador definidos en self.sections
        processed_sections = {}
        
        # Procesar primero las secciones en un diccionario temporal
        for section_name, indicators in self.sections.items():
            section_data = []
            
            for indicator in indicators:
                indicator_id = indicator['kpi_id']
                indicator_name = indicator['display_name']
                indicator_unit = indicator['unit']
                
                # Si el KPI no existe, continuar al siguiente
                if not indicator_id:
                    continue
                
                # Filtrar datos para este indicador
                indicator_data = raw_data[raw_data['id_kpi'] == indicator_id]
                
                if indicator_data.empty:
                    self.logger.debug(f"No hay datos para el indicador {indicator_id}")
                    continue
                
                # Procesar indicador
                try:
                    indicator_dict = self._process_indicator(indicator_id, indicator_name, indicator_data, result['headers'], indicator_unit)
                    
                    # Solo agregar si hay datos
                    if indicator_dict:
                        section_data.append(indicator_dict)
                except Exception as indicator_error:
                    self.logger.error(f"Error procesando indicador {indicator_id}: {str(indicator_error)}")
                    import traceback
                    self.logger.error(traceback.format_exc())
                    # Continuar con el siguiente indicador
                    continue
            
            # Solo agregar la sección si tiene al menos un indicador con datos
            if section_data:
                processed_sections[section_name] = section_data
        
        # Ordenar las secciones en el orden deseado
        # Usar OrderedDict para mantener el orden
        
        # Definir el orden específico de las secciones
        section_order = ['Mina', 'Concentradora', 'Aguas y Tranques', 'Puerto']
        ordered_sections = OrderedDict()
        
        # Agregar las secciones en el orden definido
        for section_name in section_order:
            if section_name in processed_sections:
                ordered_sections[section_name] = processed_sections[section_name]
                self.logger.info(f"Agregando sección en orden: {section_name}")
        
        # Verificar si hay secciones adicionales (no especificadas en el orden)
        for section_name, section_data in processed_sections.items():
            if section_name not in ordered_sections:
                ordered_sections[section_name] = section_data
                self.logger.info(f"Agregando sección adicional: {section_name}")
        
        # Imprimir el orden final para verificación
        self.logger.info(f"Orden final de secciones: {list(ordered_sections.keys())}")
        
        # Asignar las secciones ordenadas al resultado
        result['sections'] = ordered_sections
        
        # Verificar que el resultado tenga datos
        if not result['sections']:
            self.logger.warning("No se pudieron procesar secciones con datos válidos")
            return self._get_empty_response(start_date, end_date, is_future=is_future_date)
        
        return result
    
    def _calculate_compliance(self, real_values, plan_values):
        """
        Calcula el porcentaje de cumplimiento entre valores reales y planificados
        
        Args:
            real_values: Lista de valores reales
            plan_values: Lista de valores planificados
            
        Returns:
            Porcentaje de cumplimiento o None si no hay datos suficientes
        """
        # Filtrar valores None
        valid_pairs = [(r, p) for r, p in zip(real_values, plan_values) if r is not None and p is not None and p != 0]
        
        if not valid_pairs:
            return None
        
        # Calcular el acumulado de valores reales y planificados
        total_real = sum(r for r, _ in valid_pairs)
        total_plan = sum(p for _, p in valid_pairs)
        
        if total_plan == 0:
            return None
        
        # Calcular el porcentaje de cumplimiento
        return round((total_real / total_plan) * 100, 0)
    
    def _get_empty_response(self, start_date=None, end_date=None, is_future=False):
        """
        Crea una respuesta vacía con la estructura esperada
        
        Args:
            start_date (str, optional): Fecha inicial en formato ISO (YYYY-MM-DD)
            end_date (str, optional): Fecha final en formato ISO (YYYY-MM-DD)
            is_future (bool): Indica si se están solicitando fechas futuras
            
        Returns:
            Diccionario con estructura vacía
        """
        # Usar fechas proporcionadas, o generar fechas por defecto (última semana)
        if start_date and end_date:
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
                end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
            except ValueError:
                # Si hay error en el formato, usar fechas por defecto
                today = datetime.now().date()
                start_dt = today - timedelta(days=7)
                end_dt = today
        else:
            today = datetime.now().date()
            start_dt = today - timedelta(days=7)
            end_dt = today
            
        # Generar fechas en el rango
        dates = [start_dt + timedelta(days=i) for i in range((end_dt - start_dt).days + 1)]
        
        # Intentar configurar locale a español para las fechas
        try:
            import locale
            locale.setlocale(locale.LC_TIME, 'es_ES.UTF-8')
        except:
            try:
                locale.setlocale(locale.LC_TIME, 'es_ES')
            except:
                self.logger.warning("No se pudo configurar el locale a español")
        
        # Crear headers sin punto al final y en español
        headers = []
        for date in dates:
            try:
                # Formato de fecha en español pero sin el punto final
                date_str = date.strftime('%d %b').lower()
                # Eliminar posible punto al final
                date_str = date_str.replace('.', '')
                headers.append(date_str)
            except:
                # Fallback simple en caso de error
                headers.append(date.strftime("%d/%m"))
        
        result = {
            'headers': headers,
            'start_date': start_dt.strftime('%Y-%m-%d'),
            'end_date': end_dt.strftime('%Y-%m-%d'),
            'sections': {}
        }
        
        # Si es una fecha futura, añadir el indicador
        if is_future:
            result['future_date'] = True
        
        # Preparar datos por sección
        sections_data = {}
        for section_name, indicators in self.sections.items():
            section_data = []
            for indicator in indicators:
                if not indicator['kpi_id']:
                    continue
                    
                section_data.append({
                    'name': indicator['display_name'],
                    'unit': indicator['unit'],
                    'factory_name': indicator['kpi_id'],
                    'real': [None] * len(dates),
                    'plan_semanal': [None] * len(dates),
                    'plan_mensual': [None] * len(dates),
                    'cumplimiento': None,
                    'rows': [
                        {'name': 'Plan', 'values': [None] * len(dates)},
                        {'name': 'Real', 'values': [None] * len(dates)}
                    ]
                })
            
            # Solo agregar la sección si tiene al menos un indicador
            if section_data:
                result['sections'][section_name] = section_data
        
        return result
    
    def save_edited_value(self, date, indicator_id, value_type, new_value):
        """
        Guarda un valor editado manualmente para un indicador específico
        
        Args:
            date: Fecha del valor en formato DD MMM (ej: 10 Ene)
            indicator_id: ID del indicador (factory_name)
            value_type: Tipo de valor ('Real' o 'Plan')
            new_value: Nuevo valor numérico
            
        Returns:
            Boolean indicando si la operación fue exitosa
        """
        try:
            self.logger.info(f"Guardando valor editado: {indicator_id} - {date} - {value_type} = {new_value}")
            
            # Convertir tipo de valor al formato usado en la BD
            db_value_type = value_type
            if value_type == 'Plan':
                # En la base de datos, el Plan se guarda como 'St' (Standard - Plan Mensual)
                db_value_type = 'St'
            
            # Convertir la fecha del formato de visualización al formato de BD
            # Convertir '10 Ene' a una fecha completa utilizando el año actual
            try:
                # Extraer el día y mes
                day, month_abbr = date.split(' ')
                
                # Mapeo de abreviaturas de mes a número
                month_map = {
                    'Ene': 1, 'Feb': 2, 'Mar': 3, 'Abr': 4, 'May': 5, 'Jun': 6,
                    'Jul': 7, 'Ago': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dic': 12
                }
                
                # Obtener número de mes
                month = month_map.get(month_abbr, 1)  # Default a enero si no se encuentra
                
                # Usar el año actual
                year = datetime.now().year
                
                # Crear fecha completa
                db_date = datetime(year, month, int(day)).strftime('%Y-%m-%d')
                
                self.logger.info(f"Fecha convertida: {date} -> {db_date}")
            except Exception as e:
                self.logger.error(f"Error al convertir la fecha: {e}")
                return False
            
            # Llamar al repositorio para guardar el valor
            result = self.repository.save_indicator_value(
                indicator_id=indicator_id,
                date=db_date,
                value_type=db_value_type,
                value=new_value
            )
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error al guardar valor editado: {str(e)}")
            return False 

    def _process_raw_data(self, raw_data):
        """
        Procesa los datos crudos para obtener la estructura base del reporte
        
        Args:
            raw_data: DataFrame con los datos crudos
            
        Returns:
            dict: Estructura base del reporte
        """
        # Verificar que el DataFrame tenga la columna 'fecha'
        if 'fecha' not in raw_data.columns:
            self.logger.error("Los datos no tienen la columna 'fecha'")
            return self._get_empty_response()
        
        # Obtener el rango de fechas (7 días)
        min_date = raw_data['fecha'].min()
        max_date = raw_data['fecha'].max()
        
        self.logger.info(f"Procesando datos para el rango: {min_date.strftime('%Y-%m-%d')} a {max_date.strftime('%Y-%m-%d')}")
        
        # Verificar si hay suficientes datos para las columnas requeridas
        required_cols = ['id_kpi', 'tipo_dato', 'valor']
        missing_cols = [col for col in required_cols if col not in raw_data.columns]
        
        # Si hay columnas faltantes pero tenemos fecha, es posible que estemos manejando fechas futuras
        # En este caso, continuamos con el procesamiento para al menos mostrar las fechas
        if missing_cols and 'fecha' in raw_data.columns:
            self.logger.warning(f"Faltan columnas requeridas para algunos datos: {missing_cols}. Posiblemente fechas futuras.")
            # Para fechas futuras, creamos un DataFrame con las columnas mínimas necesarias
            # pero seguimos adelante para al menos mostrar las fechas en la tabla
            if not raw_data.empty and all(col in raw_data.columns for col in ['fecha']):
                # Generar fechas únicas
                fechas_unicas = raw_data['fecha'].dt.date.unique()
                self.logger.info(f"Procesando {len(fechas_unicas)} fechas únicas")
                
                # Crear headers (formato español)
                headers = []
                
                # Intentar configurar locale a español
                try:
                    import locale
                    locale.setlocale(locale.LC_TIME, 'es_ES.UTF-8')
                except:
                    try:
                        locale.setlocale(locale.LC_TIME, 'es_ES')
                    except:
                        self.logger.warning("No se pudo configurar el locale a español")
                
                # Formatear fechas
                for fecha in sorted(fechas_unicas):
                    try:
                        # Intentar formatear en español
                        fecha_dt = datetime.combine(fecha, datetime.min.time())
                        fecha_str = fecha_dt.strftime('%d %b').lower()
                        
                        # Eliminar punto al final si existe
                        fecha_str = fecha_str.replace('.', '')
                        
                        headers.append(fecha_str)
                    except Exception as e:
                        self.logger.error(f"Error al formatear fecha {fecha}: {str(e)}")
                        # Usar formato básico como fallback
                        headers.append(fecha.strftime("%d/%m"))
                
                # Para el caso de fechas futuras, devolvemos una estructura mínima 
                # con fechas, pero sin datos de KPI
                return {
                    'headers': headers,
                    'start_date': min_date.strftime('%Y-%m-%d'),
                    'end_date': max_date.strftime('%Y-%m-%d'),
                    'future_date': True  # Indicador de que estamos mostrando fechas futuras
                }
        elif missing_cols:
            # Si faltan columnas y no podemos procesar, devolvemos respuesta vacía
            self.logger.error(f"Faltan columnas requeridas en los datos: {missing_cols}")
            return self._get_empty_response()
        
        # Procesar datos normalmente para fechas no futuras
        # Obtener fechas únicas
        fechas_unicas = raw_data['fecha'].dt.date.unique()
        self.logger.info(f"Procesando {len(fechas_unicas)} fechas únicas")
        
        # Crear headers (formato español)
        headers = []
        
        # Intentar configurar locale a español
        try:
            import locale
            locale.setlocale(locale.LC_TIME, 'es_ES.UTF-8')
        except:
            try:
                locale.setlocale(locale.LC_TIME, 'es_ES')
            except:
                self.logger.warning("No se pudo configurar el locale a español")
        
        # Formatear fechas
        for fecha in sorted(fechas_unicas):
            try:
                # Intentar formatear en español
                fecha_dt = datetime.combine(fecha, datetime.min.time())
                fecha_str = fecha_dt.strftime('%d %b').lower()
                
                # Eliminar punto al final si existe
                fecha_str = fecha_str.replace('.', '')
                
                headers.append(fecha_str)
            except Exception as e:
                self.logger.error(f"Error al formatear fecha {fecha}: {str(e)}")
                # Usar formato básico como fallback
                headers.append(fecha.strftime("%d/%m"))
        
        return {
            'headers': headers,
            'start_date': min_date.strftime('%Y-%m-%d'),
            'end_date': max_date.strftime('%Y-%m-%d')
        }

    def _process_indicator(self, indicator_id, indicator_name, indicator_data, headers, unit):
        """
        Procesa los datos de un indicador específico
        
        Args:
            indicator_id: ID del indicador
            indicator_name: Nombre del indicador para mostrar
            indicator_data: DataFrame con datos del indicador
            headers: Lista de encabezados de fecha
            unit: Unidad de medida del indicador
            
        Returns:
            Diccionario con datos procesados del indicador
        """
        try:
            # Log para depuración
            self.logger.debug(f"Procesando indicador: {indicator_id} - {indicator_name}")
            self.logger.debug(f"Formato de headers: {headers}")
            
            # Inicializar arrays para valores
            real_values = [None] * len(headers)
            weekly_plan_values = [None] * len(headers)
            monthly_plan_values = [None] * len(headers)
            is_editable = [False] * len(headers) # Array para controlar editabilidad
            
            # Obtener fecha actual para controlar editabilidad
            today = datetime.now().date()
            
            # Fechas de la base de datos
            db_dates = indicator_data['fecha'].dt.date.unique()
            self.logger.debug(f"Fechas de BD para {indicator_id}: {db_dates}")
            
            # Para cada fecha en los headers
            for i, header in enumerate(headers):
                try:
                    # Extraer día y mes del header (formato 'DD MMM')
                    parts = header.split(' ')
                    if len(parts) == 2:
                        day_str, month_abbr = parts
                        
                        # Buscar fecha correspondiente en los datos
                        for db_date in db_dates:
                            # Obtener día y mes de la fecha de BD
                            db_day = db_date.day
                            # Obtener abreviatura del mes sin punto
                            db_month_abbr = db_date.strftime('%b').replace('.', '')
                            
                            # Comparar día y mes abreviado (ignorando mayúsculas/minúsculas)
                            if (int(day_str) == db_day and 
                                db_month_abbr.lower() == month_abbr.lower()):
                                
                                # Verificar si es exactamente el día actual (último día)
                                is_last_day = (i == len(headers) - 1)
                                is_editable[i] = is_last_day
                                
                                # Filtrar datos para esta fecha
                                date_data = indicator_data[indicator_data['fecha'].dt.date == db_date]
                                
                                # Datos Reales
                                real_row = date_data[date_data['tipo_dato'] == 'Real']
                                if not real_row.empty:
                                    real_values[i] = float(real_row.iloc[0]['valor']) if pd.notna(real_row.iloc[0]['valor']) else None
                                
                                # Plan Semanal
                                ps_row = date_data[date_data['tipo_dato'] == 'Ps']
                                if not ps_row.empty:
                                    weekly_plan_values[i] = float(ps_row.iloc[0]['valor']) if pd.notna(ps_row.iloc[0]['valor']) else None
                                
                                # Plan Mensual
                                st_row = date_data[date_data['tipo_dato'] == 'St']
                                if not st_row.empty:
                                    monthly_plan_values[i] = float(st_row.iloc[0]['valor']) if pd.notna(st_row.iloc[0]['valor']) else None
                                
                                break
                except Exception as date_error:
                    self.logger.error(f"Error procesando fecha {header} para {indicator_id}: {str(date_error)}")
                    # Continuar con la siguiente fecha
                    continue
            
            # Debug: imprimir valores obtenidos
            self.logger.debug(f"Valores reales para {indicator_id}: {real_values}")
            self.logger.debug(f"Valores plan para {indicator_id}: {monthly_plan_values}")
            
            # Determinar el método de cálculo según el tipo de KPI
            calculation_method = self._get_calculation_method(indicator_id)
            
            # Calcular acumulado de 7 días según el método adecuado
            acumulado_7dias_real = self._calculate_7days_value(real_values, calculation_method, indicator_id)
            acumulado_7dias_plan = self._calculate_7days_value(monthly_plan_values, calculation_method, indicator_id)
            
            # Calcular cumplimiento entre acumulados de 7 días
            cumplimiento_7dias = None
            if acumulado_7dias_real is not None and acumulado_7dias_plan is not None and acumulado_7dias_plan != 0:
                cumplimiento_7dias = round((acumulado_7dias_real / acumulado_7dias_plan) * 100, 0)
            
            # Calcular cumplimiento de datos diarios
            cumplimiento = self._calculate_compliance(real_values, monthly_plan_values)
            
            # Calcular diferencias para gráfico
            diffs = [None] * len(headers)
            for i in range(len(headers)):
                if real_values[i] is not None and monthly_plan_values[i] is not None:
                    diffs[i] = real_values[i] - monthly_plan_values[i]
            
            # Crear arreglo de filas (Plan/Real)
            rows = []
            
            # Fila para Plan (Mensual tiene prioridad sobre Semanal si ambos están disponibles)
            plan_row = {
                'name': 'Plan',
                'values': []
            }
            
            # Fila para Real
            real_row = {
                'name': 'Real',
                'values': []
            }
            
            # Llenar los valores para cada fecha
            for i in range(len(headers)):
                # Priorizar Plan Mensual, si no está disponible usar Plan Semanal
                plan_value = monthly_plan_values[i] if monthly_plan_values[i] is not None else weekly_plan_values[i]
                plan_row['values'].append(plan_value)
                real_row['values'].append(real_values[i])
            
            rows.append(plan_row)
            rows.append(real_row)
            
            # Verificar si tenemos al menos un valor real o un valor de plan
            has_real_data = any(v is not None for v in real_values)
            has_plan_data = any(v is not None for v in monthly_plan_values) or any(v is not None for v in weekly_plan_values)
            
            if not has_real_data and not has_plan_data:
                self.logger.warning(f"No hay datos válidos para el indicador {indicator_id}")
                return None
            
            # Agregar a los datos de la sección
            return {
                'name': indicator_name,
                'unit': unit,  # Asegurar que la unidad esté incluida
                'factory_name': indicator_id,
                'real': real_values,
                'plan_semanal': weekly_plan_values,
                'plan_mensual': monthly_plan_values,
                'cumplimiento': cumplimiento,
                'acumulado_7dias_real': acumulado_7dias_real,
                'acumulado_7dias_plan': acumulado_7dias_plan,
                'cumplimiento_7dias': cumplimiento_7dias,
                'calculation_method': calculation_method,
                'diferencias': diffs,
                'rows': rows,
                'is_editable': is_editable  # Array para controlar editabilidad
            }
            
        except Exception as e:
            self.logger.error(f"Error procesando indicador {indicator_id}: {str(e)}")
            import traceback
            self.logger.error(traceback.format_exc())
            return None
            
    def _get_calculation_method(self, indicator_id):
        """
        Determina el método de cálculo para el acumulado de 7 días según el indicador
        
        Args:
            indicator_id: ID del indicador
            
        Returns:
            String con el método de cálculo ('sum', 'avg', 'last', 'custom')
        """
        # Mapeo de indicadores a métodos de cálculo
        calculation_methods = {
            # Indicadores con suma simple
            'EXTRACCION_MINA': 'sum',
            'REMANEJO': 'sum',
            'MOVIMIENTO_MINA': 'sum',
            'EXTRACCION_MINA_F9SE': 'sum',
            'EXTRACCION_MINA_F10N': 'sum',
            'EXTRACCION_MINA_F11W': 'sum',
            'EXTRACCION_MINA_F12N': 'sum',
            'TRANSPORTADO_STMG': 'sum',
            'PLANTA_CONCENTRADORA_TRATAMIENTO': 'sum',
            'CONCENTRADO_PRODUCIDO': 'sum',
            'PLANTA_CONCENTRADORA_CU_FINO_PRODUCIDO': 'sum',
            'PLANTA_CONCENTRADORA_MO_FINO_PRODUCIDO': 'sum',
            'PUERTO_FINO_MOLY_ENV_PAGABLE': 'sum',
            'TRANSPORTADO_STC': 'sum',
            'CAPTACION_TOTAL': 'sum',
            'RECIRCULACION_MAURO': 'sum',
            'ARENAS_PRODUCIDAS': 'sum',
            'ARENAS_COMPACTADAS': 'sum',
            'PUERTO_CU_FINO_FILTRADO_PAGABLE': 'sum',
            
            # Indicadores con promedio
            'DISPONIBILIDAD_FISICA_CAEX': 'avg',
            'RENDIMIENTO_CAEX': 'avg',
            'FACTOR_DE_CARGA': 'avg',
            'UEBD_CAEX': 'avg',
            'DISTANCIA_EQUIVALENTE': 'avg',
            'VELOCIDAD_CAEX': 'avg',
            'RENDIMIENTO': 'avg',
            'COEFICIENTE_DE_MARCHA': 'avg',
            'AXB': 'avg',
            'F80': 'avg',
            'P80': 'avg',
            'PORC_SOLIDOS_STR': 'avg',
            'CAPTACION_SIST_CHOAPA': 'avg',
            'PORC_SOLIDOS_STC': 'avg',
            
            # Indicadores con último valor
            'STOCKPILE_PLANTA': 'last',
            'BATIMETRIA_MAURO': 'last',
            
            # Indicadores con cálculos personalizados
            'LEY_CU_MINA_CONCILIADO': 'custom',
            'PLANTA_CONCENTRADORA_LEY_CU': 'custom',
            'PLANTA_CONCENTRADORA_RECUPERACION_CU': 'custom',
            'LEY_CONCENTRADO_CU': 'custom'
        }
        
        # Retornar método de cálculo o default a suma simple
        return calculation_methods.get(indicator_id, 'sum')
        
    def _calculate_7days_value(self, values, calculation_method, indicator_id=None):
        """
        Calcula el valor acumulado de 7 días según el método especificado
        
        Args:
            values: Lista de valores a acumular
            calculation_method: Método de cálculo ('sum', 'avg', 'last', 'custom')
            indicator_id: ID del indicador (opcional, para cálculos personalizados)
            
        Returns:
            Valor acumulado calculado
        """
        # Filtrar valores no nulos
        valid_values = [v for v in values if v is not None]
        
        # Si no hay valores válidos, retornar None
        if not valid_values:
            return None
            
        # Aplicar el método de cálculo apropiado
        if calculation_method == 'sum':
            # Suma simple de los valores
            return sum(valid_values)
        
        elif calculation_method == 'avg':
            # Promedio de los valores
            return sum(valid_values) / len(valid_values)
        
        elif calculation_method == 'last':
            # Último valor disponible
            for val in reversed(values):
                if val is not None:
                    return val
            return None
        
        elif calculation_method == 'custom':
            # Por ahora simplemente retornar la suma para cálculos personalizados
            # En el futuro, implementar cálculos específicos para cada indicador
            self.logger.debug(f"Usando cálculo personalizado para {indicator_id}")
            return sum(valid_values)
        
        # Default a suma simple
        return sum(valid_values) 
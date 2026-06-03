from app.databricks.services.time_series_service import TimeSeriesService
from datetime import datetime, timedelta
import logging
import uuid
import pandas as pd
import json
from app.models.slides import Presentation, Slide
from app.utils.cosmos_helpers import get_slides_container
import os

from app.services.auto_chart_service import AutoChartService
from app.models.reports import Report
from app.db import db
from app.config import Config

class AutoReportService:
    """Servicio para la generación automática de reportes KPI"""
    
    def __init__(self):
        self.time_series_service = TimeSeriesService()
        self.logger = logging.getLogger(__name__)
        self.auto_chart_service = AutoChartService()
        self.kpi_groups = {
            "Mina": [
                {"name": "Extraccion Mina", "id": "EXTRACCION_MINA"},
                {"name": "Remanejo", "id": "REMANEJO"},
                {"name": "Movimiento Mina", "id": "MOVIMIENTO_MINA"},
                {"name": "Movimiento Mina F9SE", "id": "MOVIMIENTO_F9SE"},
                {"name": "Movimiento Mina F10N", "id": "MOVIMIENTO_F10N"},
                {"name": "Movimiento Mina F11W", "id": "MOVIMIENTO_F11W"},
                {"name": "Movimiento Mina F12N", "id": "MOVIMIENTO_F12N"},
                {"name": "DF Caex", "id": "DISPONIBILIDAD_FISICA_CAEX"},
                {"name": "Rendimiento Caex", "id": "RENDIMIENTO_CAEX"},
                {"name": "Factor de Carga", "id": "FACTOR_DE_CARGA"},
                {"name": "UEBD Caex", "id": "UEBD_CAEX"},
                {"name": "Metros Perforados", "id": "-"},
                {"name": "Distancia Equivalente", "id": "DISTANCIA_EQUIVALENTE"},
                {"name": "Velocidad Caex", "id": "VELOCIDAD_CAEX"},
                {"name": "Trasportado STMG", "id": "TRANSPORTADO_STMG"},
                {"name": "Stockpile Planta", "id": "STOCKPILE_PLANTA"},
                {"name": "Ley Cu Mina - Blockgrade", "id": "LEY_CU_MINA_CONCILIADO"}
            ],
            "Concentradora": [
                {"name": "Tratamiento", "id": "PLANTA_CONCENTRADORA_TRATAMIENTO"},
                {"name": "Rendimiento", "id": "RENDIMIENTO"},
                {"name": "Coeficiente Marcha", "id": "COEFICIENTE_DE_MARCHA"},
                {"name": "AxB", "id": "AXB"},
                {"name": "F80", "id": "F80"},
                {"name": "Ley Cu Laboratorio", "id": "PLANTA_CONCENTRADORA_LEY_CU"},
                {"name": "Recuperacion Cu", "id": "PLANTA_CONCENTRADORA_RECUPERACION_CU"},
                {"name": "P80", "id": "P80"},
                {"name": "Ley Concentrado Cu", "id": "LEY_CONCENTRADO_CU"},
                {"name": "Concentrado Producido", "id": "CONCENTRADO_PRODUCIDO"},
                {"name": "Cu fino producido", "id": "PLANTA_CONCENTRADORA_CU_FINO_PRODUCIDO"},
                {"name": "Fino Moly producido", "id": "PLANTA_CONCENTRADORA_MO_FINO_PRODUCIDO"},
                {"name": "Fino moly env pagable", "id": "PUERTO_FINO_MOLY_ENV_PAGABLE"}
            ],
            "Agua y tranques": [
                {"name": "Transportado STC", "id": "TRANSPORTADO_STC"},
                {"name": "% solidos stc", "id": "PORC_SOLIDOS_STC"},
                {"name": "% solidos str", "id": "PORC_SOLIDOS_STR"},
                {"name": "Captacion total", "id": "CAPTACION_TOTAL"},
                {"name": "Captacion sistema choapa", "id": "CAPTACION_SIST_CHOAPA"},
                {"name": "Batimetria Mauro", "id": "BATIMETRIA_MAURO"},
                {"name": "Recirculacion Mauro", "id": "RECIRCULACION_MAURO"},
                {"name": "Arenas Producidas", "id": "ARENAS_PRODUCIDAS"},
                {"name": "Arenas Compactadas", "id": "ARENAS_COMPACTADAS"}
            ],
            "Puerto": [
                {"name": "Envio Desaladora Promedio Dia", "id": "ENVIO_DESALADORA_PROMEDIO_DIA"},
                {"name": "Cu fino filtrado pagable", "id": "PUERTO_CU_FINO_FILTRADO_PAGABLE"}
            ]
        }
        
        # Carpeta para almacenar reportes
        self.reports_dir = os.path.join(Config.UPLOAD_FOLDER, 'reports')
        os.makedirs(self.reports_dir, exist_ok=True)

    def generate_daily_report(self, days_to_include=7):
        """
        Genera un reporte diario con los KPIs especificados
        
        Args:
            days_to_include (int): Número de días a incluir en el reporte
        
        Returns:
            dict: Datos del reporte generado
        """
        try:
            self.logger.info(f"Generando reporte diario con {days_to_include} días")
            
            # Calcular fechas
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days_to_include)
            
            # Obtener todos los KPIs
            all_kpis = []
            for group, kpis in self.kpi_groups.items():
                for kpi in kpis:
                    if kpi["id"] != "-":
                        all_kpis.append(kpi)
            
            # Preparar estructura de datos para el reporte
            report_data = {
                "title": f"Indicadores KPI: Mine to Port - {end_date.strftime('%d/%m/%Y')}",
                "date_range": {
                    "start": start_date.strftime("%Y-%m-%d"),
                    "end": end_date.strftime("%Y-%m-%d")
                },
                "kpi_groups": {}
            }
            
            # Procesar cada grupo
            for group_name, kpis in self.kpi_groups.items():
                group_data = []
                
                # Procesar cada KPI en el grupo
                for kpi in kpis:
                    kpi_data = {"name": kpi["name"], "id": kpi["id"]}
                    
                    # Si el KPI no está definido (marcado con '-'), dejarlo vacío
                    if kpi["id"] == "-":
                        kpi_data["real"] = None
                        kpi_data["plan_semanal"] = None
                        kpi_data["plan_mensual"] = None
                        kpi_data["unit"] = None
                        group_data.append(kpi_data)
                        continue
                    
                    # Obtener datos para este KPI
                    try:
                        kpi_values = self._get_kpi_data(
                            kpi_id=kpi["id"], 
                            start_date=start_date.strftime("%Y-%m-%d"), 
                            end_date=end_date.strftime("%Y-%m-%d")
                        )
                        
                        # Completar datos del KPI
                        kpi_data.update(kpi_values)
                    except Exception as e:
                        self.logger.error(f"Error al obtener datos para KPI {kpi['id']}: {str(e)}")
                        kpi_data["real"] = None
                        kpi_data["plan_semanal"] = None
                        kpi_data["plan_mensual"] = None
                        kpi_data["unit"] = None
                    
                    group_data.append(kpi_data)
                
                report_data["kpi_groups"][group_name] = group_data
            
            # Crear presentación (slide) con los datos del reporte
            presentation_id = self._create_report_presentation(report_data)
            
            # Añadir ID de la presentación al reporte
            report_data["presentation_id"] = presentation_id
            
            self.logger.info(f"Reporte generado con éxito. Presentation ID: {presentation_id}")
            return report_data
            
        except Exception as e:
            self.logger.error(f"Error al generar reporte: {str(e)}")
            raise
    
    def _get_kpi_data(self, kpi_id, start_date, end_date):
        """
        Obtiene los datos de un KPI específico para el rango de fechas indicado
        
        Args:
            kpi_id (str): ID del KPI
            start_date (str): Fecha inicial (YYYY-MM-DD)
            end_date (str): Fecha final (YYYY-MM-DD)
        
        Returns:
            dict: Datos del KPI (real, plan_semanal, plan_mensual, unit)
        """
        # Obtener datos del KPI
        kpi_data = self.time_series_service.get_time_series_data(
            selected_ids_kpi=[kpi_id],
            selected_kpi_names=[kpi_id],
            start_date=start_date,
            end_date=end_date,
            period_group='diario'
        )
        
        # Si no hay datos, retornar valores por defecto
        if not kpi_data or 'periodoA' not in kpi_data or not kpi_data['periodoA'].get('datasets'):
            return {
                "real": None,
                "plan_semanal": None,
                "plan_mensual": None,
                "unit": None
            }
        
        # Extraer datos de las series
        datasets = kpi_data['periodoA']['datasets']
        unit = None
        real_value = None
        plan_semanal = None
        plan_mensual = None
        
        for dataset in datasets:
            # Obtener unidad de medida
            if 'unit' in dataset and not unit:
                unit = dataset['unit']
            
            # Obtener el último valor no nulo de cada serie
            if 'tipo_dato' in dataset:
                if dataset['tipo_dato'] == 'Real':
                    real_value = self._get_last_valid_value(dataset['data'])
                elif dataset['tipo_dato'] == 'Ps':
                    plan_semanal = self._get_last_valid_value(dataset['data'])
                elif dataset['tipo_dato'] == 'St':
                    plan_mensual = self._get_last_valid_value(dataset['data'])
        
        return {
            "real": real_value,
            "plan_semanal": plan_semanal,
            "plan_mensual": plan_mensual,
            "unit": unit
        }
    
    def _get_last_valid_value(self, data_array):
        """
        Obtiene el último valor válido (no nulo) de un array de datos
        
        Args:
            data_array (list): Array de valores
        
        Returns:
            float/int: Último valor válido o None si no hay valores válidos
        """
        if not data_array:
            return None
        
        # Recorrer el array en orden inverso para encontrar el primer valor no nulo
        for value in reversed(data_array):
            if value is not None and value != "null" and str(value).lower() != "nan":
                # Si es un string que representa un número, convertirlo
                if isinstance(value, str) and value.replace('.', '', 1).isdigit():
                    return float(value)
                return value
        
        return None
    
    def _create_report_presentation(self, report_data):
        """
        Crea una presentación con los datos del reporte
        
        Args:
            report_data (dict): Datos del reporte
        
        Returns:
            str: ID de la presentación creada
        """
        # Crear presentación
        presentation_id = str(uuid.uuid4())
        presentation = Presentation({
            'id': presentation_id,
            'title': report_data['title'],
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat(),
            'user_id': 'system',  # Indicar que fue generado por el sistema
            'type': 'report',  # Tipo especial para reportes automatizados
            'report_data': report_data,  # Guardar los datos completos del reporte
            'slides': self._create_slides(report_data)
        })
        
        # Guardar en Cosmos DB
        container = get_slides_container()
        container.upsert_item(body=presentation.to_dict())
        
        return presentation_id
    
    def _create_slides(self, report_data):
        """
        Crea las diapositivas para la presentación del reporte
        
        Args:
            report_data (dict): Datos del reporte
        
        Returns:
            list: Lista de diapositivas
        """
        slides = []
        
        # Diapositiva de portada
        portada = {
            'id': str(uuid.uuid4()),
            'background': 'portada',
            'components': [
                {
                    'id': str(uuid.uuid4()),
                    'type': 'text',
                    'content': report_data['title'],
                    'position': {'x': 200, 'y': 100},
                    'size': {'width': 800, 'height': 100},
                    'style': {'fontSize': '48px', 'textAlign': 'center', 'fontWeight': 'bold'}
                },
                {
                    'id': str(uuid.uuid4()),
                    'type': 'text',
                    'content': f"Período: {report_data['date_range']['start']} a {report_data['date_range']['end']}",
                    'position': {'x': 200, 'y': 200},
                    'size': {'width': 800, 'height': 50},
                    'style': {'fontSize': '24px', 'textAlign': 'center'}
                }
            ]
        }
        slides.append(portada)
        
        # Diapositiva de tabla de KPIs
        tabla_kpi = {
            'id': str(uuid.uuid4()),
            'background': 'contenidoA',
            'components': [
                {
                    'id': str(uuid.uuid4()),
                    'type': 'text',
                    'content': 'Indicadores KPI: Mine to Port',
                    'position': {'x': 100, 'y': 50},
                    'size': {'width': 1000, 'height': 50},
                    'style': {'fontSize': '32px', 'textAlign': 'center', 'fontWeight': 'bold'}
                },
                {
                    'id': str(uuid.uuid4()),
                    'type': 'kpi_table',
                    'data': report_data['kpi_groups'],
                    'position': {'x': 50, 'y': 120},
                    'size': {'width': 1100, 'height': 600}
                }
            ]
        }
        slides.append(tabla_kpi)
        
        return slides
    
    def get_latest_reports(self, limit=10):
        """
        Obtiene los últimos reportes generados
        
        Args:
            limit (int): Cantidad máxima de reportes a retornar
            
        Returns:
            list: Lista de reportes
        """
        try:
            reports = Report.query.order_by(Report.created_at.desc()).limit(limit).all()
            return [self._get_report_dict(report) for report in reports]
        except Exception as e:
            self.logger.error(f"Error obteniendo reportes: {str(e)}")
            return []
    
    def get_report_by_id(self, report_id):
        """
        Obtiene un reporte específico por su ID
        
        Args:
            report_id (str): ID del reporte
            
        Returns:
            dict: Datos del reporte o None si no existe
        """
        try:
            report = Report.query.filter_by(id=report_id).first()
            if not report:
                return None
                
            return self._get_report_dict(report)
        except Exception as e:
            self.logger.error(f"Error obteniendo reporte {report_id}: {str(e)}")
            return None
    
    def generate_report(self, days_to_include=7):
        """
        Genera un reporte automático con datos de los últimos días
        
        Args:
            days_to_include (int): Cantidad de días a incluir en el reporte
            
        Returns:
            dict: Datos del reporte generado o None si hay error
        """
        try:
            self.logger.info(f"Generando reporte automático para los últimos {days_to_include} días")
            
            # Calcular rango de fechas
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days_to_include)
            
            # Crear estructura del reporte
            report_data = {
                "date_range": {
                    "start": start_date.isoformat(),
                    "end": end_date.isoformat()
                },
                "kpi_groups": self._generate_kpi_groups(start_date, end_date)
            }
            
            # Generar gráficos si es necesario
            kpi_charts = self._generate_charts_for_report(days_to_include)
            if kpi_charts:
                report_data["charts"] = kpi_charts
            
            # Guardar reporte en BD
            report_id = str(uuid.uuid4())
            title = f"Reporte Mine to Port - {end_date.strftime('%d/%m/%Y')}"
            
            new_report = Report(
                id=report_id,
                title=title,
                created_at=datetime.now(),
                report_data=report_data
            )
            
            db.session.add(new_report)
            db.session.commit()
            
            self.logger.info(f"Reporte automático generado con ID: {report_id}")
            return self._get_report_dict(new_report)
            
        except Exception as e:
            self.logger.error(f"Error generando reporte automático: {str(e)}")
            return None
    
    def _get_report_dict(self, report):
        """Convierte un objeto Report a diccionario"""
        return {
            "id": report.id,
            "title": report.title,
            "created_at": report.created_at.isoformat() if report.created_at else None,
            "report_data": report.report_data
        }
    
    def _generate_kpi_groups(self, start_date, end_date):
        """
        Genera los grupos de KPIs para el reporte
        
        Args:
            start_date: Fecha de inicio
            end_date: Fecha de fin
            
        Returns:
            dict: Grupos de KPIs con sus valores
        """
        # Estructura para los grupos de KPIs - Ordenados específicamente para Mine to Port
        kpi_groups = {
            "Mina": [
                {"id": "extraccion_mina", "name": "Extracción Mina", "unit": "ton", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "remanejo", "name": "Remanejo", "unit": "ton", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "chancado_primario", "name": "Chancado Primario", "unit": "ton", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "stockpile", "name": "Stockpile", "unit": "ton", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "ley_cu_mina", "name": "Ley Cu Mina - Blockgrade", "unit": "%", "real": 0, "plan_semanal": 0, "plan_mensual": 0}
            ],
            "Concentradora": [
                {"id": "molienda_sag", "name": "Molienda SAG", "unit": "tph", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "molienda_total", "name": "Molienda Total", "unit": "ton", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "ley_cu_planta", "name": "Ley Cu Planta", "unit": "%", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "ley_mo_mina", "name": "Ley Mo Planta", "unit": "ppm", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "recuperacion", "name": "Recuperación Cu", "unit": "%", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "produccion_cobre_fino", "name": "Producción Cobre Fino", "unit": "ton", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "produccion_mo", "name": "Producción Mo", "unit": "ton", "real": 0, "plan_semanal": 0, "plan_mensual": 0}
            ],
            "Aguas y Tranques": [
                {"id": "captacion_total", "name": "Captación Total", "unit": "l/s", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "captacion_choapa", "name": "Captación Sistema Choapa", "unit": "l/s", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "recirculacion_mauro", "name": "Recirculación Mauro", "unit": "l/s", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "arenas_producidas", "name": "Arenas Producidas", "unit": "ton", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "arenas_compactadas", "name": "Arenas Compactadas", "unit": "ton", "real": 0, "plan_semanal": 0, "plan_mensual": 0}
            ],
            "Puerto": [
                {"id": "envio_desaladora", "name": "Envío Desaladora", "unit": "l/s", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "cu_fino_pagable", "name": "Cu Fino Filtrado Pagable", "unit": "ton", "real": 0, "plan_semanal": 0, "plan_mensual": 0},
                {"id": "mo_fino_pagable", "name": "Mo Fino Env. Pagable", "unit": "ton", "real": 0, "plan_semanal": 0, "plan_mensual": 0}
            ]
        }
        
        # Aquí normalmente consultaríamos a las fuentes de datos para llenar estos valores
        # Como es un ejemplo, generaremos datos ficticios
        self._populate_kpi_data(kpi_groups, start_date, end_date)
        
        return kpi_groups
    
    def _populate_kpi_data(self, kpi_groups, start_date, end_date):
        """
        Consulta y rellena los datos de KPIs
        
        Args:
            kpi_groups (dict): Grupos de KPIs a poblar
            start_date: Fecha de inicio
            end_date: Fecha de fin
        """
        # Valores ficticios para demostración
        # En un caso real, aquí se consultarían las bases de datos o servicios correspondientes
        sample_values = {
            # Mina
            "extraccion_mina": {"real": 452300, "plan_semanal": 450000, "plan_mensual": 1800000},
            "remanejo": {"real": 124860, "plan_semanal": 120000, "plan_mensual": 480000},
            "chancado_primario": {"real": 441500, "plan_semanal": 445000, "plan_mensual": 1780000},
            "stockpile": {"real": 38500, "plan_semanal": 40000, "plan_mensual": 40000},
            "ley_cu_mina": {"real": 0.82, "plan_semanal": 0.85, "plan_mensual": 0.80},
            
            # Concentradora
            "molienda_sag": {"real": 2450, "plan_semanal": 2500, "plan_mensual": 2400},
            "molienda_total": {"real": 438700, "plan_semanal": 440000, "plan_mensual": 1760000},
            "ley_cu_planta": {"real": 0.79, "plan_semanal": 0.80, "plan_mensual": 0.78},
            "ley_mo_mina": {"real": 168, "plan_semanal": 165, "plan_mensual": 170},
            "recuperacion": {"real": 89.5, "plan_semanal": 88.0, "plan_mensual": 88.5},
            "produccion_cobre_fino": {"real": 3080, "plan_semanal": 3100, "plan_mensual": 12500},
            "produccion_mo": {"real": 95, "plan_semanal": 100, "plan_mensual": 400},
            
            # Aguas y Tranques
            "captacion_total": {"real": 756, "plan_semanal": 760, "plan_mensual": 750},
            "captacion_choapa": {"real": 520, "plan_semanal": 525, "plan_mensual": 515},
            "recirculacion_mauro": {"real": 645, "plan_semanal": 650, "plan_mensual": 640},
            "arenas_producidas": {"real": 325400, "plan_semanal": 330000, "plan_mensual": 1320000},
            "arenas_compactadas": {"real": 320600, "plan_semanal": 325000, "plan_mensual": 1300000},
            
            # Puerto
            "envio_desaladora": {"real": 284, "plan_semanal": 290, "plan_mensual": 280},
            "cu_fino_pagable": {"real": 2975, "plan_semanal": 3000, "plan_mensual": 12000},
            "mo_fino_pagable": {"real": 90, "plan_semanal": 95, "plan_mensual": 380},
            
            # Datos previos que ya no usamos
            "rendimiento_cu": {"real": 31.2, "plan_semanal": 30.8, "plan_mensual": 30.5}
        }
        
        # Asignar valores a cada KPI
        for group_name, kpis in kpi_groups.items():
            for kpi in kpis:
                if kpi["id"] in sample_values:
                    for key, value in sample_values[kpi["id"]].items():
                        kpi[key] = value
    
    def _generate_charts_for_report(self, period_days):
        """
        Genera gráficos para incluir en el reporte
        
        Args:
            period_days (int): Días a incluir en los gráficos
            
        Returns:
            list: Lista de configuraciones de gráficos generados
        """
        try:
            # KPIs clave para los que queremos generar gráficos
            key_kpis = [
                {"kpi_id": "extraccion", "title": "Extracción Mina"},
                {"kpi_id": "ley_cu", "title": "Ley Cu"},
                {"kpi_id": "recuperacion", "title": "Recuperación"}
            ]
            
            charts_data = []
            
            for kpi in key_kpis:
                # Configurar tipos de gráficos para cada KPI
                chart_config = {
                    "kpi_id": kpi["kpi_id"],
                    "period_days": period_days,
                    "charts": [
                        {"type": "overview", "title": f"{kpi['title']} - Tendencia"},
                        {"type": "distribution", "title": f"{kpi['title']} - Distribución"}
                    ]
                }
                
                # Generar gráficos usando el servicio de gráficos
                charts_result = self.auto_chart_service.generate_kpi_charts(chart_config)
                
                if charts_result:
                    charts_data.append({
                        "kpi_id": kpi["kpi_id"],
                        "title": kpi["title"],
                        "charts": charts_result
                    })
            
            return charts_data
            
        except Exception as e:
            self.logger.error(f"Error generando gráficos para reporte: {str(e)}")
            return []
    
    def report_to_presentation(self, report_id):
        """
        Convierte un reporte en una presentación de diapositivas
        
        Args:
            report_id (str): ID del reporte a convertir
            
        Returns:
            str: ID de la presentación generada o None si hay error
        """
        try:
            self.logger.info(f"Convirtiendo reporte {report_id} en presentación")
            
            # Obtener reporte
            report = self.get_report_by_id(report_id)
            if not report:
                raise ValueError(f"No se encontró el reporte con ID {report_id}")
            
            # Crear presentación
            presentation_id = str(uuid.uuid4())
            title = f"Presentación: {report['title']}"
            
            new_presentation = Presentation(
                id=presentation_id,
                title=title,
                created_at=datetime.now(),
                author_id=None,  # Esto debería ser el ID del usuario actual
                description="Presentación generada automáticamente desde reporte"
            )
            
            # Crear diapositivas
            slides = self._create_slides_from_report(report, presentation_id)
            
            # Guardar en BD
            db.session.add(new_presentation)
            for slide in slides:
                db.session.add(slide)
            
            db.session.commit()
            
            self.logger.info(f"Presentación generada con ID: {presentation_id}")
            return presentation_id
            
        except Exception as e:
            self.logger.error(f"Error convirtiendo reporte en presentación: {str(e)}")
            return None
    
    def _create_slides_from_report(self, report, presentation_id):
        """
        Crea diapositivas a partir de un reporte
        
        Args:
            report (dict): Datos del reporte
            presentation_id (str): ID de la presentación a la que pertenecerán las diapositivas
            
        Returns:
            list: Lista de objetos Slide creados
        """
        slides = []
        
        # Diapositiva de título
        title_slide = Slide(
            id=str(uuid.uuid4()),
            presentation_id=presentation_id,
            title=report["title"],
            slide_type="title",
            slide_order=1,
            content={
                "subtitle": "Reporte automático de indicadores KPI Mine to Port",
                "date_range": report["report_data"].get("date_range", {})
            }
        )
        slides.append(title_slide)
        
        # Diapositiva de tabla KPI
        kpi_slide = Slide(
            id=str(uuid.uuid4()),
            presentation_id=presentation_id,
            title="Indicadores KPI: Mine to Port",
            slide_type="kpi_table",
            slide_order=2,
            content={
                "kpi_groups": report["report_data"].get("kpi_groups", {})
            }
        )
        slides.append(kpi_slide)
        
        # Diapositivas de gráficos (si existen)
        slide_order = 3
        if "charts" in report["report_data"]:
            for chart_group in report["report_data"]["charts"]:
                for chart in chart_group.get("charts", []):
                    chart_slide = Slide(
                        id=str(uuid.uuid4()),
                        presentation_id=presentation_id,
                        title=chart.get("title", f"Gráfico de {chart_group.get('title', 'KPI')}"),
                        slide_type="chart",
                        slide_order=slide_order,
                        content={
                            "chart_data": chart,
                            "kpi_id": chart_group.get("kpi_id"),
                            "description": f"Análisis de {chart_group.get('title', 'KPI')}"
                        }
                    )
                    slides.append(chart_slide)
                    slide_order += 1
        
        # Diapositiva de conclusión
        conclusion_slide = Slide(
            id=str(uuid.uuid4()),
            presentation_id=presentation_id,
            title="Conclusiones",
            slide_type="text",
            slide_order=slide_order,
            content={
                "text": "Este reporte fue generado automáticamente por el sistema. \
                        Para más detalles, consulte con el equipo de análisis de datos."
            }
        )
        slides.append(conclusion_slide)
        
        return slides 
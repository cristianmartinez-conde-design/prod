from app.utils.date_utils import get_yesterday, get_today
from databricks import sql
from app.db.databricks_connection import DbConnection
import logging
import pandas as pd
from datetime import datetime, timedelta

class MineToPortRepository:
    """Repositorio para obtener datos del reporte Mine to Port"""
    
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)
        
    def get_daily_indicators(self, start_date=None, end_date=None):
        """
        Obtiene los indicadores diarios para el reporte Mine to Port
        
        Args:
            start_date: Fecha de inicio en formato YYYY-MM-DD
            end_date: Fecha de fin en formato YYYY-MM-DD
            
        Returns:
            DataFrame con los indicadores
        """
        try:
            # Validar y convertir fechas
            if not start_date:
                start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            if not end_date:
                end_date = get_today()
                
            # Validar formato de fechas
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d')
                end_dt = datetime.strptime(end_date, '%Y-%m-%d')
            except ValueError as e:
                self.logger.error(f"Formato de fecha inválido: {e}")
                return pd.DataFrame()
                
            # Verificar si se están solicitando fechas futuras
            today = datetime.now().date()
            is_future_date = end_dt.date() > today
            
            # Limitar fechas futuras a un período razonable (máximo 60 días desde hoy)
            if end_dt.date() > today + timedelta(days=60):
                self.logger.warning(f"Fecha final muy lejana, limitando a 60 días desde hoy.")
                end_dt = datetime.now() + timedelta(days=60)
                end_date = end_dt.strftime('%Y-%m-%d')
            
            # Formatear fechas para la consulta
            start_date_sql = f"{start_date} 00:00:00"
            end_date_sql = f"{end_date} 23:59:59"
            
            self.logger.info(f"Consultando indicadores diarios desde {start_date} hasta {end_date}")
            
            # Lista de KPIs a consultar
            kpi_list = [
                'EXTRACCION_MINA', 'REMANEJO', 'MOVIMIENTO_MINA', 'MOVIMIENTO_F9SE', 
                'MOVIMIENTO_F10N', 'MOVIMIENTO_F11W', 'MOVIMIENTO_F12N', 
                'DISPONIBILIDAD_FISICA_CAEX', 'RENDIMIENTO_CAEX', 'FACTOR_DE_CARGA',
                'UEBD_CAEX', 'DISTANCIA_EQUIVALENTE', 'VELOCIDAD_CAEX',
                'TRANSPORTADO_STMG', 'STOCKPILE_PLANTA', 'LEY_CU_MINA_CONCILIADO',
                'PLANTA_CONCENTRADORA_TRATAMIENTO', 'RENDIMIENTO', 'COEFICIENTE_DE_MARCHA',
                'AXB', 'F80', 'PLANTA_CONCENTRADORA_LEY_CU', 'PLANTA_CONCENTRADORA_LEY_MO',
                'PLANTA_CONCENTRADORA_RECUPERACION_CU', 'P80', 'LEY_CONCENTRADO_CU',
                'CONCENTRADO_PRODUCIDO', 'PLANTA_CONCENTRADORA_CU_FINO_PRODUCIDO',
                'PLANTA_CONCENTRADORA_MO_FINO_PRODUCIDO', 'PUERTO_FINO_MOLY_ENV_PAGABLE',
                'TRANSPORTADO_STC', 'PORC_SOLIDOS_STC', 'PORC_SOLIDOS_STR',
                'CAPTACION_TOTAL', 'CAPTACION_SIST_CHOAPA', 'POZOS_SCR',
                'ENVIO_AGUAS_MINA_PLANTA', 'AGUA_FRESCA_A_PROCESO', 'BATIMETRIA_MAURO',
                'RECIRCULACION_MAURO', 'ENVIO_DESALADORA_PROMEDIO_DIA', 'CM_EB1',
                'ARENAS_PRODUCIDAS', 'ARENAS_COMPACTADAS', 'PUERTO_CU_FINO_FILTRADO_PAGABLE'
            ]
            
            kpi_str = ', '.join([f"'{kpi}'" for kpi in kpi_list])
            
            # Consulta modificada para manejar fechas futuras
            # En lugar de obtener fechas de la base de datos, generamos una tabla temporal con las fechas
            query = f"""
            -- Consulta para obtener datos reales y planificados para Mine to Port
            WITH fechas_completas AS (
                -- Generar fechas usando función de rango SQL
                SELECT EXPLODE(SEQUENCE(
                    TO_DATE('{start_date}'), 
                    TO_DATE('{end_date}'),
                    INTERVAL 1 DAY
                )) AS fecha
            ),
            datos_base AS (
                -- Datos base con Real, Plan Semanal y Plan Mensual
                SELECT 
                    fecha,
                    id_kpi,
                    id_kpi_visualizacion,
                    tipo_dato,
                    valor,
                    unidad,
                    proceso,
                    sub_proceso,
                    grupo,
                    nivel
                FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
                WHERE fecha BETWEEN '{start_date_sql}' AND '{end_date_sql}'
                AND (
                    (grupo = 'diario' AND tipo_dato IN ('Real', 'Ps', 'St')) 
                    OR 
                    nivel = '7LD'  -- Buscar también valores calculados (acumulados, cumplimientos, etc.)
                )
                AND id_kpi IN ({kpi_str})
            )
            -- Query final con pivot para cada KPI y tipo de dato
            SELECT 
                fc.fecha,  -- Usamos las fechas generadas para asegurar continuidad
                db.id_kpi,
                db.id_kpi_visualizacion,
                db.tipo_dato,
                db.valor,
                db.unidad,
                db.proceso,
                db.sub_proceso,
                db.grupo,
                db.nivel
            FROM fechas_completas fc
            LEFT JOIN datos_base db ON CAST(fc.fecha AS DATE) = CAST(db.fecha AS DATE)
            ORDER BY fc.fecha, COALESCE(db.id_kpi, ''), CASE 
                WHEN db.tipo_dato = 'Real' THEN 1
                WHEN db.tipo_dato = 'Ps' THEN 2
                WHEN db.tipo_dato = 'St' THEN 3
                ELSE 4
            END
            """
            
            self.logger.debug("Ejecutando consulta SQL")
            
            cursor = None
            try:
                # Intentar obtener una conexión
                try:
                    cursor = self.db_connection.get_cursor()
                except Exception as conn_error:
                    self.logger.error(f"Error al obtener conexión a la base de datos: {str(conn_error)}")
                    import traceback
                    self.logger.error(traceback.format_exc())
                    # Intentar reiniciar la conexión y volver a intentar
                    self.logger.info("Intentando reiniciar la conexión...")
                    self.db_connection = DbConnection()
                    cursor = self.db_connection.get_cursor()
                    
                # Ejecutar la consulta
                cursor.execute(query)
                df = cursor.fetchall_arrow().to_pandas()
                
                # Si no hay datos disponibles, crear un DataFrame con las fechas
                if df.empty:
                    self.logger.warning("No se encontraron datos en la base de datos para el período seleccionado")
                    # Crear DataFrame vacío con fechas
                    dates = pd.date_range(start=start_dt, end=end_dt, freq='D')
                    return pd.DataFrame({'fecha': dates})
                
                # Tratar valores nulos
                if 'id_kpi' in df.columns:
                    # Solo filtrar nulos para fechas pasadas o presentes
                    # Para fechas futuras, preservamos las filas aunque tengan nulos en id_kpi
                    if not is_future_date:
                        df = df[df['id_kpi'].notna()]
                    
                self.logger.info(f"Datos obtenidos: {len(df)} registros")
                
                # Verificar si se encontraron datos con nivel 7LD
                if 'nivel' in df.columns:
                    datos_7ld = df[df['nivel'] == '7LD']
                    if not datos_7ld.empty:
                        self.logger.info(f"Encontrados {len(datos_7ld)} registros calculados con nivel 7LD")
                
                # Log de datos por KPI 
                if 'id_kpi' in df.columns and not df['id_kpi'].isna().all():
                    kpi_counts = df['id_kpi'].dropna().value_counts()
                    self.logger.info(f"Distribución de datos por KPI: {kpi_counts.to_dict()}")
                
                return df
                
            except Exception as e:
                self.logger.error(f"Error al obtener datos: {str(e)}")
                import traceback
                self.logger.error(traceback.format_exc())
                
                # Para fechas futuras, crear un DataFrame con las fechas y columnas mínimas necesarias
                if is_future_date:
                    self.logger.info("Generando DataFrame con fechas para período futuro")
                    dates = pd.date_range(start=start_dt, end=end_dt, freq='D')
                    return pd.DataFrame({
                        'fecha': dates,
                        'id_kpi': None,
                        'tipo_dato': None,
                        'valor': None,
                        'unidad': None
                    })
                
                # Devolver un DataFrame vacío en caso de error
                return pd.DataFrame()
                
            finally:
                if cursor:
                    try:
                        cursor.close()
                    except:
                        pass
        except Exception as e:
            self.logger.error(f"Error inesperado en get_daily_indicators: {str(e)}")
            import traceback
            self.logger.error(traceback.format_exc())
            return pd.DataFrame()
    
    def _log_example_raw_query(self, kpi_id, start_date, end_date):
        """
        Genera y registra una consulta específica para un KPI como ejemplo
        para mostrar los datos crudos de la base de datos
        
        Args:
            kpi_id: ID del KPI a consultar
            start_date: Fecha de inicio
            end_date: Fecha de fin
        """
        raw_query = f"""
        -- EJEMPLO DE CONSULTA PARA UN KPI ESPECÍFICO
        -- Esta query muestra exactamente qué datos crudos vienen de la base de datos
        -- para el KPI {kpi_id}
        
        SELECT 
            fecha,
            id_kpi,
            id_kpi_visualizacion,
            tipo_dato,
            valor,          -- VALOR CRUDO (usado directamente en el reporte)
            unidad,         -- UNIDAD (usada para formateo)
            proceso,
            sub_proceso,
            grupo,
            nivel           -- Útil para identificar datos pre-calculados (nivel 7LD)
        FROM mlp_provisioning.gio_reportabilidad_framework_plataforma_operacional_autogestion_grafico_new_portal
        WHERE fecha BETWEEN '{start_date}' AND '{end_date}'
        AND id_kpi = '{kpi_id}'
        AND (
            (grupo = 'diario' AND tipo_dato IN ('Real', 'Ps', 'St'))
            OR 
            nivel = '7LD'   -- Incluir datos de nivel 7LD que son pre-calculados
        )
        ORDER BY fecha, CASE 
            WHEN tipo_dato = 'Real' THEN 1
            WHEN tipo_dato = 'Ps' THEN 2
            WHEN tipo_dato = 'St' THEN 3
            ELSE 4
        END
        """
        
        print(f"""
=======================================================================
DATOS CRUDOS VS DATOS CALCULADOS EN MINE TO PORT
=======================================================================

CONSULTA DE EJEMPLO PARA KPI: {kpi_id}

{raw_query}

DATOS CRUDOS QUE VIENEN DE LA BASE DE DATOS:
- fecha            -> Fecha del dato
- id_kpi           -> Identificador del KPI
- tipo_dato        -> Tipo (Real, Ps-Plan Semanal, St-Plan Mensual)
- valor            -> Valor numérico del KPI para esa fecha y tipo
- unidad           -> Unidad de medida (%, kt, etc)
- nivel            -> Nivel del dato (7LD indica datos ya calculados)

DATOS QUE PUEDEN VENIR YA CALCULADOS (nivel 7LD):
- Acumulado7D      -> Suma de los valores reales de los últimos 7 días
- Cumplimiento     -> Porcentaje: (suma_reales / suma_plan) * 100
- RealVsPlan       -> Diferencias entre Real y Plan para cada fecha

DATOS QUE SE CALCULARÁN EN EL SERVICIO SI NO EXISTEN EN NIVEL 7LD:
- acumulado_7dias  -> Suma de los valores reales de los últimos 7 días
- cumplimiento     -> Porcentaje: (suma_reales / suma_plan) * 100
- diferencias      -> Valor Real - Valor Plan (para el gráfico de barras)
=======================================================================
        """)
            
        try:
            # Ejecutar la query para mostrar datos reales de ejemplo
            cursor = self.db_connection.get_cursor()
            cursor.execute(raw_query)
            example_df = cursor.fetchall_arrow().to_pandas()
            
            if not example_df.empty:
                # Mostrar los primeros registros como ejemplo
                example_data = example_df.head(10).to_dict('records')
                print(f"""
EJEMPLO DE DATOS CRUDOS PARA {kpi_id}:
{example_data}
                """)
                
                # Verificar si hay datos de nivel 7LD
                datos_7ld = example_df[example_df['nivel'] == '7LD']
                if not datos_7ld.empty:
                    print(f"""
DATOS PRECALCULADOS (NIVEL 7LD) PARA {kpi_id}:
{datos_7ld.head(5).to_dict('records')}
                    """)
        except Exception as e:
            print(f"Error al ejecutar la consulta de ejemplo: {str(e)}")
    
    def save_indicator_value(self, indicator_id, date, value_type, value):
        """Guardar el valor editado de un indicador."""
        
        # Aquí normalmente se guardaría el valor en la base de datos
        # Esto es solo para demostración
        self.logger.info(f"Guardando valor editado: {indicator_id} - {date} - {value_type} = {value}")
        return True 
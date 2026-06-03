from app.databricks.config.upload_data_queries import (
    query_weekly_data, 
    query_update_valor,
    query_reportes_disponibles,
    query_secciones_por_reporte,
    query_origen_nivel_seccion,
    query_merge_update  # ← Agregar esta línea
)

from app.db.databricks_connection import DbConnection

import logging

class UploadDataRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def fetch_reportes_disponibles(self):
        """Obtiene lista de reportes disponibles"""
        try:
            query = query_reportes_disponibles
            
            self.logger.debug("Obteniendo reportes disponibles")
            
            cursor = self.db_connection.get_cursor()
            try:
                cursor.execute(query)
                df = cursor.fetchall_arrow().to_pandas()
                
                reportes = []
                for _, row in df.iterrows():
                    reportes.append({
                        "id_reporte": int(row["id_reporte"]),
                        "nombre_reporte": row["nombre_reporte"]
                    })
                
                self.logger.info(f"Reportes obtenidos: {len(reportes)}")
                return reportes
                
            except Exception as e:
                self.logger.error(f"Error ejecutando query de reportes: {str(e)}")
                raise
            finally:
                cursor.close()
                
        except Exception as e:
            self.logger.error(f"Error en fetch_reportes_disponibles: {str(e)}")
            raise

    def fetch_secciones_por_reporte(self, id_reporte):
        """Obtiene secciones de un reporte específico"""
        try:
            query = query_secciones_por_reporte.format(
                id_reporte=id_reporte
            )
            
            self.logger.debug(f"Obteniendo secciones para reporte {id_reporte}")
            
            cursor = self.db_connection.get_cursor()
            try:
                cursor.execute(query)
                df = cursor.fetchall_arrow().to_pandas()
                
                secciones = df["seccion"].tolist() if not df.empty else []
                
                self.logger.info(f"Secciones obtenidas para reporte {id_reporte}: {len(secciones)}")
                return secciones
                
            except Exception as e:
                self.logger.error(f"Error ejecutando query de secciones: {str(e)}")
                raise
            finally:
                cursor.close()
                
        except Exception as e:
            self.logger.error(f"Error en fetch_secciones_por_reporte: {str(e)}")
            raise

    def fetch_origen_nivel_seccion(self, id_reporte, seccion):
        """Obtiene la configuración origen_nivel para una sección con orden específico de niveles"""
        try:
            query = query_origen_nivel_seccion.format(
                id_reporte=id_reporte,
                seccion=seccion
            )
            
            self.logger.debug(f"Obteniendo origen_nivel para {id_reporte} - {seccion}")
            
            cursor = self.db_connection.get_cursor()
            try:
                cursor.execute(query)
                df = cursor.fetchall_arrow().to_pandas()
                
                if df.empty:
                    return []
                
                # 1. Primero, ordenar orígenes: Real siempre primero, luego Plan
                origenes_ordenados = []
                if 'Real' in df['origen'].values:
                    origenes_ordenados.append('Real')
                for origen in df['origen'].unique():
                    if origen != 'Real':
                        origenes_ordenados.append(origen)
                
                self.logger.debug(f"Orden de orígenes: {origenes_ordenados}")
                
                # 2. Para cada origen, ordenar niveles según reglas
                origen_nivel = []
                for origen in origenes_ordenados:
                    niveles = df[df['origen'] == origen]['nivel'].tolist()
                    
                    # Aplicar reglas de ordenamiento específicas
                    niveles_ordenados = self._ordenar_niveles(niveles)
                    
                    self.logger.debug(f"Origen {origen}: niveles originales {niveles} -> ordenados {niveles_ordenados}")
                    
                    origen_nivel.append({
                        'origen': origen,
                        'nivel': niveles_ordenados
                    })
                
                return origen_nivel
                
            except Exception as e:
                self.logger.error(f"Error ejecutando query origen_nivel: {str(e)}")
                raise
            finally:
                cursor.close()
                
        except Exception as e:
            self.logger.error(f"Error en fetch_origen_nivel_seccion: {str(e)}")
            raise

    def _ordenar_niveles(self, niveles):
        """
        Aplica reglas de ordenamiento específicas para pares de niveles
        """
        if not niveles:
            return niveles
        
        niveles_lista = list(niveles)
        
        # Definir reglas de orden: (nivel1, nivel2) -> nivel1 debe ir antes que nivel2
        reglas_orden = [
            ('PS', 'PM'),    # PS debe ir antes que PM
            ('WTD', 'MTD')   # WTD debe ir antes que MTD
        ]
        
        cambios_realizados = True
        while cambios_realizados:
            cambios_realizados = False
            for nivel1, nivel2 in reglas_orden:
                if nivel1 in niveles_lista and nivel2 in niveles_lista:
                    idx1 = niveles_lista.index(nivel1)
                    idx2 = niveles_lista.index(nivel2)
                    
                    # Si nivel2 está antes que nivel1, intercambiar
                    if idx2 < idx1:
                        niveles_lista[idx1], niveles_lista[idx2] = niveles_lista[idx2], niveles_lista[idx1]
                        cambios_realizados = True
                        self.logger.debug(f"Regla aplicada: {nivel1} antes que {nivel2}")
        
        return niveles_lista

    def fetch_weekly_data(self, id_reporte, seccion, lunes):
        """Obtiene datos para un reporte, sección y fecha específica"""
        try:
            query = query_weekly_data.format(
                id_reporte=id_reporte,
                seccion=seccion,
                lunes=lunes
            )
            
            self.logger.debug(f"Query semanal generada:\n{query}")
            
            cursor = self.db_connection.get_cursor()
            try:
                cursor.execute(query)
                df = cursor.fetchall_arrow().to_pandas()
                self.logger.info(f"Datos obtenidos: {len(df)} registros")
                return df
            except Exception as e:
                self.logger.error(f"Error ejecutando query semanal: {str(e)}")
                raise
            finally:
                cursor.close()
                
        except Exception as e:
            self.logger.error(f"Error en fetch_weekly_data: {str(e)}")
            raise

    def update_valor(self, id_reporte, seccion, fecha, id_kpi, origen, nivel, nuevo_valor, user):
        try:
            query = query_update_valor.format(
                id_reporte=id_reporte,
                seccion=seccion,
                fecha=fecha,
                id_kpi=id_kpi,
                origen=origen,
                nivel=nivel,
                nuevo_valor=nuevo_valor,
                user=user
            )
            
            cursor = self.db_connection.get_cursor()
            try:
                cursor.execute(query)
                self.db_connection.connection.commit()
                
                if cursor.rowcount > 0:
                    return True
                else:
                    return False
                    
            except Exception as e:
                self.db_connection.connection.rollback()
                raise
            finally:
                cursor.close()
                
        except Exception as e:
            raise

    def update_valores_batch(self, cambios, user):
        """Actualiza múltiples valores en una sola transacción"""
        try:
            cursor = self.db_connection.get_cursor()
            try:
                for cambio in cambios:
                    query = query_update_valor.format(
                        id_reporte=cambio['id_reporte'],
                        seccion=cambio['seccion'],
                        fecha=cambio['fecha'],
                        id_kpi=cambio['id_kpi'],
                        origen=cambio['origen'],
                        nivel=cambio['nivel'],
                        nuevo_valor=cambio['valor'],
                        user=user
                    )
                    cursor.execute(query)
                
                self.db_connection.connection.commit()
                self.logger.info(f"✅ Batch update: {len(cambios)} registros actualizados")
                return True
                
            except Exception as e:
                self.db_connection.connection.rollback()
                self.logger.error(f"Error en batch update: {str(e)}")
                raise
            finally:
                cursor.close()
                
        except Exception as e:
            self.logger.error(f"Error en update_valores_batch: {str(e)}")
            raise

    def update_valores_merge(self, cambios, user):
        """Actualiza múltiples valores usando MERGE (una sola operación)"""
        try:
            # Construir los valores para el MERGE
            valores_list = []
            for cambio in cambios:
                # Escapar strings
                seccion_escaped = cambio['seccion'].replace("'", "''")
                id_kpi_escaped = cambio['id_kpi'].replace("'", "''")
                
                # Manejar valor NULL
                if cambio['valor'] is None or cambio['valor'] == '':
                    valor_str = 'NULL'
                else:
                    valor_str = str(cambio['valor'])
                
                # Agregar a la lista
                valores_list.append(
                    f"({cambio['id_reporte']}, '{seccion_escaped}', '{cambio['fecha']}', '{id_kpi_escaped}', '{cambio['origen']}', '{cambio['nivel']}', {valor_str}, '{user}')"
                )
            
            valores_sql = ",".join(valores_list)
            
            # Ejecutar MERGE
            query = query_merge_update.format(valores_sql=valores_sql)
            
            cursor = self.db_connection.get_cursor()
            try:
                cursor.execute(query)
                self.db_connection.connection.commit()
                self.logger.info(f"✅ MERGE completado: {len(cambios)} registros procesados")
                return True
            except Exception as e:
                self.db_connection.connection.rollback()
                self.logger.error(f"Error en MERGE: {str(e)}")
                raise
            finally:
                cursor.close()
                
        except Exception as e:
            self.logger.error(f"Error en update_valores_merge: {str(e)}")
            raise
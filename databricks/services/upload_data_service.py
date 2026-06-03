from app.databricks.repositories.upload_data_repository import UploadDataRepository
from app.databricks.services.blob_storage_service import BlobStorageService
import logging
from datetime import datetime


class UploadDataService:
    def __init__(self):
        self.repository = UploadDataRepository()
        self.logger = logging.getLogger(__name__)
        self.blob_storage = BlobStorageService()  # ← Servicio separado

    def get_reportes_disponibles(self):
        try:
            return self.repository.fetch_reportes_disponibles()
        except Exception as e:
            self.logger.error(f"Error en get_reportes_disponibles: {str(e)}")
            return []

    def get_secciones_por_reporte(self, id_reporte):
        try:
            return self.repository.fetch_secciones_por_reporte(id_reporte)
        except Exception as e:
            self.logger.error(f"Error en get_secciones_por_reporte: {str(e)}")
            return []

    def get_weekly_data(self, id_reporte, seccion, lunes_semana):
        try:
            self.logger.info(f"Consultando datos: reporte={id_reporte}, seccion={seccion}, lunes={lunes_semana}")

            # Obtener datos de la base
            df = self.repository.fetch_weekly_data(id_reporte, seccion, lunes_semana)

            # Obtener configuración de origen_nivel para esta sección
            origen_nivel = self.repository.fetch_origen_nivel_seccion(id_reporte, seccion)

            if df.empty:
                self.logger.info("No hay datos para la selección")
                return {
                    'data': [],
                    'origen_nivel': origen_nivel
                }

            # Transformar a formato de grilla con múltiples columnas
            grid_data = self._format_grid_data(df, origen_nivel)

            return {
                'data': grid_data,
                'origen_nivel': origen_nivel
            }

        except Exception as e:
            self.logger.error(f"Error en get_weekly_data: {str(e)}")
            raise

    def _format_grid_data(self, df, origen_nivel):
        try:
            result = []

            # Obtener los KPI únicos pero preservando su orden
            kpi_orden = df[['id_kpi', 'nombre_visualizacion', 'unidad', 'orden']].drop_duplicates('id_kpi')
            kpi_orden = kpi_orden.sort_values('orden')

            self.logger.debug(f"KPI ordenados: {kpi_orden[['id_kpi', 'nombre_visualizacion', 'orden']].to_dict('records')}")

            for _, kpi_row in kpi_orden.iterrows():
                id_kpi = kpi_row['id_kpi']

                row = {
                    'kpi': kpi_row['nombre_visualizacion'],
                    'id_kpi': id_kpi,
                    'unidad': kpi_row['unidad']
                }

                for item in origen_nivel:
                    origen_original = item['origen']
                    origen_lower = origen_original.lower()

                    for nivel in item['nivel']:
                        nivel_lower = nivel.lower()
                        col_name = f"{origen_lower}_{nivel_lower}"

                        valor_row = df[(df['id_kpi'] == id_kpi) &
                                       (df['origen'] == origen_original) &
                                       (df['nivel'] == nivel)]

                        if not valor_row.empty:
                            valor = valor_row.iloc[0]['valor']
                            row[col_name] = float(valor) if valor is not None else 0.0
                        else:
                            row[col_name] = 0.0

                result.append(row)

            self.logger.info(f"Grilla generada con {len(result)} filas en orden definido")
            return result

        except Exception as e:
            self.logger.error(f"Error en _format_grid_data: {str(e)}")
            return []

    def save_changes(self, cambios, user="dummy"):
        trigger_info = None

        try:
            # Preparar cambios para batch (convertir origen)
            cambios_batch = []
            for cambio in cambios:
                required = ['id_reporte', 'seccion', 'fecha', 'id_kpi', 'origen', 'nivel', 'valor']
                if not all(k in cambio for k in required):
                    raise ValueError(f"Cambio incompleto: {cambio}")

                cambios_batch.append({
                    'id_reporte': cambio['id_reporte'],
                    'seccion': cambio['seccion'],
                    'fecha': cambio['fecha'],
                    'id_kpi': cambio['id_kpi'],
                    'origen': 'Real' if cambio['origen'] == 'real' else 'Plan',
                    'nivel': cambio['nivel'],
                    'valor': cambio['valor']
                })

            # Guardar TODOS los cambios en UN SOLO MERGE
            self.repository.update_valores_merge(cambios_batch, user)

            self.logger.info(f"✅ {len(cambios)} cambios guardados en la base de datos")

            # 2. Crear archivo trigger en Blob Storage
            primer_cambio = cambios[0]
            id_reporte = primer_cambio['id_reporte']
            seccion = primer_cambio['seccion']

            reporte_tipo = self._determinar_tipo_reporte(id_reporte, seccion)

            if reporte_tipo:
                try:
                    trigger_result = self.blob_storage.crear_txt_vacio_en_blob(
                        reporte_tipo=reporte_tipo
                    )
                    trigger_info = {
                        "filename": trigger_result['filename'],
                        "path": trigger_result['path'],
                        "timestamp": trigger_result['timestamp'],
                        "reporte_tipo": reporte_tipo
                    }
                    self.logger.info(f"✅ Archivo trigger creado: {trigger_result['filename']}")
                except Exception as e:
                    self.logger.error(f"⚠️ Error creando archivo trigger (datos ya guardados): {str(e)}")
                    trigger_info = {"error": str(e)}
            else:
                self.logger.info(f"ℹ️ No se creó archivo trigger para reporte {id_reporte}")

            return {
                "success": True,
                "trigger_info": trigger_info
            }

        except Exception as e:
            self.logger.error(f"Error en save_changes: {str(e)}")
            raise

    def _determinar_tipo_reporte(self, id_reporte, seccion):
        if id_reporte == 1 or "gerente_general" in seccion.lower():
            return "gerente_general"
        elif id_reporte == 2 or "gerencia_mina" in seccion.lower():
            return "gerencia_mina"
        return None
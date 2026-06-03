from app.databricks.config.download_data_queries import query_download_data
from app.db.databricks_connection import DbConnection

import json
import logging
import os

class DownloadDataRepository:
    def __init__(self):
        self.db_connection = DbConnection()
        self.logger = logging.getLogger(__name__)

    def fetch_data_df(self, selectedGrupo, selectedkpi, selectedFechaDesde, selectedFechaHasta):
        config_path = os.path.join(os.path.dirname(__file__), '../../config/display_config.json')
        self.logger.debug(f"Cargando archivo de configuración desde: {config_path}")

        try:
            with open(config_path, 'r', encoding='utf-8') as file:  # Aseguramos la codificación UTF-8
                config_data = json.load(file)

            kpi_formats = config_data.get('kpi_formats', {})

            # --- Ajuste para selección múltiple ---
            if isinstance(selectedGrupo, list):
                grupo_str = "', '".join(selectedGrupo)
            else:
                grupo_str = selectedGrupo

            print("selectedkpi recibido:", selectedkpi)  # <-- Agrega esta línea

            # --- Ajuste para selección múltiple de KPI ---
            if isinstance(selectedkpi, list):
                id_kpi_visualizacion = ", ".join([f"'{k}'" for k in selectedkpi])
            else:
                id_kpi_visualizacion = f"'{selectedkpi}'"

            query = query_download_data.format(
                grupo=grupo_str,
                id_kpi_visualizacion=id_kpi_visualizacion,
                fecha_desde=selectedFechaDesde,
                fecha_hasta=selectedFechaHasta
            )

            print("QUERY FINAL EJECUTADA:\n", query)  # <-- Agrega esta línea para depuración
            self.logger.debug(f"Query generada:\n{query}")

            cursor = self.db_connection.get_cursor()
            try:
                cursor.execute(query)
                df = cursor.fetchall_arrow().to_pandas()
                self.logger.info(f"Datos obtenidos: {len(df)} registros")

                # Debug: tipos y primeras filas para verificar si los valores ya vienen redondeados
                try:
                    self.logger.debug("DTypes:\n%s", df.dtypes.apply(lambda x: str(x)).to_dict())
                    self.logger.debug("Muestra de datos (head 10):\n%s", df.head(10).to_dict(orient='records'))
                except Exception as ex:
                    self.logger.debug("Error al loggear sample: %s", ex)

                # No modificar decimales: devolver los valores tal como vienen desde el origen
                return df
            except Exception as e:
                self.logger.error(f"Error ejecutando query: {str(e)}")
                raise
            finally:
                cursor.close()

        except FileNotFoundError:
            self.logger.error(f"El archivo de configuración no se encontró en la ruta: {config_path}")
            raise



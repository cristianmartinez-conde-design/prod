from app.databricks.repositories.value_tree_repository import ValueTreeRepository
from app.utils.date_utils import get_today
import logging
import traceback
import pandas as pd
from datetime import datetime
from app.cache import cache
import time

class ValueTreeService:
	def __init__(self):

		self.repository = ValueTreeRepository()
		self.logger = logging.getLogger(__name__)

		logging.basicConfig(
		level=logging.DEBUG,
		format="%(asctime)s - %(levelname)s - %(message)s"
)

	@cache.memoize(timeout=3600)
	def get_data_value_tree(self, date, nivel, plan, id_values_str):
		try:
			self.logger.info(f"""
			[DIAGNÓSTICO] Consultando datos con parámetros:
			- Date: {date}
			- Nivel: {nivel}
			- Plan: {plan}
			- id_values: {id_values_str}
			""")

			if isinstance(id_values_str, list):
				id_values_list = id_values_str
				self.logger.debug(f"[DIAGNÓSTICO] id_values_str es una lista: {id_values_list}")
			else:
				id_values_list = id_values_str.split(',')
				self.logger.debug(f"[DIAGNÓSTICO] id_values_str convertido a lista: {id_values_list}")

			id_values_list_quoted = [f"'{value}'" for value in id_values_list]
			id_values_in = ','.join(id_values_list_quoted) 
			self.logger.debug(f"[DIAGNÓSTICO] id_values_in formateado para SQL: {id_values_in}")

			self.logger.info(f"[DIAGNÓSTICO] Llamando a repository.fetch_data_df")
			df = self.repository.fetch_data_df(
				date=date, nivel=nivel, plan=plan, id_values_str=id_values_in
			)

			self.logger.info(f"[DIAGNÓSTICO] DataFrame obtenido: {df.shape if not df.empty else 'DataFrame vacío'}")
			if not df.empty:
				self.logger.info(f"[DIAGNÓSTICO] Primeras filas del DataFrame:\n{df.head().to_string()}")
				self.logger.info(f"[DIAGNÓSTICO] Columnas disponibles: {df.columns.tolist()}")
				self.logger.info(f"[DIAGNÓSTICO] Valores únicos de id_kpi: {df['id_kpi'].unique().tolist()}")
				self.logger.info(f"[DIAGNÓSTICO] Valores únicos de tipo: {df['tipo'].unique().tolist()}")
			else:
				self.logger.warning("[DIAGNÓSTICO] El DataFrame está vacío, no se encontraron datos")

			return df

		except Exception as e:
			self.logger.error(f"[DIAGNÓSTICO] Error en get_data_value_tree: {str(e)}")
			self.logger.error(f"[DIAGNÓSTICO] Traceback: {traceback.format_exc()}")
			raise

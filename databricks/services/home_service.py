from ..models.components import KPIConfig
from datetime import datetime
import json
import os
import time
class HomeService:
	def __init__(self):
		with open('app/config/display_config.json', 'r', encoding='utf-8') as f:
					display_config = json.load(f)

	def get_kpi_data(self):
		"""
		Returns static KPI data for the dashboard (Databricks detached)
		"""
		t0 = time.perf_counter()
		kpi_order = [
			"Movimiento Mina",
			"Tratamiento Molienda",
			"Mo Fino Env. Pagable",
			"Cu Fino Env. Pagable"
		]

		static_kpis = [
			KPIConfig(
				title="Movimiento Mina",
				value=1000,
				target=950,
				previous_value=900,
				percent_difference=5.3,
				mtd_prom=980,
				icon="chart-bar",
				unit="tm",
				unit_calc="tm",
				color="primary",
				thousands_separator=True,
				decimals=0
			),
			KPIConfig(
				title="Tratamiento Molienda",
				value=2000,
				target=2100,
				previous_value=2050,
				percent_difference=-4.8,
				mtd_prom=2025,
				icon="chart-bar",
				unit="tm",
				unit_calc="tm",
				color="secondary",
				thousands_separator=True,
				decimals=0
			),
			KPIConfig(
				title="Mo Fino Env. Pagable",
				value=300,
				target=320,
				previous_value=310,
				percent_difference=-6.3,
				mtd_prom=305,
				icon="chart-bar",
				unit="kg",
				unit_calc="kg",
				color="success",
				thousands_separator=True,
				decimals=0
			),
			KPIConfig(
				title="Cu Fino Env. Pagable",
				value=500,
				target=480,
				previous_value=490,
				percent_difference=4.2,
				mtd_prom=495,
				icon="chart-bar",
				unit="kg",
				unit_calc="kg",
				color="info",
				thousands_separator=True,
				decimals=0
			),
		]

		sorted_kpis = sorted(static_kpis, key=lambda x: kpi_order.index(x.title))

		return {
			'data': sorted_kpis,
			'last_update': datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
		}

	def get_last_update_date(self):
		return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
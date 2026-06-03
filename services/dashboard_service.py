from ..models.components import KPIConfig
from ..databricks.repositories.home_repository import HomeRepository
from ..services.waterfall_service import WaterfallService
from ..utils.date_utils import get_home_relative_date
from ..utils.date_utils import obtener_inicio_y_fin_semana
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import logging
import json
from flask import current_app
import os
import math
import pandas as pd
from app.cache import cache
import time
import calendar


@cache.cached(timeout=60, key_prefix="amsa:last_update")  # 60s es razonable
def get_last_amsa_update_cached():
	repo = HomeRepository()
	t0 = time.perf_counter()
	v = repo.get_last_update_date()
	return v

class DashboardService:
	def __init__(self):
		self.repository = HomeRepository()
		self.logger = logging.getLogger(__name__)

	@staticmethod
	def _normalize_dk(s: str) -> str:
		if not s: return ""
		s = s.strip()
		fmts = ["%d-%m-%Y %H:%M:%S", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"]
		from datetime import datetime as _dt
		for f in fmts:
			try:
				return _dt.strptime(s, f).strftime("%Y-%m-%d")
			except ValueError:
				pass
		if "T" in s:
			try:
				return _dt.fromisoformat(s).strftime("%Y-%m-%d")
			except Exception:
				pass
		return s
	
	def get_last_amsa_update(self):
		return get_last_amsa_update_cached()

	@staticmethod
	def _n0(x):
		"""Coerce a número; None/NaN → 0. Mantiene floats/ints válidos."""
		try:
			if x is None:
				return 0
			if isinstance(x, float) and math.isnan(x):
				return 0
			if isinstance(x, (int, float)):
				return x
			v = float(x)
			return 0 if math.isnan(v) else v
		except Exception:
			return 0
		
	def get_general_table_amsa(self) -> dict:
		try:
			df= self.repository.get_general_table_amsa()

		except Exception as e:
			self.logger.error(f"Error al obtener datos de prueba: {str(e)}")
			return {"data": None, "error": f"Error en KPIs: {str(e)}"}
		
		return {"data": df, "error": None}
	
	def get_status(self, ratio):
		"""
		Devuelve un emoji según el valor del ratio.
		- 🟢: >= 100%
		- 🟡: >= 97% y < 100%
		- 🔴: < 97%
		"""
		if ratio >= 100:
			return 1
		elif ratio >= 97:
			return 0
		else:
			return -1

	@staticmethod
	def _build_kpi_resolver(table_formats: dict) -> dict:
		"""
		Construye un mapa {KPI_VIRTUAL: [kpi_hijo1, kpi_hijo2, ...]} desde display_config.json.
		- Usa table_formats["kpi_groups"].
		- Toma, si existe, la lista bajo la clave del scope ("AMSA", "CEN", etc.). 
		Si no, intenta "default".
		"""
		resolver = {}
		kpi_groups = (table_formats or {}).get("kpi_groups", {})
		for virtual_kpi, scopes in kpi_groups.items():
			# preferimos un scope específico si existe; de lo contrario 'AMSA' o 'default'
			if isinstance(scopes, dict):
				children = (
					scopes.get("CEN") or
					scopes.get("AMSA") or
					scopes.get("MLP") or
					scopes.get("ANT") or
					scopes.get("CMZ") or
					scopes.get("default")
				)
				if children:
					resolver[virtual_kpi] = children
		return resolver

	@cache.memoize(timeout=3600)
	def get_pisado_formats(self):
		t0 = time.perf_counter()
		base_dir = current_app.root_path
		cfg_path = os.path.join(base_dir, "config", "pisados_config.json")
		try:
			with open(cfg_path, "r", encoding="utf-8") as f:
				data = json.load(f)
		except Exception:
			current_app.logger.exception("No pude cargar pisados_config.json")
			data = {}
		return data

	@cache.memoize(timeout=300)
	def get_cards_data(self, user_id=None, date_key=None, table_result=None) -> dict:
		t0 = time.perf_counter()

		# 🔑 fuerza date_key normalizada para clave de memoize
		_dk = self._normalize_dk(date_key) if date_key else self._normalize_dk(self.get_last_amsa_update())
		
		# === Calcular días restantes ===
		try:
			data_date_for_pace = get_home_relative_date() 
			if not data_date_for_pace:
				raise ValueError("get_home_relative_date() devolvió None")
		except Exception as e:
			self.logger.warning(f"Error al calcular data_date_for_pace: {e}. Usando fallback.")
			data_date_for_pace = (datetime.now() - timedelta(days=1)).date()

		_, num_days_in_month = calendar.monthrange(data_date_for_pace.year, data_date_for_pace.month)
		remaining_days_month = max(0, num_days_in_month - data_date_for_pace.day)
		days_in_year = 366 if calendar.isleap(data_date_for_pace.year) else 365
		day_of_year = data_date_for_pace.timetuple().tm_yday
		remaining_days_year = max(0, days_in_year - day_of_year)

		# === OBTENCIÓN DE DATOS ===
		if table_result is None:
			table_result = self.get_table_data_new(date_key=_dk)

		if table_result.get("error"):
			raise Exception(table_result["error"])
	
		try:
			base_dir = current_app.root_path
			wf_path = os.path.join(base_dir, 'config', 'waterfalls_config.json')
			with open(wf_path, 'r', encoding='utf-8') as f:
				waterfalls_config = json.load(f)
				waterfalls_config_data = waterfalls_config.get('waterfalls', {})
		except Exception as e:
			self.logger.error(f"Error cargando configuración: {str(e)}")
			waterfalls_config_data = {}

		table_data    = table_result["data"]["data"]
		table_formats = table_result["data"]["table_formats"]
		# raw_df      = table_result["data"]["raw_df"] # <--- YA NO USAMOS ESTE PARA EL WATERFALL

		# ==============================================================================
		# CORRECCIÓN CRÍTICA: CREAR DATAFRAME ENRIQUECIDO
		# Convertimos table_data (que tiene los KPIs calculados como Razón Inv) en un DF
		# Índices basados en get_table_data_new: 0=ID, 12=MTD_BG, 16=MTD_REAL, 20=YTD_BG, 23=YTD_REAL
		# ==============================================================================
		enriched_data = []
		for row in table_data:
			enriched_data.append({
				"id_kpi": row[0],
				"mtd_budget": row[12],
				"mtd_pm": row[15],
				"mtd_real": row[16],
				"ytd_budget": row[20],
				"ytd_real": row[23]
			})
		enriched_df = pd.DataFrame(enriched_data)
		# ==============================================================================

		data_map = {row[0]: row for row in table_data}

		kpi_cards_config = table_formats.get("kpi_cards", {})
		kpi_formats      = table_formats.get("kpi_formats", {})

		# 1) leer selección del usuario
		selected_ids = []
		if user_id:
			try:
				from ..services.user_dashboard_config_service import UserDashboardConfigService
				user_service = UserDashboardConfigService()
				user_configs = user_service.get_user_kpis(user_id)
				selected_ids = [cfg.kpi_id for cfg in user_configs][:4]
			except Exception as e:
				self.logger.warning(f"No se pudo cargar selección de usuario {user_id}: {e}")

		# Helpers numéricos
		def num_or_zero(x):
			if x is None: return 0
			if isinstance(x, float) and math.isnan(x): return 0
			if isinstance(x, (int, float)): return x
			try:
				v = float(x)
				return 0 if math.isnan(v) else v
			except Exception: return 0    
		
		def safe_div(numerator, denominator, default=0):
			try:
				import math
				if numerator is None or denominator in (None, 0): return default
				if (isinstance(numerator, float) and math.isnan(numerator)) or \
				   (isinstance(denominator, float) and math.isnan(denominator)):
					return default
				return (numerator / denominator) * 100
			except Exception: return default

		monthly_cards = []
		annual_cards  = []

		for kpi_id, card_config in kpi_cards_config.items():
			if not card_config.get("visible", True): continue
			if kpi_id not in data_map: 
				self.logger.warning(f"No se encontraron datos en la tabla para el KPI/Card: {kpi_id}")
				continue

			row = data_map[kpi_id]
			format_info      = kpi_formats.get(kpi_id, {})
			indicator_config = table_formats.get("indicators", {}).get(kpi_id, {})

			mtd_real_value = num_or_zero(row[16] if len(row) > 16 else 0) 
			mtd_bg_value   = num_or_zero(row[12] if len(row) > 12 else 0) 
			mtd_pm_value   = num_or_zero(row[15] if len(row) > 15 else 0) 
			mtd_o66_value  = num_or_zero(row[14] if len(row) > 14 else 0) 
			
			ytd_real_value = num_or_zero(row[23] if len(row) > 23 else 0)
			ytd_bg_value   = num_or_zero(row[20] if len(row) > 20 else 1) 
			ytd_o66_value  = num_or_zero(row[22] if len(row) > 22 else 0)

			mtd_budget_mensual_value = num_or_zero(row[-1] if len(row) >= 2 else 0)
			ytd_budget_year_value    = num_or_zero(row[-2] if len(row) >= 1 else 0)

			# Waterfalls 
			waterfall_data_mtd = None
			waterfall_data_ytd = None
			current_card_cia = card_config.get("cia", "AMSA")
			wf_config_for_kpi = None
			
			for config_key, cfg in waterfalls_config_data.items():
				if cfg.get("kpi_id") == kpi_id:
					cfg_scope = cfg.get("scope")
					if cfg_scope is None and current_card_cia == "AMSA":
						wf_config_for_kpi = cfg
						break
					elif cfg_scope == current_card_cia:
						wf_config_for_kpi = cfg
						break

			if wf_config_for_kpi:
				kpi_resolver = self._build_kpi_resolver(table_formats)
				
				# === AQUÍ USAMOS EL DATAFRAME ENRIQUECIDO ===
				wf_service = WaterfallService(enriched_df, kpi_resolver=kpi_resolver)
				
				try:
					if "mtd" in wf_config_for_kpi.get("periods", []):
						waterfall_data_mtd = wf_service.calculate_waterfall(wf_config_for_kpi, period="mtd")
					if "ytd" in wf_config_for_kpi.get("periods", []):
						waterfall_data_ytd = wf_service.calculate_waterfall(wf_config_for_kpi, period="ytd")
				except Exception as e:
					self.logger.warning(f"Error calculando waterfalls para {kpi_id}: {e}")


			# === Calcular Pace ===
			mtd_pace_to_complete = 0
			if remaining_days_month > 0:
				mtd_needed = mtd_budget_mensual_value - mtd_real_value
				mtd_pace_to_complete = max(0, mtd_needed / remaining_days_month) 
			
			ytd_pace_to_complete = 0
			if remaining_days_year > 0:
				ytd_needed = ytd_budget_year_value - ytd_real_value
				ytd_pace_to_complete = max(0, ytd_needed / remaining_days_year)

			monthly_cards.append({
				'cia': card_config.get("cia", "AMSA"),
				'title': card_config.get("title_override", f"{card_config.get('cia', 'AMSA')} - {indicator_config.get('visual_name', kpi_id)} MTD"),
				'value': mtd_real_value,
				'target': mtd_budget_mensual_value or 1,
				'budget_line_value': mtd_bg_value or 1,
				'previous_value': mtd_bg_value,
				'plan_label': 'Budget',
				'percent_difference': 0.1,
				'difference': safe_div(mtd_real_value, mtd_bg_value),
				'mtd_prom': mtd_bg_value,
				'o66_value': mtd_o66_value,
				'pace_to_complete': mtd_pace_to_complete,
				'icon': card_config.get("icon", format_info.get("icon", "chart-bar")),
				'unit': card_config.get("unit", indicator_config.get("unit", format_info.get("unit", ""))),
				'unit_calc': card_config.get("unit_calc", indicator_config.get("unit_calc", format_info.get("unit_calc", ""))),
				'color': card_config.get("color", format_info.get("color", "primary")),
				'thousands_separator': card_config.get("thousands_separator", format_info.get("thousands_separator", True)),
				'decimals': card_config.get("decimals", format_info.get("decimals", 0)),
				'card_type': 'monthly',
				'id': kpi_id,
				'waterfall': waterfall_data_mtd
			})

			annual_cards.append({
				'cia': card_config.get("cia", "AMSA"),
				'title': card_config.get("title_override", f"{card_config.get('cia', 'AMSA')} - {indicator_config.get('visual_name', kpi_id)} YTD"),
				'value': ytd_real_value,
				'target': ytd_budget_year_value or 1,
				'budget_line_value': (ytd_bg_value if ytd_bg_value not in (None, 0) else None),
				'previous_value': ytd_bg_value,
				'plan_label': 'Budget',
				'percent_difference': 0.1,
				'difference': safe_div(ytd_real_value, ytd_budget_year_value),
				'mtd_prom': ytd_bg_value,
				'o66_value': ytd_o66_value,
				'pace_to_complete': ytd_pace_to_complete,
				'icon': card_config.get("icon", format_info.get("icon", "chart-bar")),
				'unit': card_config.get("unit", indicator_config.get("unit", format_info.get("unit", ""))),
				'unit_calc': card_config.get("unit_calc", indicator_config.get("unit_calc", format_info.get("unit_calc", ""))),
				'color': card_config.get("color", format_info.get("color", "primary")),
				'thousands_separator': card_config.get("thousands_separator", format_info.get("thousands_separator", True)),
				'decimals': card_config.get("decimals", format_info.get("decimals", 0)),
				'card_type': 'annual',
				'id': kpi_id,
				'waterfall': waterfall_data_ytd
			})

		# 2) Aplicar SELECCIÓN solo sobre AMSA
		# === DEFINICIÓN DE FILTER_SCOPE ===
		def filter_scope(cards, period):
			if not selected_ids:
				return cards
			amsa_map = {c['id']: c for c in cards if c.get('cia') == 'AMSA' and c.get('card_type') == period}
			ordered_amsa = [amsa_map[_id] for _id in selected_ids if _id in amsa_map]
			others = [c for c in cards if not (c.get('cia') == 'AMSA' and c.get('card_type') == period)]
			return others + ordered_amsa

		monthly_cards = filter_scope(monthly_cards, 'monthly')
		annual_cards  = filter_scope(annual_cards,  'annual')

		# ⛑️ sanity-check
		def _ok(c):
			try:
				return bool(c.get('title')) and (c.get('value') is not None)
			except Exception:
				return False

		cards = monthly_cards + annual_cards
		cards = [c for c in cards if _ok(c)]
		
		result = {
			"kpi_data": {
				'data': cards,
				'last_update': self.get_last_amsa_update() or ""
			},
			"error": None
		}
		return result

##################### TABLA PRINCIPAL ########################
	@cache.memoize(timeout=300)
	def get_table_data_new(self, call=None, date_key=None) -> Dict:
		"""Obtiene los datos de la tabla desde la base de datos"""

		t0 = time.perf_counter()
		
		# 1. Usamos la fecha lógica de los datos (que ya aplica el corte de las 10:30 AM)
		ayer = get_home_relative_date() # Devuelve un objeto 'date'

		# 2. 'hoy' (el día del reporte) se define como el día siguiente al de los datos.
		hoy = ayer + timedelta(days=1)

		# 3. Convertimos 'hoy' a datetime para que .weekday() y .replace() funcionen
		hoy_dt = datetime(hoy.year, hoy.month, hoy.day)

		# 4. Calculamos los inicios de período basados en el 'hoy' lógico
		inicio_semana = hoy_dt - timedelta(days=hoy_dt.weekday()) # Lunes de la semana del reporte
		inicio_mes = hoy_dt.replace(day=1)
		inicio_anio = hoy_dt.replace(month=1, day=1)

		# 5. Formateamos los strings para las cabeceras
		date_day = ayer.strftime('%d-%m')
		date_wtd = inicio_semana.strftime('%d-%m')
		date_mtd = inicio_mes.strftime('%d-%m')
		date_ytd = inicio_anio.strftime('%d-%m')

	  
		try:
			df = self.repository.get_general_table_amsa()

			if df.empty:
				self.logger.error("No se encontraron datos de tabla")
				return {"data": None, "error": "Error en Resumen Operacional: No hay datos disponibles"}    

			try:
				base_dir = current_app.root_path
				cfg_path = os.path.join(base_dir, 'config', 'display_config.json')
				with open(cfg_path, 'r', encoding='utf-8') as f:
					display_config = json.load(f)
					table_formats = display_config.get('table_formats', {})

			except Exception as e:
				self.logger.error(f"Error cargando configuración: {str(e)}")
				table_formats = {}

			# Transformar el DataFrame en el formato requerido para la tabla
			table_data = []
			for _, row in df.iterrows():
				
				# Status helper
				def _status_or_none(x):
					try:
						if x is None: 
							return None
						if isinstance(x, float) and math.isnan(x):
							return None
						return self.get_status(self._n0(x))
					except Exception:
						return None

				day_ratio = _status_or_none(row['day_ratio_real_div_pm'])
				wtd_ratio = _status_or_none(row['wtd_ratio_real_div_pm'])
				mtd_ratio = _status_or_none(row['mtd_ratio_real_div_pm'])
				ytd_ratio = _status_or_none(row['ytd_ratio_real_div_budget'])

				table_data.append([
					row['id_kpi'],
					row['unidad'],

					# DAY
					row['day_pm'],
					row['day_real'],
					row['day_ratio_real_sub_pm'],
					row['day_ratio_real_div_pm'],
					day_ratio,

					# WTD
					row['wtd_pm'],
					row['wtd_real'],
					row['wtd_ratio_real_sub_pm'],
					row['wtd_ratio_real_div_pm'],
					wtd_ratio,

					# MTD
					row['mtd_budget'],
					row['mtd_f39'],
					row['mtd_o66'],
					row['mtd_pm'],
					row['mtd_real'],
					row['mtd_ratio_real_sub_pm'],
					row['mtd_ratio_real_div_pm'],
					mtd_ratio,

					# YTD
					row['ytd_budget'],
					row['ytd_f39'],
					row['ytd_o66'],
					row['ytd_real'],
					row['ytd_ratio_real_sub_budget'],
					row['ytd_ratio_real_div_budget'],
					ytd_ratio,

					# MISC
					row['ytd_budget_anual'],
					row['mtd_budget_mensual'],
				])

			# === Calcular Totales Dinámicos ===
			totals_config = table_formats.get("totals", {})
			
			for total_id, total_info in totals_config.items():
				operation = total_info.get("operation", "sum")
				unidad_total = total_info.get("unidad", "")
				fill_zeros = total_info.get("fill_zeros", False)

				summed = [total_id, unidad_total]

				# ==================================================
				# LÓGICA A: OPERACIONES MATEMÁTICAS
				# ==================================================
				if operation in ["division", "subtraction", "multiplication"]:
					
					operand_ids = []
					
					if operation == "division":
						id_num = total_info.get("numerator")
						id_den = total_info.get("denominator")
						if id_num and id_den: operand_ids = [id_num, id_den]
					else:
						# Para Resta y Multiplicación
						raw_ops = total_info.get("operands")
						if not raw_ops:
							op1 = total_info.get("operand_1")
							op2 = total_info.get("operand_2")
							if op1 and op2: operand_ids = [op1, op2]
						else:
							operand_ids = raw_ops

					# Mapa ID -> Fila (Se regenera por iteración para incluir calculados previos)
					rows_map = {}
					for op in operand_ids:
						if isinstance(op, str):
							row = next((r for r in table_data if r[0] == op), None)
							if row: rows_map[op] = row

					if operation == "division" and len(operand_ids) != 2:
						fill_len = len(table_data[0]) - 2 
						summed.extend([0] * fill_len)
					else:
						for col_idx in range(2, len(table_data[0])):
							
							# --- Lógica de Columnas Pareadas para Fill Zeros ---
							pair_idx = None
							if fill_zeros:
								if col_idx == 15: pair_idx = 16   # MTD PM <-> MTD Real
								elif col_idx == 16: pair_idx = 15 
								elif col_idx == 20: pair_idx = 23 # YTD BG <-> YTD Real
								elif col_idx == 23: pair_idx = 20 

							# A. Columnas Calculadas (Diferencias)
							if col_idx in [4, 9, 17, 24]: 
								if col_idx == 4: val = summed[3] - summed[2]
								elif col_idx == 9: val = summed[8] - summed[7]
								elif col_idx == 17: val = summed[16] - summed[15]
								elif col_idx == 24: val = summed[23] - summed[20]
								summed.append(val)

							# B. Columnas Calculadas (Variación %)
							elif col_idx in [5, 10, 18, 25]:
								idx_real = col_idx - 2
								if col_idx == 5: idx_plan = 2
								elif col_idx == 10: idx_plan = 7
								elif col_idx == 18: idx_plan = 15
								elif col_idx == 25: idx_plan = 20
								
								plan = summed[idx_plan]
								real = summed[idx_real]
								val = (real / plan * 100) if plan and plan != 0 else 0
								summed.append(val)

							# C. Indicadores (Status)
							elif col_idx in [6, 11, 19, 26]:
								ratio = summed[-1] 
								val = self.get_status(ratio)
								summed.append(val)

							# D. Columnas de Datos Crudos
							else:
								values_for_calc = []
								for op in operand_ids:
									if isinstance(op, (int, float)):
										values_for_calc.append(op)
									elif isinstance(op, str):
										row = rows_map.get(op)
										if row:
											# Obtener valor base seguro
											val_op = self._n0(row[col_idx])
											
											# >>> VALIDACIÓN FILL ZEROS <<<
											if fill_zeros and pair_idx is not None:
												try:
													# Aseguramos que la columna par existe
													if pair_idx < len(row):
														val_pair = self._n0(row[pair_idx])
														# Si actual es 0 y el par tiene dato, reemplazamos
														if val_op == 0 and val_pair != 0:
															val_op = val_pair
												except Exception:
													pass # Fallback silencioso si falla el índice
											# >>> FIN VALIDACIÓN <<<

											values_for_calc.append(val_op)
										else:
											values_for_calc.append(0)
									else:
										values_for_calc.append(0)

								# Cálculo matemático
								val = 0
								if not values_for_calc:
									val = 0
								elif operation == "division":
									n, d = values_for_calc[0], values_for_calc[1]
									val = (n / d) if d and d != 0 else 0
								
								elif operation == "subtraction":
									val = values_for_calc[0]
									for v in values_for_calc[1:]:
										val -= v
								
								elif operation == "multiplication":
									val = values_for_calc[0]
									for v in values_for_calc[1:]:
										val *= v
									
								summed.append(val)

				# ==================================================
				# LÓGICA B: SUMA (Safe Sum - Agrupaciones)
				# ==================================================
				else:
					include_raw = total_info.get("include", [])

					def safe_sum(index):
						total = 0
						for item in include_raw:
							if isinstance(item, dict):
								kpi_id = item.get("id")
								weight = item.get("weight", 1)
							else:
								kpi_id = item
								weight = 1

							row = next((r for r in table_data if r[0] == kpi_id), None)
							if row:
								val = row[index]
								if isinstance(val, (int, float)) and not (isinstance(val, float) and math.isnan(val)):
									total += val * weight
						return total

					for col_idx in range(2, len(table_data[0])):
						if col_idx in [4, 9, 17, 24]: 
							if col_idx == 4: val = safe_sum(3) - safe_sum(2)
							elif col_idx == 9: val = safe_sum(8) - safe_sum(7)
							elif col_idx == 17: val = safe_sum(16) - safe_sum(15)
							elif col_idx == 24: val = safe_sum(23) - safe_sum(20)
							summed.append(val)

						elif col_idx in [5, 10, 18, 25]: 
							if col_idx == 5: pm, real = safe_sum(2), safe_sum(3)
							elif col_idx == 10: pm, real = safe_sum(7), safe_sum(8)
							elif col_idx == 18: pm, real = safe_sum(15), safe_sum(16)
							elif col_idx == 25: bg, real = safe_sum(20), safe_sum(23)
							
							base = pm if col_idx != 25 else bg
							val = (real / base) * 100 if base else 0
							summed.append(val)

						elif col_idx in [6, 11, 19, 26]: 
							ratio = summed[col_idx-1] if len(summed) >= col_idx else None
							val = self.get_status(ratio) if ratio is not None else None
							summed.append(val)

						else: 
							val = safe_sum(col_idx)
							summed.append(val)

				# === INSERCIÓN ===
				after_id = total_info.get("after")
				if after_id:
					insert_index = next((i for i, r in enumerate(table_data) if r[0] == after_id), None)
					if insert_index is not None:
						table_data.insert(insert_index + 1, summed)
					else:
						table_data.append(summed)
				else:
					table_data.append(summed)
				
			# =================================================================
			totals_config = table_formats.get("totals", {})
			totals_order = list(totals_config.keys())
			# =================================================================
			
			result = {
				"data": {
					'id': 'executive_report',
					'title': 'Resumen Operacional',
					'headers': [
						'       Indicador     ', '', 
						'PM','R','R-PM','R/PM','',
						'PM','R','R-PM','R/PM','',
						'BG','F3+9','O6+6','PM','R','R-PM','R/PM','',
						'BG','F3+9','O6+6','R','R-BG','R/BG',''
					],
					'data': table_data,
					'table_formats': table_formats,
					'raw_df': df,
					'totals_order': totals_order,
					'options': {
						'highlightNegativeVariations': True,
						'groupByCategories': True,
						'categories': {
							'MLP': [    
									'PLANTA_CONCENTRADORA_TRATAMIENTO', 
									'RENDIMIENTO',
									'COEFICIENTE_DE_MARCHA',
									'PLANTA_CONCENTRADORA_LEY_CU', 
									'PLANTA_CONCENTRADORA_RECUPERACION_CU', 
									'PLANTA_CONCENTRADORA_CU_FINO_PRODUCIDO',  
									'PUERTO_CU_FINO_FILTRADO_PAGABLE', 
									'REMANEJO_MLP',
									'ERA_EXTRACCION_TOTAL_MLP', 
									'EXTRACCION_MINA_F9SE',
									'EXTRACCION_MINA_F10N',
									'EXTRACCION_MINA_F11W',
									'EXTRACCION_MINA_F12N',
									],
							'CEN': [
									### Planta ### 
									'MINERAL_TRATADO',
									'SAG_COEFICIENTE_DE_MARCHA',
									'CHANCADO_COEFICIENTE_DE_MARCHA',
									'ERA_TOTAL_RENDIMIENTO_CEN',
									'LEY_CU',
									'RECUPERACION_CU',
									'CON_CU_FINO_PRODUCIDO',
									'MS_CU_FINO_PAGABLE_FILTRADO',
									'MET_MINERAL_APILADO',
									"MET_LEY_CUT",
									"MET_LEY_CUS",
									"MET_MINERAL_BENEFICIADO",
									"MET_LEY_DE_BENEFICIO",
									"BENEFICIO_MET_LEY_CUS",
									'MET_PRODUCCION_DE_COBRE',
									'OXE_MINERAL_APILADO',
									"OXE_LEY_CUT",
									"OXE_LEY_CUS",
									"OXE_MINERAL_BENEFICIADO",
									"OXE_LEY_DE_BENEFICIO",
									"BENEFICIO_OXE_LEY_CUS",
									'OXE_PRODUCCION_DE_COBRE',
									# 'PRODUCCION_DE_COBRE_HIDRO',
									'ERA_PRODUCCION_DE_COBRE_HIDRO',

									### Mina ### 
									'REMANEJO OXIDOS',
									'ERA_TOTAL_EXTRACCION_RAJO_OXIDOS',                                     
									'EXTRACCION OXIDOS LLA F02',
									'EXTRACCION OXIDOS LLA F03',
									'REMANEJO ESPERANZA SUR',
									'ERA_TOTAL_EXTRACCION_ESPERANZA_SUR',
									'EXTRRACCION ESPERANZA SUR F03',
									'EXTRACCION ESPERANZA SUR F04',
									'EXTRACCION ESPERANZA SUR F05',
									'EXTRACCION ESPERANZA SUR F06',
									'REMANEJO OXE',
									'ERA_TOTAL_EXTRACCION_OXE',
									'EXTRACCION OXE F04',
									'REMANEJO ESPERANZA',
									'ERA_TOTAL_EXTRACCION_ESPERANZA',
									'EXTRACCION ESPERANZA', 
									'EXTRRACCION ESPERANZA F07',
									'EXTRRACCION ESPERANZA F10',
									'ERA_TOTAL_EXTRACCION_ENCUENTRO',
									'EXTRACCION ENCUENTRO SULFUROS F01',
									'EXTRACCION ENCUENTRO SULFUROS F02',
									],
							'ANT': [
									'CHANCADO_TONELAJE',
									"LEY_CUT_APILADO",
									"MINERAL_APILADO_LEY_CUS",
									"MINERAL_BENEFICIADO",
									"MINERAL_BENEFICIADO_LEY_CUT",
									"MINERAL_BENEFICIADO_LEY_CUS",
									'PRODUCCION_CATODOS',
									"PRODUCCION_COBRE_FLUJO_PLS",
									"FLUJO_PLS_SX_DIA",
									"EFICIENCIA_SX_EXT",
									'REMANEJO_TONELAJE',
									# 'EXTRACCION_TOTAL_TONELAJE',
									'ERA_EXTRACCION_TOTAL_ANT',
									'EXTRACCION_FASE_5',
									'EXTRACCION_FASE_6',
									'EXTRACCION_FASE_7',
									'EXTRACCION_FASE_11'
									],
							'CMZ': [
									'APILADO_HL',
									"LEY_APILADO_HL_CUT",
									"LEY_APILADO_HL_CUS",
									"APILADO_HL_RAZON_SOLUBILIDAD",
									"APILADO_HL_CU_FINO",
									"MINERAL_BENEFICIADO_HL",
									"MINERAL_BENEFICIADO_HL_CUT",
									"LEY_BENEFICIADO_HL_CUS",
									'APILADO_DL',
									'PRODUCCION_COBRE_TOTAL_PRODUCCION',
									"PRODUCCION_COBRE_FLUJO_PLS_CMZ",
									"FLUJO_PLS",
									"EFICIENCIA_SX",
									'REMANEJO_CMZ',
									'ERA_EXTRACCION_TOTAL_CMZ',
									'FASE_8',
									'FASE_9',
									'FASE_9W',
									'FASE_12'
									],
							'AMSA': [
									'PUERTO_CU_FINO_FILTRADO_PAGABLE', # MLP
									'MS_CU_FINO_PAGABLE_FILTRADO', #CEN Sulf
									'MET_PRODUCCION_DE_COBRE', # Cen Ox/Met
									'OXE_PRODUCCION_DE_COBRE', # Cen OXE
									'ERA_TOTAL_CEN_TOTAL_PLANTA', # CEN TOTAL
									'PRODUCCION_CATODOS', # ANT
									'PRODUCCION_COBRE_TOTAL_PRODUCCION', #CMZ

									#MLP
									'ERA_EXTRACCION_TOTAL_MLP',
									'EXTRACCION_MINA_F9SE',
									'EXTRACCION_MINA_F10N',
									'EXTRACCION_MINA_F11W',
									'EXTRACCION_MINA_F12N',

									#CEN
									'ERA_TOTAL_EXTRACCION_ESPERANZA', #CEN SULF
									'ERA_TOTAL_EXTRACCION_ESPERANZA_SUR', #Esperanza Sur
									'EXTRACCION ESPERANZA SUR F06',
									'ERA_TOTAL_EXTRACCION_RAJO_OXIDOS', # Ox/MET
									'ERA_TOTAL_EXTRACCION_ENCUENTRO', # Encuentro
									'ERA_TOTAL_EXTRACCION_OXE', # OXE
									'ERA_TOTAL_CEN_TOTAL_MINA', # CEN TOTAL
									
									#ANT
									'ERA_EXTRACCION_TOTAL_ANT',
									'EXTRACCION_FASE_5',
									'EXTRACCION_FASE_6',
									'EXTRACCION_FASE_7',
									'EXTRACCION_FASE_11',

									#CMZ
									'ERA_EXTRACCION_TOTAL_CMZ',
									'FASE_8',
									'FASE_9',
									'FASE_9W',
									'FASE_12'
									]
						}
					},
					'group_headers': {
						'DAY': ['PM','R','R-PM','R/PM','Ind.'],
						'WTD': ['PM','R','R-PM','R/PM','Ind.'],
						'MTD': ['BG','F3+9','O6+6','PM','R','R-PM','R/PM','Ind.'],
						'YTD': ['BG','F3+9','O6+6','R','R-BG','R/BG','Ind.'],
					},
					'nested_group_headers': {
						'DAY': [f'{date_day}'],
						'WTD': [f'{date_wtd} - {date_day}'],
						'MTD': [f'{date_mtd} - {date_day}'],
						'YTD': [f'{date_ytd} - {date_day}'],
					}

				},
				"error": None
			}
			# print(f"[PERF] svc:get_table_data_new {(time.perf_counter()-t0)*1000:.1f} ms")
			return result
	
		except Exception as e:
			self.logger.error(f"Error al obtener datos de tabla: {str(e)}")
			# Devolvemos estructura mínima para evitar romper el front
			return {"data": {"data": [], "table_formats": {}, "raw_df": pd.DataFrame(),"totals_order": []}, "error": f"Error en Resumen Operacional: {str(e)}"}
	
########################### FIN TRABAJANDO AQUI ##############################

	def get_safety_metrics(self) -> Dict:
		"""Obtiene las métricas de seguridad desde la base de datos"""
		try:
			df = self.repository.fetch_security_data()
			if df.empty:
				self.logger.error("No se encontraron métricas de seguridad")
				return {"data": None, "error": "Error en Métricas de Seguridad: No hay datos disponibles"}

			# Mapeo de configuración para cada métrica de seguridad
			safety_config = {
				'AAP': {
					'title': 'Accidentes con Alto Potencial',
					'icon': 'exclamation-triangle',
					'color': 'danger',
					'description': 'Accidentes que pudieron resultar en fatalidad'
				},
				'CTP': {
					'title': 'Accidentes CTP',
					'icon': 'band-aid',
					'color': 'warning',
					'description': 'Accidentes con tiempo perdido'
				},
				'IF': {
					'title': 'Índice de Frecuencia',
					'icon': 'chart-line',
					'color': 'success',
					'description': 'N° de accidentes por millón de HH trabajadas'
				},
				#'HAP': {
				#    'title': 'Hallazgos de Alto Potencial',
				#    'icon': 'search',
				#    'color': 'info',
				#    'description': 'Condiciones/actos con potencial de fatalidad'
				#}
			}
			
			metrics = []
			for _, row in df.iterrows():
				config = safety_config.get(row['kpi'], {})
				metric = {
					'name': row['kpi'],
					'title': config['title'],
					# 'value': float(row['valor_real']),
					'value': float(row['valor']),
					# 'target': float(row['valor_plan']),
					# 'ytd': float(row['valor_real']),  # Ajustar según la estructura real de los datos
					# 'ytd_target': float(row['valor_plan']),  # Ajustar según la estructura real de los datos
					'icon': config['icon'],
					'color': config['color'],
					'description': config['description']
				}
				metrics.append(metric)

			# Convertir el timestamp string a datetime
			if not df.empty:
				try:
					# Asumiendo que el timestamp viene en formato 'YYYY-MM-DD' o 'YYYY-MM-DD HH:MM:SS'
					timestamp_str = df['timestamp'].iloc[0]
					if isinstance(timestamp_str, str):
						# Si el timestamp incluye hora, tomamos solo la fecha
						date_str = timestamp_str.split()[0]
						date_obj = datetime.strptime(date_str, '%Y-%m-%d')
						period = date_obj.strftime('%B %Y')
					else:
						# Si ya es un objeto datetime
						period = timestamp_str.strftime('%B %Y')
				except (ValueError, AttributeError):
					period = 'Período Actual'
			else:
				period = 'Período Actual'

			return {"data": {
				'period': period,
				'metrics': metrics
			}, "error": None}

		except Exception as e:
			self.logger.error(f"Error al obtener métricas de seguridad: {str(e)}")
			return {"data": None, "error": f"Error en Métricas de Seguridad: {str(e)}"}

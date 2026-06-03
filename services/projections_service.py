# app/services/projections_service.py
from typing import List, Dict, Any
import json
from pathlib import Path
import pandas as pd
from datetime import date, timedelta
from calendar import monthrange
import traceback
from flask import current_app
from .waterfall_service import WaterfallService
from .dashboard_service import DashboardService
from app.databricks.repositories.projections_repository import ProjectionsRepository
from app.databricks.repositories.home_repository import HomeRepository
from app.utils.date_utils import get_home_relative_date
from app.cache import cache

class ProjectionsService:
	def __init__(self):
		ds = DashboardService()

		# print('ENTRA EN PROJECTION SERVICE', flush=True)
		# ====== 1) CALCULADO desde get_table_data_new() ======
		calc = ds.get_table_data_new()  # Dict
		if not isinstance(calc, dict) or "data" not in calc:
			raise RuntimeError("get_table_data_new() no devolvió el diccionario esperado")

		data_block = calc["data"]
		rows = data_block.get("data")
		raw_df = data_block.get("raw_df")
		if not isinstance(rows, (list, tuple)) or not rows:
			raise RuntimeError("get_table_data_new()['data']['data'] no trae filas")

		# DF calculado, con columnas mtd_*, ytd_* etc para cada id_kpi
		self.df_calc = self._build_calc_df_from_rows(rows)

		# ====== 2) Waterfall ======
		self.wsvc = WaterfallService(self.df_calc)

		# ====== 3) Config ======
		cfg_path = Path('app') / 'config' / 'waterfalls_config.json'
		if not cfg_path.exists():
			cfg_path = Path('app') / 'services' / 'waterfalls_config.json'
		with open(cfg_path, 'r', encoding='utf-8') as f:
			self.cfg = json.load(f)

		# ====== 4) Especificación de KPIs por compañía (REGLAS DE NEGOCIO) ======
		# Cada CIA:
		#   - kpis: lista de KPI IDs que se suman
		#   - factor: multiplicador aplicado DESPUÉS de sumar
		# IMPORTANTE:
		#   * CEN = suma de 3 KPIs
		#   * CMZ = multiplicado por 0.5
		self.kpi_spec = {
			"MLP": {
				"kpis": ["PUERTO_CU_FINO_FILTRADO_PAGABLE"],
				"factor": 1.0,
			},
			"CEN": {
				"kpis": [
					"MS_CU_FINO_PAGABLE_FILTRADO",
					"MET_PRODUCCION_DE_COBRE",
					"OXE_PRODUCCION_DE_COBRE",
				],
				"factor": 1.0,
			},
			"ANT": {
				"kpis": ["PRODUCCION_CATODOS"],
				"factor": 1.0,
			},
			"CMZ": {
				"kpis": ["PRODUCCION_COBRE_TOTAL_PRODUCCION"],
				"factor": 0.5,  # regla: CMZ es la mitad
			},
		}
		# print('PROJECTION SERVICE INICIALIZADO', flush=True)

	# ---------- Helpers básicos ----------
	def _safe_float(self, v):
		if v is None:
			return None
		if isinstance(v, (int, float)):
			return float(v)
		s = str(v).strip()
		if s == "" or s.lower() in {"nan", "none", "null", "-"}:
			return None
		try:
			return float(s)
		except Exception:
			pass

		# normalización de separadores
		if "," in s and "." in s:
			if s.rfind(",") > s.rfind("."):
				s = s.replace(".", "").replace(",", ".")
			else:
				s = s.replace(",", "")
		elif "," in s:
			s = s.replace(",", "")
		else:
			parts = s.split(".")
			if len(parts) > 2:
				s = "".join(parts[:-1]) + "." + parts[-1]
			else:
				try:
					return float(s)
				except Exception:
					s = s.replace(".", "")
		try:
			return float(s)
		except Exception:
			return None

	def _build_calc_df_from_rows(self, rows: list) -> pd.DataFrame:
		# print('ENTRA EN BUILD_CALC', flush=True)
		"""
		Armamos dataframe con columnas que necesitamos:
			0: id_kpi
			12: mtd_budget | 14: mtd_ol66 | 15: mtd_pm | 16: mtd_real
			20: ytd_budget | 21: ytd_pm   | 22: ytd_ol66 | 23: ytd_real
			27: ytd_budget_anual | 28: mtd_budget_mensual  <-- NUEVO
		"""
		out = []
		for row in rows:
			# === MODIFICADO: Aumentamos padding a 29 ===
			r = list(row) + [None] * (29 - len(row) if len(row) < 29 else 0)

			item = {
				"id_kpi":     r[0],
				"mtd_budget": self._safe_float(r[12]),
				"mtd_ol66":   self._safe_float(r[14]),
				"mtd_pm":     self._safe_float(r[15]),
				"mtd_real":   self._safe_float(r[16]),
				"ytd_budget": self._safe_float(r[20]),
				"ytd_pm":     self._safe_float(r[21]),
				"ytd_ol66":   self._safe_float(r[22]),
				"ytd_real":   self._safe_float(r[23]),
				# === NUEVO: Columnas para target de kpi_card ===
				"ytd_budget_anual":   self._safe_float(r[27]),
				"mtd_budget_mensual": self._safe_float(r[28]),
			}
			out.append(item)
		df = pd.DataFrame(out)
		return df

	# ---------- Helpers negocio (CIA-level y TOTAL con reglas CEN/CMZ) ----------

	def _sum_for_cia_from_calcdf(self, df_in: pd.DataFrame, cia: str,
								col_budget: str | None,
								col_ol66: str | None,
								col_pm: str | None,
								col_real: str | None,
								# === MODIFICADO: Añadimos columnas opcionales ===
								col_mtd_budget_mensual: str | None = None,
								col_ytd_budget_anual: str | None = None
								) -> Dict[str, Any]:
		"""
		Devuelve los valores (ppto, ol66, pm, real) para una CIA usando self.kpi_spec:
		- Suma todos los KPIs listados
		- Luego aplica factor
		Si alguno falta -> resultado final para esa métrica es None.
		"""
		spec = self.kpi_spec[cia]
		kpi_ids = spec["kpis"]
		factor = spec.get("factor", 1.0)

		def collect(colname: str | None) -> float | None:
			if not colname:
				return None
			# === MODIFICADO: Asegurarse que la columna exista en el DF ===
			if colname not in df_in.columns:
				return None
			
			total_val = 0.0
			any_none = False
			for kpi_id in kpi_ids:
				sub = df_in.loc[df_in["id_kpi"] == kpi_id]
				if sub.empty:
					any_none = True
					continue
				v = sub.iloc[0].get(colname, None)
				if v is None or (isinstance(v, float) and pd.isna(v)):
					any_none = True
				else:
					total_val += v
			if any_none and total_val == 0.0:
				# si hubo missing en TODOS, devolvemos None
				# (si alguno aportó valor >0, igual queremos None porque está incompleto)
				# Para ser estrictos: si faltó alguno => None
				# porque es producción total por la CIA.
				# mantenemos esta semántica.
				return None
			# si hubo algún None parcial pero otros sí dieron valor, igual
			# seguimos la semántica estricta -> None
			if any_none:
				return None
			return total_val * factor

		return {
			"ppto": collect(col_budget),
			"ol66": collect(col_ol66),
			"pm":   collect(col_pm),
			"real": collect(col_real),
			# === MODIFICADO: Devolvemos los nuevos valores ===
			"mtd_budget_mensual": collect(col_mtd_budget_mensual),
			"ytd_budget_anual":   collect(col_ytd_budget_anual)
		}

	def _sum_for_cia_timeseries(
		self,
		df_in: pd.DataFrame,
		cia: str,
		filtro_mask: pd.Series
	) -> pd.DataFrame:
		"""
		Para funciones de series diarias/mensuales.
		Toma df_in con columnas:
			id_kpi, d, plan_reporte, nivel_reporte, valor
		y filtra las filas relevantes (filtro_mask),
		luego para esa CIA:
			- agrupa por fecha/plan/nivel y suma TODOS los kpis de la spec
			- aplica factor (CMZ 0.5)
		Retorna un df con:
			d, plan_reporte, nivel_reporte, valor_sum (ya factorizado)
		"""
		spec = self.kpi_spec[cia]
		kpi_ids = spec["kpis"]
		factor = spec.get("factor", 1.0)

		sub = df_in[filtro_mask & (df_in["id_kpi"].isin(kpi_ids))].copy()
		if sub.empty:
			return pd.DataFrame(columns=["d","plan_reporte","nivel_reporte","valor_sum"])

		grp = (
			sub
			.groupby(["d","plan_reporte","nivel_reporte"], dropna=False)["valor"]
			.sum(min_count=1)
			.reset_index()
		)
		grp["valor_sum"] = grp["valor"] * factor
		grp = grp.drop(columns=["valor"])
		return grp

	def _series_for_cia_by_plan_and_level(
		self,
		df_all: pd.DataFrame,
		cia: str,
		plan: str,
		nivel: str
	) -> pd.DataFrame:
		"""
		Devuelve dataframe solo para esa cia+plan+nivel, ya consolidado (suma kpis y factor).
		Columnas: d, valor_sum
		"""
		mask = (
			(df_all["plan_reporte"] == plan) &
			(df_all["nivel_reporte"] == nivel)
		)
		agg_df = self._sum_for_cia_timeseries(df_all, cia, mask)
		return agg_df[["d","valor_sum"]]

	def _lookup_daily_series(
		self, all_days: list[str],
		df_series: pd.DataFrame,
		allow_future: bool,
		last_fill_idx: int
	) -> list[float | None]:
		"""
		df_series: columnas d (date), valor_sum (float)
		all_days: lista YYYY-MM-DD
		allow_future: si True (PM) permitimos valores futuros
		"""
		m = {d.strftime("%Y-%m-%d"): v for d, v in zip(df_series["d"], df_series["valor_sum"])}
		out = []
		for i, dx in enumerate(all_days):
			if dx in m:
				if i <= last_fill_idx or allow_future:
					v = m[dx]
					out.append(float(v) if pd.notna(v) else None)
				else:
					out.append(None)
			else:
				out.append(None)
		return out

	def _pick_month_end_value_for_cia(
		self, df_in: pd.DataFrame,
		cia: str,
		plan: str,
		y: int,
		m: int,
		nivel_filtrado: str
	) -> float | None:
		"""
		Para un mes (y,m). Tomamos el último valor <= fin de mes
		del plan/nivel indicado para ESA CIA, sumando kpis y aplicando factor.
		Esto reemplaza antes 'pick_month_end_value(df_bl, kpi_id, ...)' pero
		ahora puede ser multikpi (CEN) y factor (CMZ).
		"""
		spec = self.kpi_spec[cia]
		kpi_ids = spec["kpis"]
		factor = spec.get("factor", 1.0)

		first_day = date(y, m, 1)
		last_day = date(y, m, monthrange(y, m)[1])

		sub = df_in[
			(df_in["id_kpi"].isin(kpi_ids)) &
			(df_in["plan_reporte"] == plan) &
			(df_in["nivel_reporte"] == nivel_filtrado) &
			(df_in["d"] >= first_day) &
			(df_in["d"] <= last_day)
		].copy()

		if sub.empty:
			return None

		# Para cada kpi tomamos el último valor <= fin de mes
		# luego sumamos y factor.
		vals = []
		for k in kpi_ids:
			k_rows = sub[sub["id_kpi"] == k].sort_values("d")
			if k_rows.empty:
				return None
			v = k_rows["valor"].iloc[-1]
			if pd.isna(v):
				return None
			vals.append(float(v))
		if not vals:
			return None
		return sum(vals) * factor

	def _pick_value_at_date_for_cia(
			self, df_in: pd.DataFrame,
			cia: str,
			plan: str,
			target_date: date,
			nivel_filtrado: str
		) -> float | None:
		"""
		Para un plan/nivel, tomamos el último valor <= target_date
		para ESA CIA, sumando kpis y aplicando factor.
		"""


		spec = self.kpi_spec[cia]
		kpi_ids = spec["kpis"]
		factor = spec.get("factor", 1.0)


		sub = df_in[
			(df_in["id_kpi"].isin(kpi_ids)) &
			(df_in["plan_reporte"] == plan) &
			(df_in["nivel_reporte"] == nivel_filtrado) &
			(df_in["d"] <= target_date)  # Usamos target_date aquí
		].copy()

		if sub.empty:
	
			return None

	
		# Para cada kpi tomamos el último valor <= target_date
		# luego sumamos y factor.
		vals = []
		for k in kpi_ids:
			k_rows = sub[sub["id_kpi"] == k].sort_values("d")
			if k_rows.empty:
				return None

			v_row = k_rows.iloc[-1] # Get the last row
			v = v_row["valor"]
			v_date = v_row["d"]
			

			if pd.isna(v):
				return None
			vals.append(float(v))

		if not vals:
			return None

		total_sum = sum(vals)
		final_val = total_sum * factor
		return final_val

	def _sum_day_range_for_cia(
		self, df_in: pd.DataFrame,
		cia: str,
		plan: str,
		d_from: date,
		d_to: date
	) -> float | None:
		"""
		Suma DAY en rango [d_from, d_to] para una cia
		usando suma multikpi + factor.
		"""


		spec = self.kpi_spec[cia]
		kpi_ids = spec["kpis"]
		factor = spec.get("factor", 1.0)


		if d_from > d_to:
			return 0.0 # No es None, es 0.

		sub = df_in[
			(df_in["id_kpi"].isin(kpi_ids)) &
			(df_in["plan_reporte"] == plan) &
			(df_in["nivel_reporte"] == "DAY") &
			(df_in["d"] >= d_from) &
			(df_in["d"] <= d_to)
		].copy()

		if sub.empty:
			return None


		# sumar por kpi, luego totalizar, luego factor
		out_total = 0.0
		any_none = False

		# Chequeo estricto: necesitamos data DAY para TODOS los KPIs?
		# El código original suma los que encuentra. Si falta uno, da None al final.
		kpis_found = set(sub["id_kpi"])

		for k in kpi_ids:
			if k not in kpis_found:
				# print(f"[DEBUG][_sum_day_range_for_cia] Missing DAY data for KPI={k} in range. Marking as None.", flush=True)
				any_none = True
				continue # No necesitamos sumar si ya falta uno

			sk = sub[sub["id_kpi"] == k]["valor"]
			# sk.empty() no debería pasar gracias al check de kpis_found, pero lo dejamos
			if sk.empty:
				# print(f"[DEBUG][_sum_day_range_for_cia] Data for KPI={k} is empty (unexpected).", flush=True)
				any_none = True
				continue

			vsum = pd.to_numeric(sk, errors="coerce").sum(min_count=1) # min_count=1 -> si todos son NaN, da NaN
			# print(f"[DEBUG][_sum_day_range_for_cia] KPI={k}, Sum={vsum}", flush=True)

			if pd.isna(vsum):
				# print(f"[DEBUG][_sum_day_range_for_cia] Sum for KPI={k} is NaN. Marking as None.", flush=True)
				any_none = True
			else:
				out_total += float(vsum)

		if any_none and out_total == 0.0:
			# print(f"[DEBUG][_sum_day_range_for_cia] All KPIs found had missing/NaN data. Returning None.", flush=True)
			return None
		if any_none:
			# print(f"[DEBUG][_sum_day_range_for_cia] Some KPIs were missing or NaN. Returning None.", flush=True)
			return None

		final_val = out_total * factor
		# print(f"[DEBUG][_sum_day_range_for_cia] Sum={out_total}, Factor={factor}, FinalValue={final_val}", flush=True)
		return final_val

	# ---------- Waterfall ----------
	def _find_config_for_kpi(self, kpi_id: str) -> Dict[str, Any]:
		# print(f'ENTRA EN FIND CONFIG for kpi {kpi_id}', flush=True)
		waterfalls = self.cfg.get("waterfalls", {})
		for _, wf_cfg in waterfalls.items():
			pm = wf_cfg.get("pm_kpis", {})
			for _, lst in pm.items():
				if kpi_id in lst:
					return wf_cfg
		for _, wf_cfg in waterfalls.items():
			if wf_cfg.get("kpi_id") == kpi_id:
				return wf_cfg
		raise KeyError(f"No se encontró configuración de waterfall para KPI '{kpi_id}'.")

	@cache.memoize(timeout=300)
	def get_waterfall_payload(self, kpi_ids: List[str], periods: List[str]) -> Dict[str, Any]:
		# print('ENTRA EN GET WATERFALL', flush=True)
		items = []
		for kpi_id in kpi_ids:
			wf_cfg = self._find_config_for_kpi(kpi_id)
			for period in periods:
				wf = self.wsvc.calculate_waterfall(wf_cfg, period=period.lower())
				items.append({
					"kpi_id": kpi_id,
					"period": period.lower(),
					**wf
				})
		return {"items": items}

	# ---------- Production Table ----------
	@cache.memoize(timeout=300)
	def get_production_table_payload(self, period: str) -> Dict[str, Any]:
		# print(f'ENTRA EN GET PRODUCTION TABLE for period {period}', flush=True)
		"""
		Tabla de producción por operación (MLP, CEN, ANT, CMZ) + TOTAL,
		con reglas de negocio:
		  - CEN = MS_CU_FINO_PAGABLE_FILTRADO + MET_PRODUCCION_DE_COBRE + OXE_PRODUCCION_DE_COBRE
		  - CMZ = PRODUCCION_COBRE_TOTAL_PRODUCCION * 0.5
		"""
		period = period.lower()
		df = self.df_calc

		def pick_col(prefix):
			# ejemplo: period = 'mtd' -> buscamos mtd_pm, mtd_real, etc
			return f"{period}_{prefix}"

		col_pm   = pick_col("pm")      if pick_col("pm")      in df.columns else None
		col_real = pick_col("real")    if pick_col("real")    in df.columns else None
		col_bg   = pick_col("budget")  if pick_col("budget")  in df.columns else None
		col_ol66 = pick_col("ol66")    if pick_col("ol66")    in df.columns else None

		def diff_pair(rv, bv):
			if rv is None or bv is None:
				return None, None
			d = rv - bv
			p = (rv / bv - 1.0) * 100.0 if bv != 0 else None
			return d, p

		rows_out = []
		totals_acc = {"ppto": 0.0, "ol66": 0.0, "pm": 0.0, "real": 0.0}
		totals_any_none = {"ppto": False, "ol66": False, "pm": False, "real": False}

		for cia in ["MLP", "CEN", "ANT", "CMZ"]:
			vals = self._sum_for_cia_from_calcdf(
				df, cia,
				col_budget=col_bg,
				col_ol66=col_ol66,
				col_pm=col_pm,
				col_real=col_real
			)
			ppto_v = vals["ppto"]
			ol66_v = vals["ol66"]
			pm_v   = vals["pm"]
			real_v = vals["real"]

			d_ppto, p_ppto = diff_pair(real_v, ppto_v)
			d_ol66, p_ol66 = diff_pair(real_v, ol66_v)
			d_pm,   p_pm   = diff_pair(real_v, pm_v)

			rows_out.append({
				"op": cia,
				"ppto": ppto_v,
				"ol66": ol66_v,
				"pm": pm_v,
				"real": real_v,
				"d_ppto": d_ppto,
				"p_ppto": p_ppto,
				"d_ol66": d_ol66,
				"p_ol66": p_ol66,
				"d_pm": d_pm,
				"p_pm": p_pm
			})

			# acumular para TOTAL
			for key, v in [("ppto", ppto_v), ("ol66", ol66_v), ("pm", pm_v), ("real", real_v)]:
				if v is None:
					totals_any_none[key] = True
				else:
					if not totals_any_none[key]:
						totals_acc[key] += v

		def tdiff(key):
			if totals_any_none["real"] or totals_any_none[key]:
				return None, None
			rv = totals_acc["real"]
			bv = totals_acc[key]
			d = rv - bv
			p = (rv / bv - 1.0) * 100.0 if bv != 0 else None
			return d, p

		d_ppto, p_ppto = tdiff("ppto")
		d_ol66, p_ol66 = tdiff("ol66")
		d_pm,   p_pm   = tdiff("pm")

		total_row = {
			"op": "TOTAL",
			"ppto": None if totals_any_none["ppto"] else totals_acc["ppto"],
			"ol66": None if totals_any_none["ol66"] else totals_acc["ol66"],
			"pm":   None if totals_any_none["pm"]   else totals_acc["pm"],
			"real": None if totals_any_none["real"] else totals_acc["real"],
			"d_ppto": d_ppto, "p_ppto": p_ppto,
			"d_ol66": d_ol66, "p_ol66": p_ol66,
			"d_pm": d_pm,     "p_pm": p_pm
		}

		return {"period": period, "rows": rows_out, "total": total_row}

	@cache.memoize(timeout=300)
	def get_plan_vs_real_timeseries(self, year: int = None):
		year = year or date.today().year
		d0, d1 = date(year,1,1), date(year,12,31)

		# lista completa de días del año
		all_days = []
		d = d0
		while d <= d1:
			all_days.append(d.isoformat())
			d += timedelta(days=1)

		today = date.today()
		last_fill_idx = min(len(all_days)-1, (today - d0).days)

		# kpi_ids = todos los KPIs base involucrados en las cias
		# (para pedir al repo)
		kpi_ids_all = sorted({k for spec in self.kpi_spec.values() for k in spec["kpis"]})

		# print("[PVRL][svc] get_plan_vs_real_timeseries → creando ProjectionsRepository", flush=True)
		repo = ProjectionsRepository()

		df = repo.get_timeseries_all_levels(kpi_ids_all, year)
		# print(f"[PVRL][svc] DF recibido rows={len(df)}", flush=True)
		if df.empty:
			return {"items": []}

		ayer = today - timedelta(days=1)
		# overrides SOLO a nivel DAY REAL del día anterior (igual que antes)
		df_ovr = repo.get_overrides_day(ayer)
		# print(f"[PVRL][svc] overrides ayer={ayer} rows={len(df_ovr)}", flush=True)
		if not df_ovr.empty:
			mask = (df["nivel_reporte"].str.upper() == "DAY") & (df["d"] == ayer)
			if mask.any():
				df = df.set_index(["id_kpi","d","plan_reporte","nivel_reporte"])
				for _, r in df_ovr.iterrows():
					key = (r["id_kpi"], ayer, r["plan_reporte"], "DAY")
					if key in df.index:
						df.loc[key, "valor"] = r["valor"]
				df = df.reset_index()

		# normalización
		df_main = df.copy()
		df_main["d"] = pd.to_datetime(df_main["d"]).dt.date
		df_main["plan_reporte"] = df_main["plan_reporte"].str.upper()
		df_main["nivel_reporte"] = df_main["nivel_reporte"].str.upper()

		# helper interno para series diarias tipo build_series(), pero ahora CIA-aware
		def build_daily_list_for(cia: str, plan: str, nivel: str, allow_future: bool):
			sub_df = self._series_for_cia_by_plan_and_level(df_main, cia, plan, nivel)
			return self._lookup_daily_series(
				all_days=all_days,
				df_series=sub_df,
				allow_future=allow_future,
				last_fill_idx=last_fill_idx
			)

		# ==== PRE-CÁLCULOS PARA SERIES MENSUALES (YTD mensualizado) ====
		cur_year = today.year
		cur_month = today.month
		ayer = today - timedelta(days=1)

		# Balance libro MTDCB para cerrar meses anteriores
		df_bl = repo.get_balance_libro_mtdcb(kpi_ids_all, cur_year)
		if df_bl is None or df_bl.empty:
			df_bl = pd.DataFrame(columns=["id_kpi","d","plan_reporte","nivel_reporte","valor"])
		else:
			df_bl = df_bl.copy()
			df_bl["d"] = pd.to_datetime(df_bl["d"]).dt.date
			df_bl["plan_reporte"] = df_bl["plan_reporte"].str.upper()
			df_bl["nivel_reporte"] = df_bl["nivel_reporte"].str.upper()
			df_bl = df_bl[df_bl["nivel_reporte"]=="MTDCB"]

		def last_day_of_month(y, m):
			return date(y, m, monthrange(y, m)[1])

		def pick_month_end_value_for_cia_plan(cia: str, plan: str, y: int, m: int):
			# desde balance libro MTDCB
			return self._pick_month_end_value_for_cia(
				df_bl, cia, plan, y, m, "MTDCB"
			)

		# Para el mes actual necesitamos:
		# - budget del mes actual
		# - proyección actual (real hasta ayer + pm resto)
		# Para eso reutilizamos lógica con df_main (df timeseries completo)

		def month_sum_day_for_cia(cia: str, plan: str, y: int, m: int):
			first_d = date(y, m, 1)
			last_d  = last_day_of_month(y, m)
			return self._sum_day_range_for_cia(df_main, cia, plan, first_d, last_d)

		def month_mtd_last_for_cia(cia: str, plan: str, y: int, m: int):
			# último MTD <= fin de mes
			spec = self.kpi_spec[cia]
			kpi_ids = spec["kpis"]
			factor = spec.get("factor", 1.0)

			last_d = last_day_of_month(y, m)
			sub = df_main[
				(df_main["id_kpi"].isin(kpi_ids)) &
				(df_main["plan_reporte"]==plan) &
				(df_main["nivel_reporte"]=="MTD") &
				(df_main["d"]<=last_d)
			].copy()
			if sub.empty:
				return None
			vals = []
			for k in kpi_ids:
				sk = sub[sub["id_kpi"]==k].sort_values("d")
				if sk.empty:
					return None
				v = sk["valor"].iloc[-1]
				if pd.isna(v):
					return None
				vals.append(float(v))
			if not vals:
				return None
			return sum(vals)*factor

		def plan_month_value_for_cia(cia: str, plan: str, y: int, m: int):
			s_day = month_sum_day_for_cia(cia, plan, y, m)
			if s_day is not None:
				return s_day
			return month_mtd_last_for_cia(cia, plan, y, m)

		def projected_month_for_cia(cia: str, y: int, m: int):
			first_d = date(y, m, 1)
			last_d  = last_day_of_month(y, m)
			cut_ayer = min(ayer, last_d)

			# real 1..ayer
			real_acum = self._sum_day_range_for_cia(df_main, cia, "REAL", first_d, cut_ayer)

			# PM hoy..fin
			start_pm = max(ayer + timedelta(days=1), first_d)
			pm_rest = self._sum_day_range_for_cia(df_main, cia, "PM", start_pm, last_d)

			if real_acum is None and pm_rest is None:
				return None
			return (real_acum or 0.0) + (pm_rest or 0.0)

		items = []

		# Vamos CIA por CIA, generar payloads igual que antes pero ya corregidos
		for cia in ["MLP","CEN","ANT","CMZ"]:
			pm_day      = build_daily_list_for(cia, "PM",      "DAY", allow_future=True)
			real_day    = build_daily_list_for(cia, "REAL",    "DAY", allow_future=False)
			pm_mtd      = build_daily_list_for(cia, "PM",      "MTD", allow_future=True)
			mtd_budget  = build_daily_list_for(cia, "BUDGET",  "MTD", allow_future=False)
			mtd_real    = build_daily_list_for(cia, "REAL",    "MTD", allow_future=False)
			ytd_bg_days = build_daily_list_for(cia, "BUDGET",  "YTD", allow_future=False)
			ytd_real_d  = build_daily_list_for(cia, "REAL",    "YTD", allow_future=False)

			# === Construcción YTD mensual ===
			ytd_month_labels = []
			ytd_month_budget = []
			ytd_month_real   = []

			# meses cerrados (1..cur_month-1) del balance libro MTDCB
			for mm in range(1, cur_month):
				last_d_m = last_day_of_month(cur_year, mm)
				lbl = last_d_m.strftime("%b").upper()
				ytd_month_labels.append(lbl)

				bg_val   = pick_month_end_value_for_cia_plan(cia, "BUDGET", cur_year, mm)
				real_val = pick_month_end_value_for_cia_plan(cia, "REAL",   cur_year, mm)

				ytd_month_budget.append(bg_val if bg_val is not None else None)
				ytd_month_real.append(real_val if real_val is not None else None)

			# mes actual
			last_cur = last_day_of_month(cur_year, cur_month)
			cur_lbl  = last_cur.strftime("%b").upper()
			ytd_month_labels.append(cur_lbl)

			cur_budget = plan_month_value_for_cia(cia, "BUDGET", cur_year, cur_month)
			cur_real   = projected_month_for_cia(cia, cur_year, cur_month)

			ytd_month_budget.append(cur_budget if cur_budget is not None else None)
			ytd_month_real.append(cur_real if cur_real is not None else None)

			items.append({
				"kpi_id":   ",".join(self.kpi_spec[cia]["kpis"]),
				"cia":      cia,
				"dates":    all_days,
				"pm_day":       pm_day,
				"real_day":     real_day,
				"pm_mtd":       pm_mtd,
				"real_mtd":     mtd_real,
				"budget_mtd":   mtd_budget,
				"pm_ytd":       ytd_bg_days,   # legacy daily accum budget
				"real_ytd":     ytd_real_d,    # legacy daily accum real

				"ytd_month_labels": ytd_month_labels,
				"ytd_month_budget": ytd_month_budget,
				"ytd_month_real":   ytd_month_real,
			})

		# print(f"[PVRL][svc] payload items={len(items)}", flush=True)
		return {"items": items}

	@cache.memoize(timeout=300)
	def get_monthly_close_table_payload(self, year: int | None = None) -> dict:
			# print("\n[DEBUG][get_monthly_close_table_payload] --- INICIANDO CÁLCULO CIERRE MENSUAL ---", flush=True)
			
			today = date.today()
			year = year or today.year
			
			# print(f"[DEBUG][get_monthly_close_table_payload] Fecha de 'today': {today}", flush=True)
			# print(f"[DEBUG][get_monthly_close_table_payload] Año a procesar: {year}", flush=True)

			last_closed_month = today.month - 1 if today.year == year else 12
			
			# print(f"[DEBUG][get_monthly_close_table_payload] Último mes cerrado (calculado): {last_closed_month}", flush=True)

			if last_closed_month <= 0:
				# print(f"[DEBUG][get_monthly_close_table_payload] 'last_closed_month' es <= 0. Retornando lista vacía.", flush=True)
				return {"year": year, "months": []}

			# repo data
			repo = ProjectionsRepository()
			kpi_ids_all = sorted({k for spec in self.kpi_spec.values() for k in spec["kpis"]})
			
			# print(f"[DEBUG][get_monthly_close_table_payload] Buscando 'balance_libro_mtdcb' (Datos Primarios) para KPIs: {kpi_ids_all}", flush=True)
			df_bl_raw = repo.get_balance_libro_mtdcb(kpi_ids_all, year)
			
			if df_bl_raw.empty:
				# print(f"[DEBUG][get_monthly_close_table_payload] repo.get_balance_libro_mtdcb devolvió un DataFrame VACÍO. Retornando lista vacía.", flush=True)
				return {"year": year, "months": []}

			# print(f"[DEBUG][get_monthly_close_table_payload] El Repo (Balance Libro) devolvió {len(df_bl_raw)} filas. Procediendo a filtrar...", flush=True)

			df_bl = df_bl_raw.copy()
			df_bl["d"] = pd.to_datetime(df_bl["d"]).dt.date
			df_bl["plan_reporte"] = df_bl["plan_reporte"].str.upper()
			df_bl["nivel_reporte"] = df_bl["nivel_reporte"].str.upper()
			df_bl = df_bl[df_bl["nivel_reporte"] == "MTDCB"]
			
			# --- INICIO BLOQUE FALLBACK ---
			# Obtener datos de 'data_vpst' (WEEKLY_REPORT_DATA_QUERY) para usarlos como fallback
			# print(f"[DEBUG][get_monthly_close_table_payload] Buscando 'timeseries_all_levels' (Fallback MTD REAL) para KPIs: {kpi_ids_all}", flush=True)
			df_main_raw = repo.get_timeseries_all_levels(kpi_ids_all, year)
			
			# Crear un DF vacío por defecto para el fallback
			df_fallback_mtd = pd.DataFrame(columns=["id_kpi","d","plan_reporte","nivel_reporte","valor"]) 
			
			if df_main_raw is not None and not df_main_raw.empty:
				# print(f"[DEBUG][get_monthly_close_table_payload] El Repo (timeseries) devolvió {len(df_main_raw)} filas. Filtrando para fallback...", flush=True)
				df_main = df_main_raw.copy()
				df_main["d"] = pd.to_datetime(df_main["d"]).dt.date
				df_main["plan_reporte"] = df_main["plan_reporte"].str.upper()
				df_main["nivel_reporte"] = df_main["nivel_reporte"].str.upper()
				
				# Filtramos solo MTD REAL, que es lo único que nos interesa para el fallback
				df_fallback_mtd = df_main[
					(df_main["nivel_reporte"] == "MTD") & 
					(df_main["plan_reporte"] == "REAL")
				].copy()
				
				# print(f"[DEBUG][get_monthly_close_table_payload] Filas de fallback (MTD REAL) listas: {len(df_fallback_mtd)}", flush=True)
			# else:
				
				# print(f"[DEBUG][get_monthly_close_table_payload] ADVERTENCIA: El DataFrame 'timeseries_all_levels' (fallback) vino vacío.", flush=True)
			# --- FIN BLOQUE FALLBACK ---


			# print(f"[DEBUG][get_monthly_close_table_payload] Filas después de filtrar por 'MTDCB': {len(df_bl)}", flush=True)
			# if df_bl.empty:
				# print(f"[DEBUG][get_monthly_close_table_payload] ADVERTENCIA: El DataFrame (df_bl) está vacío DESPUÉS de filtrar por 'MTDCB'.", flush=True)

			months_payload = []
			
			# print(f"[DEBUG][get_monthly_close_table_payload] Iniciando bucle para meses 1 hasta {last_closed_month}", flush=True)

			for m in range(1, last_closed_month + 1):
				last_day_m = date(year, m, monthrange(year, m)[1])

				rows = []
				total_real = 0.0
				total_bg = 0.0
				any_real_none = False
				any_bg_none = False

				for cia in ["MLP","CEN","ANT","CMZ"]:
					# BUDGET (sin cambios, siempre de df_bl)
					bg_v = self._pick_month_end_value_for_cia(df_bl, cia, "BUDGET", year, m, "MTDCB")

					# REAL (prioridad 1: df_bl - Balance Libro)
					real_v = self._pick_month_end_value_for_cia(df_bl, cia, "REAL", year, m, "MTDCB")
					
					# Lógica de FALLBACK (prioridad 2: df_fallback_mtd)
					# Solo aplica al ÚLTIMO MES CERRADO (m == last_closed_month)
					# y solo si el valor primario (real_v) es nulo O cero.
					is_last_month = (m == last_closed_month)
					is_missing_or_zero = (real_v is None or real_v == 0)

					if is_last_month and is_missing_or_zero:
						print(f"[DEBUG][Fallback] CIA={cia}, Mes={m}. Valor MTDCB REAL missing/cero (Valor: {real_v}). Buscando fallback MTD REAL.", flush=True)
						
						# Usamos el df_fallback_mtd que preparamos antes
						real_fallback_v = self._pick_month_end_value_for_cia(
							df_fallback_mtd, cia, "REAL", year, m, "MTD"
						)
						
						# Solo usamos el fallback si existe y NO es cero
						if real_fallback_v is not None and real_fallback_v != 0:
							real_v = real_fallback_v # Sobreescribimos con el fallback
							print(f"[DEBUG][Fallback] CIA={cia}, Mes={m}. Fallback MTD REAL encontrado: {real_v}", flush=True)
						else:
							print(f"[DEBUG][Fallback] CIA={cia}, Mes={m}. Fallback MTD REAL NO encontrado o también es nulo/cero.", flush=True)
					
					# El resto de la lógica continúa con 'real_v' (ya sea el original o el del fallback)

					if real_v is None:
						any_real_none = True
					else:
						if not any_real_none:
							total_real += real_v

					if bg_v is None:
						any_bg_none = True
					else:
						if not any_bg_none:
							total_bg += bg_v

					delta = None if (real_v is None or bg_v is None) else (real_v - bg_v)

					rows.append({
						"cia": cia,
						"real": real_v,
						"budget": bg_v,
						"delta": delta
					})

				total_real_v = None if any_real_none else total_real
				total_bg_v   = None if any_bg_none   else total_bg
				total_delta  = None if (total_real_v is None or total_bg_v is None) else (total_real_v - total_bg_v)

				months_payload.append({
					"month": m,
					"label": last_day_m.strftime("%b").upper(),
					"last_day": last_day_m.isoformat(),
					"rows": rows,
					"total": {
						"cia": "TOTAL",
						"real": total_real_v,
						"budget": total_bg_v,
						"delta": total_delta
					}
				})
			
			# print(f"[DEBUG][get_monthly_close_table_payload] Bucle finalizado. Total de meses en payload: {len(months_payload)}", flush=True)
			return {"year": year, "months": months_payload}
	
	@cache.memoize(timeout=300)
	def get_projected_month_table_payload(self, year: int | None = None, month: int | None = None) -> dict:
		"""
		Tabla del mes actual:
		  Proyectado | PM | Δ | Budget | Δ | F3+9 | Δ | O6+6 | Δ
		con las mismas reglas CEN/CMZ.
		"""
		print("\n" + "="*50, flush=True)
		# print(f"[DEBUG][get_projected_month_table_payload] START", flush=True)
		print("="*50 + "\n", flush=True)

		today = date.today()
		year = year or today.year
		month = month or today.month

		# print(f"[DEBUG][get_projected_month_table_payload] Today={today}, Year={year}, Month={month}", flush=True)

		last_day = date(year, month, monthrange(year, month)[1])
		ayer = min(today - timedelta(days=1), last_day)
		first_day = date(year, month, 1)

		# print(f"[DEBUG][get_projected_month_table_payload] FirstDay={first_day}, LastDay={last_day}, Ayer={ayer}", flush=True)

		repo = ProjectionsRepository()
		kpi_ids_all = sorted({k for spec in self.kpi_spec.values() for k in spec["kpis"]})
		# print(f"[DEBUG][get_projected_month_table_payload] Loading timeseries for KPIs: {kpi_ids_all}", flush=True)

		df = repo.get_timeseries_all_levels(kpi_ids_all, year)

		if df.empty:
			# print(f"[DEBUG][get_projected_month_table_payload] No timeseries data found from repo. Returning empty.", flush=True)
			return {
				"year": year, "month": month, "label": last_day.strftime("%b").upper(),
				"rows": [], "total": {},
				"first_day": first_day.isoformat(),
				"last_day": last_day.isoformat(),
				"cutoff_yesterday": ayer.isoformat(),
			}

		# print(f"[DEBUG][get_projected_month_table_payload] Loaded {len(df)} rows from repo.", flush=True)

		df = df.copy()
		df["d"] = pd.to_datetime(df["d"]).dt.date
		df["plan_reporte"] = df["plan_reporte"].str.upper()
		df["nivel_reporte"] = df["nivel_reporte"].str.upper()

		# Helpers reutilizando las funciones CIA-aware
		def plan_month_value_cia(cia: str, plan: str):
			# print(f"\n[DEBUG][plan_month_value_cia] Calculating: CIA={cia}, PLAN={plan}", flush=True)

			# intenta DAY dentro de mes
			# print(f"[DEBUG][plan_month_value_cia] Trying SUM(DAY) from {first_day} to {last_day}...", flush=True)
			v_day = self._sum_day_range_for_cia(df, cia, plan, first_day, last_day)

			if v_day is not None:
				# print(f"[DEBUG][plan_month_value_cia] Found SUM(DAY) = {v_day}. Returning this value.", flush=True)
				return v_day

			# si no, último MTD
			# print(f"[DEBUG][plan_month_value_cia] SUM(DAY) not found. Trying LAST(MTD) at {last_day} (using _pick_month_end_value_for_cia)...", flush=True)
			v_mtd = self._pick_month_end_value_for_cia(df, cia, plan, year, month, "MTD")
			print(f"[DEBUG][plan_month_value_cia] Found LAST(MTD) = {v_mtd}. Returning this value.", flush=True)
			return v_mtd

		def projected_month_cia(cia: str):
			# print(f"\n[DEBUG][projected_month_cia] Calculating: CIA={cia}", flush=True)

			# 1. REAL MTD al día de ayer
			# print(f"[DEBUG][projected_month_cia] Getting REAL MTD at {ayer}...", flush=True)
			real_mtd_ayer = self._pick_value_at_date_for_cia(
				df, cia, "REAL", ayer, "MTD"
			)
			# print(f"[DEBUG][projected_month_cia] REAL MTD = {real_mtd_ayer}", flush=True)

			# 2. PM DAY desde hoy hasta fin de mes
			start_pm = max(ayer + timedelta(days=1), first_day)
			# print(f"[DEBUG][projected_month_cia] Getting PM DAY from {start_pm} to {last_day}...", flush=True)
			pm_rest = self._sum_day_range_for_cia(df, cia, "PM", start_pm, last_day)
			# print(f"[DEBUG][projected_month_cia] PM DAY = {pm_rest}", flush=True)

			# Lógica de suma
			if real_mtd_ayer is None and pm_rest is None:
				# print(f"[DEBUG][projected_month_cia] Both parts are None. Returning None.", flush=True)
				return None

			final_proj = (real_mtd_ayer or 0.0) + (pm_rest or 0.0)
			# print(f"[DEBUG][projected_month_cia] Final Projection = {final_proj} (Real MTD: {real_mtd_ayer or 0.0} + PM Day: {pm_rest or 0.0})", flush=True)
			return final_proj

		cias = ["MLP","CEN","ANT","CMZ"]
		rows = []
		totals = {"proj":0.0,"pm":0.0,"bg":0.0,"fc":0.0,"ol":0.0}
		any_none = {"proj":False,"pm":False,"bg":False,"fc":False,"ol":False}

		def add_total(key, val):
			if val is None:
				any_none[key] = True
			
			# Lógica nueva para sumar los meses de O66
			elif key == "o66_months":
				if val is None: # Si el dict entero es None
					any_none[key] = True
				elif not any_none[key]:
					for m, v in val.items():
						if v is not None: # Doble chequeo por valor
							totals[key][m] = totals[key].get(m, 0) + v
						else:
							# Si un valor individual es None, todo el total de o66_months es None
							any_none[key] = True
			
			elif not any_none[key]:
					totals[key] += val

		# print("\n[DEBUG][get_projected_month_table_payload] === STARTING CIA LOOP ===\n", flush=True)
		for cia in cias:
			# print(f"\n[DEBUG][get_projected_month_table_payload] --- Processing CIA: {cia} ---", flush=True)

			# print(f"[DEBUG][get_projected_month_table_payload] -> Calculating PROJ for {cia}", flush=True)
			proj = projected_month_cia(cia)

			# print(f"[DEBUG][get_projected_month_table_payload] -> Calculating PM for {cia}", flush=True)
			pm   = plan_month_value_cia(cia, "PM")
			# print(f"[DEBUG][get_projected_month_table_payload] -> Calculating BUDGET for {cia}", flush=True)
			bg   = plan_month_value_cia(cia, "BUDGET")
			# print(f"[DEBUG][get_projected_month_table_payload] -> Calculating FORECAST for {cia}", flush=True)
			fc   = plan_month_value_cia(cia, "FORECAST")  # F3+9
			# print(f"[DEBUG][get_projected_month_table_payload] -> Calculating OUTLOOK for {cia}", flush=True)
			ol   = plan_month_value_cia(cia, "OUTLOOK")   # O6+6

			# print(f"[DEBUG][get_projected_month_table_payload] --- CIA={cia} Values: PROJ={proj}, PM={pm}, BG={bg}, FC={fc}, OL={ol} ---", flush=True)

			d_pm = None if (proj is None or pm is None) else (proj - pm)
			d_bg = None if (proj is None or bg is None) else (proj - bg)
			d_fc = None if (proj is None or fc is None) else (proj - fc)
			d_ol = None if (proj is None or ol is None) else (proj - ol)

			rows.append({
				"cia": cia,
				"proj": proj,
				"pm": pm, "d_pm": d_pm,
				"bg": bg, "d_bg": d_bg,
				"fc": fc, "d_fc": d_fc,
				"ol": ol, "d_ol": d_ol,
			})

			add_total("proj", proj)
			add_total("pm", pm)
			add_total("bg", bg)
			add_total("fc", fc)
			add_total("ol", ol)

		# print("\n[DEBUG][get_projected_month_table_payload] === CIA LOOP ENDED ===\n", flush=True)

		def tdiff(key):
			if any_none["proj"] or any_none[key]:
				return None
			return totals["proj"] - totals[key]

		total_row = {
			"cia": "TOTAL",
			"proj": None if any_none["proj"] else totals["proj"],
			"pm":   None if any_none["pm"]   else totals["pm"],   "d_pm": tdiff("pm"),
			"bg":   None if any_none["bg"]   else totals["bg"],   "d_bg": tdiff("bg"),
			"fc":   None if any_none["fc"]   else totals["fc"],   "d_fc": tdiff("fc"),
			"ol":   None if any_none["ol"]   else totals["ol"],   "d_ol": tdiff("ol"),
		}

		# print(f"[DEBUG][get_projected_month_table_payload] Total Row: {total_row}", flush=True)

		# print("[DEBUG][get_projected_month_table_payload] Calculation complete. Returning payload.", flush=True)
		return {
			"year": year,
			"month": month,
			"label": last_day.strftime("%b").upper(),
			"first_day": first_day.isoformat(),
			"last_day": last_day.isoformat(),
			"cutoff_yesterday": ayer.isoformat(),
			"rows": rows,
			"total": total_row,
		}
	@cache.memoize(timeout=300)
	def get_year_projection_table_payload(self, year: int | None = None, use_day_for_rest: bool = False) -> dict:
		"""
		Tabla de proyección a DIC con mismas reglas CEN/CMZ.
		"""
		# print(f"\n[DEBUG][get_year_projection_table_payload] START Year={year}, use_day_for_rest={use_day_for_rest}\n", flush=True)

		today = date.today()
		year = year or today.year
		cur_month = today.month
		last_day_dec = date(year, 12, 31)
		next_month = min(cur_month + 1, 12)

		# print(f"[DEBUG][get_year_projection_table_payload] Today={today}, Year={year}, cur_month={cur_month}", flush=True)

		repo = ProjectionsRepository()
		kpi_ids_all = sorted({k for spec in self.kpi_spec.values() for k in spec["kpis"]})

		# a) REAL cerrados ene..mes-1 desde Balance Libro (MTDCB)
		# print(f"[DEBUG][get_year_projection_table_payload] Loading Balance Libro (MTDCB) for {year}", flush=True)
		df_bl = repo.get_balance_libro_mtdcb(kpi_ids_all, year)
		df_bl = df_bl.copy()
		if not df_bl.empty:
			df_bl["d"] = pd.to_datetime(df_bl["d"]).dt.date
			df_bl["plan_reporte"] = df_bl["plan_reporte"].str.upper()
			df_bl["nivel_reporte"] = df_bl["nivel_reporte"].str.upper()
			df_bl = df_bl[df_bl["nivel_reporte"]=="MTDCB"]
			# print(f"[DEBUG][get_year_projection_table_payload] Balance Libro loaded: {len(df_bl)} rows", flush=True)
		else:
			# print(f"[DEBUG][get_year_projection_table_payload] Balance Libro empty.", flush=True)
			df_bl = pd.DataFrame(columns=["id_kpi","d","plan_reporte","nivel_reporte","valor"])

		def last_day_of_month(y, m):
			return date(y, m, monthrange(y, m)[1])

		def real_closed_until_prev_month_cia(cia: str):
			# suma REAL MTDCB fin de cada mes cerrado (1..cur_month-1)
			# print(f"[DEBUG][real_closed_until_prev_month_cia] CIA={cia}, summing months 1 to {cur_month-1}", flush=True)
			if cur_month == 1:
				# print(f"[DEBUG][real_closed_until_prev_month_cia] No closed months. Returning 0.0", flush=True)
				return 0.0
			acc = 0.0
			any_none = False
			for mm in range(1, cur_month):
				v = self._pick_month_end_value_for_cia(df_bl, cia, "REAL", year, mm, "MTDCB")
				# print(f"[DEBUG][real_closed_until_prev_month_cia] CIA={cia}, Month={mm}, Value={v}", flush=True)
				if v is None:
					any_none = True
				else:
					if not any_none:
						acc += v
			if any_none:
				# print(f"[DEBUG][real_closed_until_prev_month_cia] Found None in closed months. Returning None.", flush=True)
				return None
			# print(f"[DEBUG][real_closed_until_prev_month_cia] Total closed value = {acc}", flush=True)
			return acc

		# b) Proyección mes actual (usa función anterior)
		# print(f"\n[DEBUG][get_year_projection_table_payload] === Getting projection for current month ({cur_month}) ===", flush=True)
		proy_mes_payload = self.get_projected_month_table_payload(year=year, month=cur_month)
		proy_mes_map = {r["cia"]: r["proj"] for r in (proy_mes_payload.get("rows") or [])}
		# print(f"[DEBUG][get_year_projection_table_payload] Projection map for current month: {proy_mes_map}", flush=True)
		# print(f"[DEBUG][get_year_projection_table_payload] === End current month projection ===\n", flush=True)


		# c) Tabla principal DAY/MTD/OUTLOOK/BUDGET para resto del año
		# print(f"[DEBUG][get_year_projection_table_payload] Loading main timeseries (DAY/MTD/etc) for {year}", flush=True)
		df_main = repo.get_timeseries_all_levels(kpi_ids_all, year)
		df_main = df_main.copy()
		if not df_main.empty:
			df_main["d"] = pd.to_datetime(df_main["d"]).dt.date
			df_main["plan_reporte"] = df_main["plan_reporte"].str.upper()
			df_main["nivel_reporte"] = df_main["nivel_reporte"].str.upper()
			# print(f"[DEBUG][get_year_projection_table_payload] Main timeseries loaded: {len(df_main)} rows", flush=True)
		else:
			# print(f"[DEBUG][get_year_projection_table_payload] Main timeseries empty.", flush=True)
			df_main = pd.DataFrame(columns=["id_kpi","d","plan_reporte","nivel_reporte","valor"])

		def o66_rest_of_year_cia(cia: str):
			# Lógica NUEVA: Devolver un dict de MTD OUTLOOK para cada mes futuro.
			# 'df_main', 'cur_month', 'year' están en el scope superior.
			# Si cur_month = 11 (Nov), el rango es (12, 13) -> solo mes 12.
			
			# print(f"[DEBUG][o66_rest_of_year_cia] CIA={cia}, collecting MTD OUTLOOK for future months (from {cur_month + 1} to 12)", flush=True)
			
			if cur_month == 12:
				# print(f"[DEBUG][o66_rest_of_year_cia] Already in Dec. Returning empty dict.", flush=True)
				return {} # Devuelve dict vacío, no 0.0

			monthly_values = {}
			any_none = False
			
			# Iterar desde el próximo mes (ej: 12) hasta Diciembre (13-1)
			for mm in range(cur_month + 1, 13):
				# Usamos el helper que busca MTD a fin de mes (corregido)
				v = self._pick_month_end_value_for_cia(df_main, cia, "OUTLOOK", year, mm, "MTD")
				# print(f"[DEBUG][o66_rest_of_year_cia] CIA={cia}, Month={mm}, MTD Value={v}", flush=True)
				
				if v is None:
					# Si falta un mes (ej: Dic MTD no existe), el total es None.
					any_none = True
					break # Salimos del bucle, el resultado será None
				else:
					monthly_values[mm] = v # Guardar por mes

			if any_none:
				# print(f"[DEBUG][o66_rest_of_year_cia] Found None in future months. Returning None.", flush=True)
				return None # Si falta un mes, el resultado es nulo
			
			# print(f"[DEBUG][o66_rest_of_year_cia] Total future MTD values = {monthly_values}", flush=True)
			return monthly_values

		def plan_dic_value_cia(cia: str, plan: str, nivel: str):
			# print(f"[DEBUG][plan_dic_value_cia] CIA={cia}, PLAN={plan}, NIVEL={nivel}", flush=True)
			v = self._pick_month_end_value_for_cia(df_main, cia, plan, year, 12, nivel)
			# print(f"[DEBUG][plan_dic_value_cia] Value={v}", flush=True)
			return v

		def pm_next_month_cia(cia: str):
			# print(f"\n[DEBUG][pm_next_month_cia] Calculating: CIA={cia}", flush=True)
			if cur_month == 12:
				# print(f"[DEBUG][pm_next_month_cia] Current month is Dec. Returning None.", flush=True)
				return None # Regla: si es Dic, mostrar '—'
		   
			next_m = cur_month + 1
			# print(f"[DEBUG][pm_next_month_cia] Trying LAST(MTD) for PM at {year}-{next_m}...", flush=True)
			v = self._pick_month_end_value_for_cia(df_main, cia, "PM", year, next_m, "MTD")
			# print(f"[DEBUG][pm_next_month_cia] Value={v}", flush=True)
			return v

		cias = ["MLP","CEN","ANT","CMZ"]
		rows = []
		totals = {"pm_next":0.0, "o66_months":{}, "proy_dic":0.0,"ol_fy":0.0,"bg_fy":0.0}
		any_none = {k:False for k in totals.keys()}
		# Corregir any_none para el dict
		any_none["o66_months"] = False

		def add_total(key, val):
			if val is None:
				any_none[key] = True
			
			# Lógica nueva para sumar los meses de O66
			elif key == "o66_months":
				if not any_none[key]:
					for m, v in val.items():
						if v is not None: # Doble chequeo
							totals[key][m] = totals[key].get(m, 0) + v
			
			elif not any_none[key]:
					totals[key] += val

		# print("\n[DEBUG][get_year_projection_table_payload] === STARTING CIA LOOP (YEAR) ===\n", flush=True)
		for cia in cias:
			# print(f"\n[DEBUG][get_year_projection_table_payload] --- Processing CIA: {cia} ---", flush=True)

			real_hist = real_closed_until_prev_month_cia(cia)
			proy_mes  = proy_mes_map.get(cia)
			rest_o66_dict = o66_rest_of_year_cia(cia) # <--- AHORA ES UN DICT O NONE
			pm_next   = pm_next_month_cia(cia)

			# Calcular la suma del resto del año desde el dict
			rest_o66_sum = None
			if rest_o66_dict is not None:
				rest_o66_sum = sum(rest_o66_dict.values())
			
			if real_hist is None and proy_mes is None and rest_o66_sum is None:
				proy_dic = None
			else:
				# El cálculo de Proy Dic usa la SUMA
				proy_dic = (real_hist or 0.0) + (proy_mes or 0.0) + (rest_o66_sum or 0.0)

			# print(f"[DEBUG][get_year_projection_table_payload] CIA={cia}, RealHist={real_hist}, ProyMes={proy_mes}, RestO66_Dict={rest_o66_dict} -> ProyDic={proy_dic}", flush=True)

			ol_fy = plan_dic_value_cia(cia, "OUTLOOK", "YTD")
			bg_fy = plan_dic_value_cia(cia, "BUDGET", "YTD")

			d_ol = None if (proy_dic is None or ol_fy is None) else (proy_dic - ol_fy)
			d_bg = None if (proy_dic is None or bg_fy is None) else (proy_dic - bg_fy)

			rows.append({
				"cia": cia,
				"pm_next": pm_next,
				"o66_months": rest_o66_dict, # <--- ENVIAMOS EL DICT
				"proy_dic": proy_dic,
				"ol_fy": ol_fy, "d_ol": d_ol,
				"bg_fy": bg_fy, "d_bg": d_bg
			})

			add_total("pm_next", pm_next)
			add_total("o66_months", rest_o66_dict) # <--- ACUMULAMOS EL DICT
			add_total("proy_dic", proy_dic)
			add_total("ol_fy",  ol_fy)
			add_total("bg_fy",   bg_fy)

		# print("\n[DEBUG][get_year_projection_table_payload] === CIA LOOP ENDED (YEAR) ===\n", flush=True)

		def tdiff(key):
			if any_none["proy_dic"] or any_none[key]:
				return None
			return totals["proy_dic"] - totals[key]

		total_row = {
			"cia": "TOTAL",
			"pm_next":  None if any_none["pm_next"]  else totals["pm_next"],
			"o66_months": None if any_none["o66_months"] else totals["o66_months"], # <--- TOTAL DICT
			"proy_dic": None if any_none["proy_dic"] else totals["proy_dic"],
			"ol_fy": None if any_none["ol_fy"]  else totals["ol_fy"],  "d_ol": tdiff("ol_fy"),
			"bg_fy": None if any_none["bg_fy"]   else totals["bg_fy"],   "d_bg":  tdiff("bg_fy"),
		}

		# print(f"[DEBUG][get_year_projection_table_payload] Total Row: {total_row}", flush=True)
		# print(f"[DEBUG][get_year_projection_table_payload] Calculation complete. Returning payload.", flush=True)

		# Añadir meses futuros y etiquetas al payload
		future_months = list(range(cur_month + 1, 13))
		month_labels = {
			1: 'Ene', 2: 'Feb', 3: 'Mar', 4: 'Abr', 5: 'May', 6: 'Jun',
			7: 'Jul', 8: 'Ago', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dic'
		}

		return {
			"year": year,
			"month": cur_month,
			"label": "DIC",
			"rows": rows,
			"total": total_row,
			"future_months": future_months, # <--- AÑADIR
			"month_labels": month_labels  # <--- AÑADIR
		}
	@cache.memoize(timeout=300)
	def get_annual_budget_vs_real_bars_payload(self, year: int | None = None) -> dict:
		"""
		Barras mensuales TOTAL AMSA:
		  - budget (BUDGET MTD fin de mes)
		  - real/proy:
			  * meses cerrados < mes actual: REAL balanceado (MTDCB)
			  * mes actual: Proyección (real hasta ayer + pm resto)
			  * meses futuros > mes actual: OUTLOOK MTD fin de mes
		Todo aplicando reglas CEN (suma 3 KPIs) y CMZ (0.5).
		"""
		# print(f"\n[DEBUG][get_annual_budget_vs_real_bars_payload] START Year={year}\n", flush=True)

		today = date.today()
		year = year or today.year
		cur_m = today.month
		ayer = today - timedelta(days=1)

		# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Today={today}, Year={year}, cur_m={cur_m}, Ayer={ayer}", flush=True)

		repo = ProjectionsRepository()
		kpi_ids_all = sorted({k for spec in self.kpi_spec.values() for k in spec["kpis"]})

		# balance libro REAL MTDCB
		# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Loading Balance Libro (MTDCB) for {year}", flush=True)
		df_bl = repo.get_balance_libro_mtdcb(kpi_ids_all, year)
		if df_bl is None or df_bl.empty:
			# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Balance Libro empty.", flush=True)
			df_bl = pd.DataFrame(columns=["id_kpi","d","plan_reporte","nivel_reporte","valor"])
		else:
			df_bl = df_bl.copy()
			df_bl["d"] = pd.to_datetime(df_bl["d"]).dt.date
			df_bl["plan_reporte"] = df_bl["plan_reporte"].str.upper()
			df_bl["nivel_reporte"] = df_bl["nivel_reporte"].str.upper()
			df_bl = df_bl[df_bl["nivel_reporte"]=="MTDCB"]
			# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Balance Libro loaded: {len(df_bl)} rows", flush=True)

		# tabla completa day/mtd
		# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Loading main timeseries (DAY/MTD/etc) for {year}", flush=True)
		df = repo.get_timeseries_all_levels(kpi_ids_all, year)
		if df is None or df.empty:
			# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Main timeseries empty.", flush=True)
			df = pd.DataFrame(columns=["id_kpi","d","plan_reporte","nivel_reporte","valor"])
		else:
			df = df.copy()
			df["d"] = pd.to_datetime(df["d"]).dt.date
			df["plan_reporte"] = df["plan_reporte"].str.upper()
			df["nivel_reporte"] = df["nivel_reporte"].str.upper()
			# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Main timeseries loaded: {len(df)} rows", flush=True)

		def last_day_of_month(y,m):
			return date(y,m,monthrange(y,m)[1])

		def total_sum_month_end(plan: str, y: int, m: int, nivel="MTD", source="df") -> float | None:
			"""
			Suma TOTAL AMSA (MLP+CEN+ANT+CMZ) al fin de ese mes
			usando pick_month_end_value_for_cia (para balance libro o df).
			source='df' usa df (day/mtd/etc), source='bl' usa df_bl (balance libro).
			"""
			# print(f"[DEBUG][total_sum_month_end] PLAN={plan}, M={m}, NIVEL={nivel}, SOURCE={source}", flush=True)
			base = df if source=="df" else df_bl
			vals = []
			any_none = False
			for cia in ["MLP","CEN","ANT","CMZ"]:
				v = self._pick_month_end_value_for_cia(base, cia, plan, y, m, nivel)
				if v is None:
					any_none = True
				else:
					if not any_none:
						vals.append(v)
			if any_none:
				# print(f"[DEBUG][total_sum_month_end] Found None. Returning None.", flush=True)
				return None

			total = sum(vals) if vals else None
			# print(f"[DEBUG][total_sum_month_end] Total={total}", flush=True)
			return total

		def total_sum_day_range(plan: str, y: int, m: int, d_from: date, d_to: date) -> float | None:
			"""
			Suma TOTAL AMSA de DAY en rango, aplicando reglas cia.
			"""
			# print(f"[DEBUG][total_sum_day_range] PLAN={plan}, M={m}, FROM={d_from}, TO={d_to}", flush=True)
			vals = []
			any_none = False
			for cia in ["MLP","CEN","ANT","CMZ"]:
				v = self._sum_day_range_for_cia(df, cia, plan, d_from, d_to)
				if v is None:
					any_none = True
				else:
					if not any_none:
						vals.append(v)
			if any_none:
				# print(f"[DEBUG][total_sum_day_range] Found None. Returning None.", flush=True)
				return None
			if not vals:
				# print(f"[DEBUG][total_sum_day_range] No values found. Returning None.", flush=True)
				return None

			total = sum(vals)
			# print(f"[DEBUG][total_sum_day_range] Total={total}", flush=True)
			return total

		labels, budget_vals, real_vals, types = [], [], [], []

		# print(f"\n[DEBUG][get_annual_budget_vs_real_bars_payload] === STARTING MONTH LOOP (1-12) ===\n", flush=True)
		for m in range(1,13):
			# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] --- Processing Month: {m} ---", flush=True)
			labels.append(f"{date(year,m,1):%b-%y}".lower().replace('.', ''))

			# presupuesto: BUDGET MTD al fin del mes desde df (nivel MTD)
			# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] -> Budget", flush=True)
			bg = total_sum_month_end("BUDGET", year, m, nivel="MTD", source="df")
			budget_vals.append(bg if bg is not None else None)
			# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Budget Value = {bg}", flush=True)

			# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] -> Real/Proy", flush=True)
			if m < cur_m:
				# REAL balanceado histórico desde balance libro MTDCB
				# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Month {m} < {cur_m}. Using REAL MTDCB (Balance Libro).", flush=True)
				r = total_sum_month_end("REAL", year, m, nivel="MTDCB", source="bl")
				real_vals.append(r if r is not None else None)
				types.append("BAL")
				# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Real (BAL) Value = {r}", flush=True)

			elif m == cur_m:
				# Proyección mes actual
				# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Month {m} == {cur_m}. Using PROJECTION (REAL DAY + PM DAY).", flush=True)
				ld = last_day_of_month(year, m)
				cut_ayer = min(ayer, ld)
				d_from_pm = max(ayer + timedelta(days=1), date(year,m,1))

				# real 1..ayer (DAY)
				# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] -> REAL part (DAY)", flush=True)
				r1 = total_sum_day_range("REAL", year, m, date(year,m,1), cut_ayer)

				# pm hoy..fin (DAY)
				# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] -> PM part (DAY)", flush=True)
				r2 = total_sum_day_range("PM",   year, m, d_from_pm, ld)

				rr = (r1 or 0.0) + (r2 or 0.0) if (r1 is not None or r2 is not None) else None
				real_vals.append(rr)
				types.append("PROY_CUR")
				# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Real (PROY_CUR) Value = {rr} (R1={r1}, R2={r2})", flush=True)

			else:
				# futuro: OUTLOOK MTD fin de mes
				# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Month {m} > {cur_m}. Using OUTLOOK MTD (Main DF).", flush=True)
				o = total_sum_month_end("OUTLOOK", year, m, nivel="MTD", source="df")
				real_vals.append(o if o is not None else None)
				types.append("PROY_FUT")
				# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Real (PROY_FUT) Value = {o}", flush=True)

		# print(f"\n[DEBUG][get_annual_budget_vs_real_bars_payload] === MONTH LOOP ENDED ===\n", flush=True)
		# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Final Labels: {labels}", flush=True)
		# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Final Budget: {budget_vals}", flush=True)
		# print(f"[DEBUG][get_annual_budget_vs_real_bars_payload] Final Real: {real_vals}", flush=True)

		return {
			"labels": labels,
			"budget": budget_vals,
			"real": real_vals,
			"types": types,
		}
	
	# app/services/projections_service.py
# ... (otras funciones del servicio) ...
	@cache.memoize(timeout=300)
	def get_total_kpi_cards_data(self) -> dict:
		"""
		Genera los datos para las 5 KPI cards de "Indicadores Totales"
		(AMSA, MLP, CEN, ANT, CMZ) para el MTD.
		"""
		# === Bloque try...except envuelve toda la función ===
		try:
			# print(f"[DEBUG][get_total_kpi_cards_data] START", flush=True)
			cia_cards = [] # Almacenará las 4 CIAs
			
			# Usamos el df_calc que ya tiene los datos de get_table_data_new
			df = self.df_calc

			try:
				data_date = get_home_relative_date() # Esta es la fecha de los datos (ayer)
				_, num_days_in_month = monthrange(data_date.year, data_date.month)
				remaining_days_month = max(0, num_days_in_month - data_date.day)
			except Exception as e:
				# print(f"[ERROR][get_total_kpi_cards_data] No se pudo calcular remaining_days_month: {e}", flush=True)
				remaining_days_month = 0

			if df.empty:
				# print(f"[DEBUG][get_total_kpi_cards_data] df_calc is empty. Returning no cards.", flush=True)
				return {"kpi_data": {"data": [], "last_update": ""}, "error": "df_calc está vacío."}

			required_cols = [
				"mtd_real", "mtd_pm", "mtd_budget_mensual", "mtd_ol66",
				"mtd_budget" # <-- Aseguramos que mtd_budget exista
			]
			if not all(col in df.columns for col in required_cols):
				# print(f"[DEBUG][get_total_kpi_cards_data] Faltan columnas en df_calc. Requeridas: {required_cols}", flush=True)
				# print(f"[DEBUG] Columnas existentes: {list(df.columns)}", flush=True)
				return {"kpi_data": {"data": [], "last_update": ""}, "error": "Faltan columnas MTD en df_calc."}

			# 1. Calcular las 4 CIAs base
			for cia in ["MLP", "CEN", "ANT", "CMZ"]:
				# print(f"[DEBUG][get_total_kpi_cards_data] Processing CIA: {cia}", flush=True)
				
				vals = self._sum_for_cia_from_calcdf(
					df, cia,
					col_budget="mtd_budget", # <--- MODIFICADO: Pedimos mtd_budget
					col_ol66="mtd_ol66",
					col_pm="mtd_pm",
					col_real="mtd_real",
					col_mtd_budget_mensual="mtd_budget_mensual",
					col_ytd_budget_anual=None # No lo usamos
				)
				
				# print(f"[DEBUG][get_total_kpi_cards_data] Vals for {cia}: {vals}", flush=True)

				real_v = vals.get("real")
				pm_v   = vals.get("pm")
				budget_v = vals.get("ppto") # <--- NUEVO: Obtenemos el valor de col_budget ("ppto")
				target_v = vals.get("mtd_budget_mensual")
				ol66_v = vals.get("ol66")
				
				mtd_pace_to_complete = 0
				if remaining_days_month > 0 and target_v is not None and real_v is not None:
					mtd_needed = target_v - real_v
					mtd_pace_to_complete = max(0, mtd_needed / remaining_days_month)

				cia_cards.append({
					'cia': cia,
					'title': f"Total {cia} (t)",
					'value': real_v,
					'previous_value': budget_v, # <--- MODIFICADO: Usamos budget_v (de mtd_budget)
					'target': target_v,
					'budget_line_value': budget_v, # Mantenemos PM para la línea secundaria
					'o66_value': ol66_v,
					'pace_to_complete': mtd_pace_to_complete,
					'unit': '(t)',
					'plan_label': 'Budget',
					'unit_calc': 'tpd', 
					'color': 'primary',
					'thousands_separator': True,
					'decimals': 0,
					'card_type': 'monthly',
					'id': f"total_{cia.lower()}",
					'waterfall': None
				})

			# 2. Calcular la card AMSA sumando las otras 4
			
			# Helper para sumar Nones de forma segura
			def safe_sum(key):
				total = 0
				for card in cia_cards:
					val = card.get(key)
					if val is None:
						# Si falta un solo dato de una CIA, el total de AMSA es None
						return None 
					total += val
				return total

			amsa_card = {
				'cia': "AMSA",
				'title': "Producción AMSA (t)", # Título como en la imagen del Home
				'value': safe_sum('value'),
				'previous_value': safe_sum('previous_value'), # Suma de 'Budget' (antes 'Plan')
				'target': safe_sum('target'), # Suma de 'Budget Mensual'
				'budget_line_value': safe_sum('budget_line_value'), # Suma de 'PM'
				'o66_value': safe_sum('o66_value'), # Suma de 'O6+6'
				'pace_to_complete': safe_sum('pace_to_complete'),
				'unit': '(t)',
				'plan_label': 'Budget',
				'unit_calc': 'tpd', 
				'color': 'primary',
				'thousands_separator': True,
				'decimals': 0,
				'card_type': 'monthly',
				'id': "total_amsa",
				'waterfall': None # AMSA total no tiene waterfall aquí
			}

			# 3. Combinar (AMSA primero)
			all_cards = [amsa_card] + cia_cards

			# Simular la estructura de dashboard_service.get_cards_data
			try:
				home_repo = HomeRepository()
				last_update = home_repo.get_last_update_date()
			except Exception as e:
				print(f"[ERROR][get_total_kpi_cards_data] No se pudo obtener last_update: {e}", flush=True)
				last_update = ""
			
			result = {
				"kpi_data": {
					'data': all_cards, # Usar 'all_cards'
					'last_update': last_update or ""
				},
				"error": None
			}
			return result

		except Exception as e:
			# Imprimir el traceback completo para debugging
			# print(f"[ERROR][get_total_kpi_cards_data] Error general: {e}\n{traceback.format_exc()}", flush=True)
			return {"kpi_data": {"data": [], "last_update": ""}, "error": str(e)}
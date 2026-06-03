# app/services/waterfall_service.py

from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import logging
import json

logger = logging.getLogger(__name__)

class WaterfallService:
    def __init__(self, df: pd.DataFrame, kpi_resolver: Optional[Dict[str, List[str]]] = None):
        self.df = df
        self.data_map = {row['id_kpi']: row for _, row in df.iterrows()}
        self.kpi_resolver = kpi_resolver or {}

    def calculate_waterfall(self, config: Dict[str, Any], period: str = "mtd") -> Dict[str, List]:
        wf_type = config.get("function", "additive") 
        
        # print(f"\n[WF-DEBUG] Calculando Waterfall Tipo: {wf_type} | Periodo: {period}")

        if wf_type == "driver_based":
            return self._calculate_driver_based_waterfall(config, period)
        elif wf_type == "driver_with_inventory_sum": 
            return self._calculate_driver_with_inventory_waterfall(config, period)
        else:
            return self._calculate_additive_waterfall(config, period)

    # ==============================================================================
    # HELPER DE VALIDACIÓN (REGLA: RELLENAR CEROS)
    # ==============================================================================
    def _get_validated_values(self, kpi_id: str, pm_col: str, real_col: str, period: str) -> Tuple[float, float]:
        """
        Obtiene el par (Plan, Real) y aplica la validación:
        1. Si PM = 0 y Real != 0 -> PM = Real
        2. Si Real = 0 y PM != 0 -> Real = PM
        """
        # Nota: _get_value ya devuelve el dato dividido por 2 si corresponde
        pm_val = self._get_value(kpi_id, pm_col, period)
        real_val = self._get_value(kpi_id, real_col, period)

        # print(f"   [WF-DEBUG-VAL] Pre-check {kpi_id}: PM={pm_val} | Real={real_val}")

        # Validación: Rellenar huecos si uno es 0 y el otro tiene datos
        if pm_val == 0 and real_val != 0:
            print(f"   [WF-DEBUG-PATCH] {kpi_id}: PM era 0, usando Real ({real_val})")
            pm_val = real_val
        elif real_val == 0 and pm_val != 0:
            print(f"   [WF-DEBUG-PATCH] {kpi_id}: Real era 0, usando PM ({pm_val})")
            real_val = pm_val

        return pm_val, real_val

    # ==============================================================================
    # CORE: OBTENCIÓN DE VALOR (CON REGLA / 2.0)
    # ==============================================================================
    def _get_value(self, kpi_id: str, col: str, period: str, _depth: int = 0) -> float:
        """
        Obtiene el valor del KPI. 
        AQUÍ APLICAMOS LA REGLA DEL / 2.0 GLOBALMENTE.
        """
        value = 0.0
        row = self.data_map.get(kpi_id)
        
        if row is not None:
            value = self._safe_value(row.get(col, 0))
        else:
            # KPI Virtual (Recursivo)
            children = self.kpi_resolver.get(kpi_id)
            if children:
                for child in children:
                    value += self._get_value(child, col, period, _depth=_depth + 1)
        
        # --- REGLA GLOBAL CMZ ---
        # Al ponerlo aquí, afecta a Aditivo, Driver Based y Mixto por igual.
        target_kpis_to_halve = [
            "PRODUCCION_COBRE_TOTAL_PRODUCCION", "ERA_EXTRACCION_TOTAL_CMZ"
        ]

        if kpi_id in target_kpis_to_halve:
            old_val = value
            value /= 2.0
            print(f"   [WF-DEBUG-RULE] {kpi_id} ({col}): {old_val} / 2.0 = {value}")

        return value

    # ==============================================================================
    # LÓGICA ADITIVA (Suma simple)
    # ==============================================================================
    def _calculate_additive_waterfall(self, config: Dict[str, Any], period: str) -> Dict[str, List]:
        if period == "mtd_budget":
            pm_col = "mtd_budget"  # Columna explícita de budget mensual
            real_col = "mtd_real"
            start_label = "BG"
        elif period == "mtd" or period == "mtd_pm":
            pm_col = "mtd_pm"
            real_col = "mtd_real"
            start_label = "PM"
        elif period == "ytd" or period == "ytd_budget":
            pm_col = "ytd_budget"
            real_col = "ytd_real"
            start_label = "BG"
        else:
            raise ValueError(f"Período inválido: {period}")

        pm_total = 0.0
        delta_labels = list(config["pm_kpis"].keys())
        
        # 1. Calcular TOTAL PLAN
        for component_label in delta_labels:
            kpis = config["pm_kpis"].get(component_label, [])
            for kpi in kpis:
                # Usar validación (la división ya viene hecha en _get_value)
                v_pm, _ = self._get_validated_values(kpi, pm_col, real_col, period)
                pm_total += v_pm

        # 2. Calcular DESVIACIONES
        deviations = []
        for component_label in delta_labels:
            kpis = config["pm_kpis"].get(component_label, [])
            if not kpis:
                deviations.append(0.0)
                continue

            pm_sum = 0.0
            real_sum = 0.0

            for k in kpis:
                raw_pm, raw_real = self._get_validated_values(k, pm_col, real_col, period)
                pm_sum += raw_pm
                real_sum += raw_real

            deviations.append(real_sum - pm_sum)

        real_total = pm_total + sum(deviations)
        
        labels = [start_label] + delta_labels + ["REAL"]
        values = [pm_total] + deviations + [real_total]
        
        colors = ["#00778b"]
        for dev in deviations:
            colors.append("#22C55E" if dev >= 0 else "#EF4444")
        colors.append("#FFC000")

        return {"labels": labels, "values": values, "colors": colors}

    # ==============================================================================
    # LÓGICA DRIVER BASED (Multiplicación / Variaciones)
    # ==============================================================================
    def _calculate_driver_based_waterfall(self, config: Dict[str, Any], period: str) -> Dict[str, List]:
        
        if period == "mtd_budget":
            bg_col = "mtd_budget"
            real_col = "mtd_real"
            start_label = "BG"
        elif period == "mtd" or period == "mtd_pm":
            bg_col = "mtd_pm"
            real_col = "mtd_real"
            start_label = "PM"
        else: # ytd
            bg_col = "ytd_budget"
            real_col = "ytd_real"
            start_label = "BG"
        
        params = config.get("params", {})
        if not params:
            return {"labels": [], "values": [], "colors": []}

        param_defs = []
        for label, val_list in params.items():
            if isinstance(val_list, list) and len(val_list) >= 2:
                param_defs.append((label, val_list[0], float(val_list[1])))
            else:
                kpi_id = val_list[0] if isinstance(val_list, list) else val_list
                param_defs.append((label, kpi_id, 1.0))

        values_bg = []
        values_real = []

        print("[WF-DEBUG] --- OBTENIENDO VALORES (DRIVER BASED) ---")
        for label, kpi_id, factor in param_defs:
            v_bg, v_real = self._get_validated_values(kpi_id, bg_col, real_col, period)
            
            print(f"   KPI: {label} ({kpi_id}) | Plan: {v_bg:.4f} | Real: {v_real:.4f}")

            values_bg.append(v_bg)
            values_real.append(v_real)

        def compute_product(raw_values_list):
            result = 1.0
            for idx, val in enumerate(raw_values_list):
                factor = param_defs[idx][2]
                result *= (val * factor)
            return result

        base_val = compute_product(values_bg)
        print(f"[WF-DEBUG] Base Calculada: {base_val:.4f}")
        
        waterfall_values = [base_val]     
        waterfall_labels = [start_label]         
        waterfall_colors = ["#00778b"]    

        current_raw_values = values_bg[:]
        prev_val = base_val 

        for i, (label, _, _) in enumerate(param_defs):
            current_raw_values[i] = values_real[i] 
            
            new_val_math = compute_product(current_raw_values)
            delta = new_val_math - prev_val
            
            waterfall_values.append(delta)
            waterfall_labels.append(label)
            waterfall_colors.append("#22C55E" if delta >= 0 else "#EF4444")
            
            prev_val = new_val_math

        real_total = prev_val
        
        waterfall_values.append(real_total)
        waterfall_labels.append("REAL")
        waterfall_colors.append("#FFC000")

        return {
            "labels": waterfall_labels,
            "values": waterfall_values,
            "colors": waterfall_colors
        }
    
    # ==============================================================================
    # LÓGICA DRIVER WITH INVENTORY (Mixto)
    # ==============================================================================
    def _calculate_driver_with_inventory_waterfall(self, config: Dict[str, Any], period: str) -> Dict[str, List]:
        
        print(f"\n[WF-DEBUG] --- INICIO CÁLCULO MIXTO ({period}) ---")
        
        if period == "mtd_budget":
            bg_col = "mtd_budget"
            real_col = "mtd_real"
            start_label = "BG"
        elif period == "mtd" or period == "mtd_pm":
            bg_col = "mtd_pm"
            real_col = "mtd_real"
            start_label = "PM"
        else: # ytd
            bg_col = "ytd_budget"
            real_col = "ytd_real"
            start_label = "BG"

        params = config.get("params", {})
        if not params:
            return {"labels": [], "values": [], "colors": []}

        param_defs = []
        for label, val_list in params.items():
            if isinstance(val_list, list) and len(val_list) >= 2:
                param_defs.append((label, val_list[0], float(val_list[1])))
            else:
                kpi_id = val_list[0] if isinstance(val_list, list) else val_list
                param_defs.append((label, kpi_id, 1.0))

        if not param_defs:
             return {"labels": [], "values": [], "colors": []}

        multipliers_defs = param_defs[:-1]  
        adder_def = param_defs[-1]          

        # 3. Obtener valores VALIDADOS
        mult_vals_bg = []
        mult_vals_real = []

        print("[WF-DEBUG] --- VALORES MIXTOS ---")
        
        for label, kpi_id, factor in multipliers_defs:
            v_bg, v_real = self._get_validated_values(kpi_id, bg_col, real_col, period)
            print(f"   Mult '{label}': Plan={v_bg:.4f}, Real={v_real:.4f}")
            mult_vals_bg.append(v_bg)
            mult_vals_real.append(v_real)

        adder_bg, adder_real = self._get_validated_values(adder_def[1], bg_col, real_col, period)
        print(f"   Sumador '{adder_def[0]}': Plan={adder_bg:.4f}, Real={adder_real:.4f}")

        def compute_mixed_value(mult_values, adder_val):
            product = 1.0
            for idx, val in enumerate(mult_values):
                factor = multipliers_defs[idx][2]
                product *= (val * factor)
            adder_part = adder_val * adder_def[2]
            return product + adder_part

        # 4. Cálculo Base
        base_val = compute_mixed_value(mult_vals_bg, adder_bg)
        
        waterfall_values = [base_val]     
        waterfall_labels = [start_label]         
        waterfall_colors = ["#00778b"]    

        current_mults = mult_vals_bg[:]
        current_adder = adder_bg
        prev_val = base_val

        # A. Variaciones de Multiplicadores
        for i, (label, _, _) in enumerate(multipliers_defs):
            current_mults[i] = mult_vals_real[i]
            
            new_val = compute_mixed_value(current_mults, current_adder)
            delta = new_val - prev_val
            
            waterfall_values.append(delta)
            waterfall_labels.append(label)
            waterfall_colors.append("#22C55E" if delta >= 0 else "#EF4444")
            
            prev_val = new_val

        # B. Variación del Sumador (Inventario)
        label_inv, _, _ = adder_def
        current_adder = adder_real 
        
        new_val = compute_mixed_value(current_mults, current_adder)
        delta = new_val - prev_val
        
        print(f"   [Paso Final] Var Sumador '{label_inv}': Delta={delta:.4f}")
        
        waterfall_values.append(delta)
        waterfall_labels.append(label_inv)
        waterfall_colors.append("#22C55E" if delta >= 0 else "#EF4444")
        
        prev_val = new_val

        # 6. Cierre
        real_total = prev_val
        waterfall_values.append(real_total)
        waterfall_labels.append("REAL")
        waterfall_colors.append("#FFC000")

        result = {
            "labels": waterfall_labels, 
            "values": waterfall_values, 
            "colors": waterfall_colors
        }
        
        return result

    # ---------- Helpers ----------

    def _is_virtual(self, kpi_id: str) -> bool:
        return kpi_id not in self.data_map and kpi_id in self.kpi_resolver

    def _safe_value(self, val) -> float:
        if val is None or pd.isna(val):
            return 0.0
        try:
            return float(val)
        except Exception:
            return 0.0
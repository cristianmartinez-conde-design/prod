# app/services/data_override_service.py
import logging
from typing import Dict, List, Any
from datetime import datetime
from flask import current_app
from azure.cosmos import exceptions

# ---------- Utilidades de columnas ----------
EDITABLE_BASE_SET = {"PM", "R", "BG", "F3+9", "O6+6"}

def normalize_header(h: str) -> str:
    if not h:
        return ""
    # Elimina prefijos de bloque (DAY/WTD/MTD/YTD) si vienen en headers como "MTD PM", etc.
    h = h.strip()
    for pre in ("DAY", "WTD", "MTD", "YTD"):
        if h.startswith(pre):
            return h[len(pre):].strip()
    return h

def is_derived(h: str) -> bool:
    hh = normalize_header(h).upper()
    # No editables por definición:
    # R/PM, R-PM, R/BG, R-BG, R+PM (si existiera), "Ind", "Indicador" y vacíos
    if hh in ("", "IND", "INDICADOR"):
        return True
    if ("R/PM" in hh) or ("R-PM" in hh) or ("R/BG" in hh) or ("R-BG" in hh) or ("R+PM" in hh):
        return True
    return False

def is_editable(h: str) -> bool:
    if is_derived(h):
        return False
    base = normalize_header(h).upper()
    return base in EDITABLE_BASE_SET

# ---------- Servicio ----------
class DataOverrideService:
    """
    Guarda y aplica 'pisados' de datos en CosmosDB (container: data_overrides).
    Reglas:
      - Solo columnas base (PM, R, BG, F3+9, O6+6) son editables/almacenables.
      - Columnas derivadas (R/PM, R-PM, R/BG, R-BG, 'Ind', 'Indicador', '') NO se guardan.
    """
    def __init__(self):
        # Importante: el logger de la app está en WARNING por defecto; para ver DEBUG:
        # current_app.logger.setLevel(logging.DEBUG)
        db_name = current_app.config["DATABASE_NAME"]
        self._db = current_app.cosmos_client.get_database_client(db_name)
        self._container = self._db.get_container_client("data_overrides")
        current_app.logger.debug("[DataOverrideService.__init__] Conectado a data_overrides")

    @staticmethod
    def _make_id(scope: str, indicator_id: str, column: str, date_key: str) -> str:
        return f"{scope}::{indicator_id}::{column}::{date_key}"

    def upsert_overrides(self, overrides: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        overrides esperado:
           [{scope, indicator_id, column, value, date_key}, ...]
        Filtra y solo guarda columnas base editables.
        """
        count_in = len(overrides)
        count_saved = 0
        current_app.logger.debug(f"[DataOverrideService.upsert_overrides] Entrantes={count_in}")

        for ov in overrides:
            col = ov.get("column", "")
            if not is_editable(col):
                current_app.logger.debug(f"[DataOverrideService.upsert_overrides] DESCARTADO no editable: {col}")
                continue

            try:
                ov_id = self._make_id(ov["scope"], ov["indicator_id"], col, ov["date_key"])
                item = {
                    "id": ov_id,  # PK = /id
                    "scope": ov["scope"],
                    "indicator_id": ov["indicator_id"],
                    "column": col,
                    "value": ov.get("value"),
                    "date_key": ov["date_key"],
                    "updated_at": datetime.utcnow().isoformat()
                }
                current_app.logger.debug(f"[DataOverrideService.upsert_overrides] UPSERT {item}")
                self._container.upsert_item(item)
                count_saved += 1
            except Exception as e:
                current_app.logger.exception(f"[DataOverrideService.upsert_overrides] Error upsert: {e}")

        return {"ok": True, "received": count_in, "saved": count_saved}

    def fetch_overrides(self, scope: str, date_key: str) -> List[Dict[str, Any]]:
        q = """
        SELECT c.id, c.scope, c.indicator_id, c.column, c.value, c.date_key, c.updated_at
        FROM c
        WHERE c.scope = @scope AND c.date_key = @date_key
        """
        params = [{"name": "@scope", "value": scope}, {"name": "@date_key", "value": date_key}]
        current_app.logger.debug(f"[DataOverrideService.fetch_overrides] scope={scope} date_key={date_key}")
        items = list(self._container.query_items(query=q, parameters=params, enable_cross_partition_query=True))
        current_app.logger.debug(f"[DataOverrideService.fetch_overrides] encontrados={len(items)}")
        return items

    def apply_overrides_to_table(self, table_data: Dict[str, Any], scope: str, date_key: str, headers: List[str]) -> Dict[str, Any]:
        """
        Aplica pisados SOLO a columnas base (no derivadas) en table_data['data'].
        Cada fila: [indicator_id, unidad, <valores...>, ytd_budget_anual, mtd_budget_mensual]
        """
        try:
            rows = table_data.get("data", [])
            if not rows:
                current_app.logger.debug("[apply_overrides_to_table] Sin filas.")
                return table_data

            overrides = self.fetch_overrides(scope, date_key)
            ov_map = {(ov["indicator_id"], ov["column"]): ov["value"] for ov in overrides}
            current_app.logger.debug(f"[apply_overrides_to_table] ov_map={len(ov_map)}")

            # Solo columnas base editables
            base_editable_columns = [h for h in headers if is_editable(h)]

            for row in rows:
                indicator_id = row[0]
                data_cells = row[2:-2]  # mantiene tu patrón de indices para celdas de datos
                for idx, col in enumerate(headers):
                    if col in base_editable_columns:
                        key = (indicator_id, col)
                        if key in ov_map:
                            new_val = ov_map[key]
                            current_app.logger.debug(f"[apply_overrides_to_table] {indicator_id}:{col} <- {new_val}")
                            try:
                                data_cells[idx] = float(new_val)
                            except Exception:
                                data_cells[idx] = new_val
                row[2:-2] = data_cells

            return table_data
        except Exception as e:
            current_app.logger.exception(f"[apply_overrides_to_table] Error: {e}")
            return table_data

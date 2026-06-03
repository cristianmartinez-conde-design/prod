# app/services/user_dashboard_config_service.py
import json
from typing import List, Dict, Any, Tuple
from ..models.user_dashboard_config import UserKPIConfig
from ..utils.cosmos_helpers import get_user_container
from flask import current_app
import logging
from datetime import datetime

class UserDashboardConfigService:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._last_error = None  # ← guardamos el último error para exponerlo si hace falta

    def get_user_kpis(self, user_id: str) -> List[UserKPIConfig]:
        try:
            container = get_user_container()
            query = "SELECT * FROM c WHERE c.user_id = @user_id AND c.config_type = 'dashboard_kpis'"
            parameters = [{"name": "@user_id", "value": user_id}]
            items = list(container.query_items(query=query, parameters=parameters, enable_cross_partition_query=True))
            if items:
                config_doc = items[0]
                kpis_data = config_doc.get('kpis', [])
                return [UserKPIConfig.from_dict(kpi_data) for kpi_data in kpis_data]
            else:
                return []
        except Exception as e:
            self._last_error = f"get_user_kpis: {e}"
            self.logger.error(self._last_error, exc_info=True)
            return []

    # === helpers para PK ===
    def _read_pk_path(self, container) -> str:
        try:
            props = container.read()
            paths = (props or {}).get('partitionKey', {}).get('paths') or []
            return paths[0] if paths else None
        except Exception as e:
            self.logger.warning(f"No pude leer partitionKey del contenedor: {e}")
            return None

    def _ensure_pk_on_doc(self, doc: dict, pk_path: str, pk_value: Any):
        """
        Si la PK no es /user_id, setea el valor en el path que sea.
        Soporta paths anidados tipo /tenant/info/id.
        """
        if not pk_path:
            return
        keys = pk_path.lstrip('/').split('/')
        ref = doc
        for k in keys[:-1]:
            if k not in ref or not isinstance(ref[k], dict):
                ref[k] = {}
            ref = ref[k]
        ref[keys[-1]] = pk_value

    def save_user_kpis(self, user_id: str, kpis: List[UserKPIConfig]) -> Tuple[bool, str]:
        """
        Guarda la configuración (upsert) y devuelve (ok, error_msg).
        """
        try:
            container = get_user_container()
            pk_path = self._read_pk_path(container)
            self.logger.info(f"[UserDashboardConfig] PK path del contenedor: {pk_path}")

            # 1) Cargar doc existente
            query = "SELECT * FROM c WHERE c.user_id = @user_id AND c.config_type = 'dashboard_kpis'"
            parameters = [{"name": "@user_id", "value": user_id}]
            items = list(container.query_items(query=query, parameters=parameters, enable_cross_partition_query=True))

            doc_id = f"dashboard_config_{user_id}"
            base_doc = {
                'id': doc_id,
                'user_id': user_id,
                'config_type': 'dashboard_kpis',
                'kpis': [kpi.to_dict() for kpi in kpis],
                'updated_at': datetime.utcnow().isoformat()
            }

            if items:
                existing = items[0]
                base_doc['id'] = existing.get('id', doc_id)
                base_doc['created_at'] = existing.get('created_at') or datetime.utcnow().isoformat()
            else:
                base_doc['created_at'] = datetime.utcnow().isoformat()

            # 2) Asegurar PK
            self._ensure_pk_on_doc(base_doc, pk_path, user_id)

            # 3) Log de depuración
            self.logger.info(f"[UserDashboardConfig] upsert doc id={base_doc.get('id')} user_id={user_id} pk_path={pk_path}")
            self.logger.debug(f"[UserDashboardConfig] payload: {json.dumps(base_doc)[:800]}...")

            # 4) Upsert
            container.upsert_item(base_doc)
            return True, ""

        except Exception as e:
            self._last_error = f"save_user_kpis: {e}"
            self.logger.error(self._last_error, exc_info=True)
            return False, str(e)

    def get_all_available_kpis(self, dashboard_service) -> List[Dict[str, Any]]:
        try:
            table_result = dashboard_service.get_table_data_new()
            if table_result.get("error"):
                self._last_error = f"get_all_available_kpis: table error {table_result['error']}"
                self.logger.error(self._last_error)
                return []
            table_formats = table_result["data"]["table_formats"]
            kpi_cards_config = table_formats.get("kpi_cards", {})
            indicators_config = table_formats.get("indicators", {})

            available_kpis = []
            for kpi_id, config in kpi_cards_config.items():
                indicator_info = indicators_config.get(kpi_id, {})
                available_kpis.append({
                    'id': kpi_id,
                    'name': config.get('title_override', indicator_info.get('visual_name', kpi_id)),
                    'cia': config.get('cia', 'AMSA'),
                    'category': indicator_info.get('category', 'General')
                })
            return available_kpis
        except Exception as e:
            self._last_error = f"get_all_available_kpis: {e}"
            self.logger.error(self._last_error, exc_info=True)
            return []

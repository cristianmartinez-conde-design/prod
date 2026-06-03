import os
import logging
from datetime import datetime


class BlobStorageService:
    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # Cargar variables de entorno
        self.blob_account_url = os.getenv("BLOB_ACCOUNT_URL", "https://amsdevdataplatformadl.blob.core.windows.net")
        if self.blob_account_url.startswith('"') and self.blob_account_url.endswith('"'):
            self.blob_account_url = self.blob_account_url[1:-1]

        self.blob_container_sharepoint = os.getenv("BLOB_CONTAINER_SHAREPOINT", "sharepoint")
        if self.blob_container_sharepoint.startswith('"') and self.blob_container_sharepoint.endswith('"'):
            self.blob_container_sharepoint = self.blob_container_sharepoint[1:-1]

        self.sas_token = os.getenv("BLOB_SHAREPOINT_SAS_TOKEN", "")
        if self.sas_token.startswith('"') and self.sas_token.endswith('"'):
            self.sas_token = self.sas_token[1:-1]

        self.trigger_base_path = os.getenv("BLOB_TRIGGER_BASE_PATH", "DataEntry/CEN/ERA")
        if self.trigger_base_path.startswith('"') and self.trigger_base_path.endswith('"'):
            self.trigger_base_path = self.trigger_base_path[1:-1]

        # Validación
        if not self.sas_token:
            self.logger.warning("⚠️ BLOB_SHAREPOINT_SAS_TOKEN no está configurado")

    def _blob_upload_via_sdk(self, container, path, filename, data, content_type):
        from azure.storage.blob import BlobClient

        blob_url = f"{self.blob_account_url}/{container}/{path}/{filename}{self.sas_token}"
        self.logger.debug(f"Subiendo vía SDK: {blob_url[:100]}...")

        blob_client = BlobClient.from_blob_url(blob_url)
        blob_client.upload_blob(data, overwrite=True, blob_type="BlockBlob")

        return {
            "url": blob_client.url.split('?')[0],
            "etag": blob_client.get_blob_properties().etag
        }

    def _blob_put_block_bytes(self, container, path, filename, data, content_type):
        import requests

        blob_url = f"{self.blob_account_url}/{container}/{path}/{filename}{self.sas_token}"

        headers = {
            "x-ms-blob-type": "BlockBlob",
            "Content-Type": content_type,
            "Content-Length": str(len(data))
        }

        self.logger.debug(f"Subiendo vía HTTP: {blob_url[:100]}...")

        response = requests.put(blob_url, data=data, headers=headers)

        if response.status_code not in (200, 201):
            raise Exception(f"Error HTTP {response.status_code}: {response.text}")

        return {
            "url": blob_url.split('?')[0],
            "etag": response.headers.get("ETag", "")
        }

    def crear_txt_vacio_en_blob(self, *, reporte_tipo: str) -> dict:
        if not reporte_tipo:
            raise RuntimeError("reporte_tipo vacío en crear_txt_vacio_en_blob().")

        if not self.sas_token:
            raise RuntimeError("SAS Token no configurado en BLOB_SHAREPOINT_SAS_TOKEN")

        # Definir paths según tipo de reporte
        paths_por_reporte = {
            "gerente_general": f"{self.trigger_base_path}/reporte_gerente_general/trigger_carga_manual_de_datos/",
            "gerencia_mina": f"{self.trigger_base_path}/reporte_gerencia_mina/trigger_carga_manual_datos/"
        }

        if reporte_tipo not in paths_por_reporte:
            raise ValueError(
                f"Tipo de reporte no válido: {reporte_tipo}. "
                f"Opciones: {', '.join(paths_por_reporte.keys())}"
            )

        # Generar nombre de archivo
        now = datetime.now()
        timestamp = now.strftime("%Y_%m_%d_%H%M%S")
        filename = f"{reporte_tipo}_{timestamp}.txt"

        container = self.blob_container_sharepoint
        path = paths_por_reporte[reporte_tipo].strip('/')
        data_bytes = b""
        content_type = "text/plain"

        self.logger.info(f"📝 Creando archivo trigger: {container}/{path}/{filename}")

        try:
            # Intentar con SDK primero
            try:
                up = self._blob_upload_via_sdk(
                    container=container,
                    path=path,
                    filename=filename,
                    data=data_bytes,
                    content_type=content_type
                )
                self.logger.info(f"✅ Archivo creado vía SDK")

            except ImportError:
                self.logger.debug("SDK no disponible, usando método HTTP")
                up = self._blob_put_block_bytes(
                    container=container,
                    path=path,
                    filename=filename,
                    data=data_bytes,
                    content_type=content_type
                )
                self.logger.info(f"✅ Archivo creado vía HTTP")

            except Exception as e_sdk:
                self.logger.warning(f"SDK falló: {e_sdk}. Intentando fallback HTTP...")
                try:
                    up = self._blob_put_block_bytes(
                        container=container,
                        path=path,
                        filename=filename,
                        data=data_bytes,
                        content_type=content_type
                    )
                    self.logger.info(f"✅ Archivo creado vía HTTP (fallback)")
                except Exception as e_http:
                    raise RuntimeError(
                        f"Error creando archivo. SDK: {str(e_sdk)} | HTTP: {str(e_http)}"
                    ) from e_http

        except Exception as e:
            self.logger.error(f"❌ Error creando archivo {filename}: {str(e)}")
            raise

        print(f"🔗 URL con SAS: {self.blob_account_url}/{container}/{path}/{filename}{self.sas_token}")

        return {
            "accountUrl": self.blob_account_url,
            "container": container,
            "path": f"{path}/{filename}".strip("/"),
            "filename": filename,
            "timestamp": timestamp,
            "url": up.get("url"),
            "etag": up.get("etag", ""),
            "reporte_tipo": reporte_tipo
        }
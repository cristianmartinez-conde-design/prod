import pandas as pd
from databricks import sql
from threading import Lock, Timer
from dotenv import load_dotenv
import os
import time
from functools import wraps
from databricks.sql.exc import RequestError, Error
from datetime import datetime, timedelta

load_dotenv()

def retry_connection(max_attempts=5, delay=2):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_attempts):
                try:
                    if attempt > 0:
                        time.sleep(delay * (2 ** (attempt - 1)))  # Backoff exponencial
                        # Forzar reconexión en reintentos
                        if hasattr(args[0], 'ensure_connection'):
                            args[0].ensure_connection()
                    
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    error_code = getattr(e, 'error_code', None)
                    # Lista expandida de códigos de error para reintentar
                    retry_codes = [429, 503, 'TEMPORARILY_UNAVAILABLE', 'CONNECTION_ERROR']
                    
                    if str(error_code) not in map(str, retry_codes) and attempt == max_attempts - 1:
                        raise
                    
                    print(f"Reintento {attempt + 1}/{max_attempts} después de error: {str(e)}")
                    continue
            raise last_exception
        return wrapper
    return decorator

class DbConnection:
    _instance = None
    _lock = Lock()
    _last_connection_time = None
    _connection_timeout = timedelta(hours=1)  # Reconectar después de 1 hora de inactividad

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(DbConnection, cls).__new__(cls)
                    cls._instance.connection = None
                    cls._instance._last_connection_time = None
                    cls._instance.connect()
                    cls._instance.start_health_check()  # Iniciar health check
        return cls._instance

    def connect(self):
        """Establece la conexión con Databricks."""
        try:
            server_hostname = os.getenv("DATABRICKS_HOSTNAME")
            http_path = f'/sql/1.0/warehouses/{os.getenv("DATABRICKS_HTTP_PATH")}'
            access_token = os.getenv("DATABRICKS_ACCESS_TOKEN")

            self.connection = sql.connect(
                server_hostname=server_hostname, 
                http_path=http_path, 
                access_token=access_token,
                connect_timeout=300  # 5 minutos de timeout
            )
            self._last_connection_time = datetime.now()
        except Exception as e:
            print(f"Error al conectar con Databricks: {e}")
            raise

    def should_reconnect(self):
        """Verifica si es necesario reconectar basado en el tiempo transcurrido."""
        if not self._last_connection_time:
            return True
        return datetime.now() - self._last_connection_time > self._connection_timeout

    def ensure_connection(self):
        """Asegura que la conexión está activa y actualizada."""
        with self._lock:
            try:
                if not self.connection or self.should_reconnect():
                    self.reconnect()
                # Verificar conexión con una query simple
                cursor = self.connection.cursor()
                cursor.execute("SELECT 1")
                cursor.close()
            except Exception:
                self.reconnect()

    def reconnect(self):
        """Cierra la conexión existente y establece una nueva."""
        try:
            if self.connection:
                self.connection.close()
        except Exception:
            pass
        finally:
            self.connect()

    @retry_connection(max_attempts=5, delay=2)  # Aumentamos intentos y delay
    def get_cursor(self):
        """Proporciona un cursor para ejecutar queries con reintentos."""
        self.ensure_connection()
        return self.connection.cursor()

    def close_connection(self):
        """Cierra la conexión con la base de datos."""
        if self.connection:
            try:
                self.connection.close()
            except Exception:
                pass
            finally:
                DbConnection._instance = None

    def start_health_check(self):
        """Inicia un health check periódico de la conexión."""
        def check_connection():
            try:
                self.ensure_connection()
                # Programar siguiente check
                Timer(300, check_connection).start()  # Cada 5 minutos
            except Exception as e:
                print(f"Error en health check: {e}")
                # Reintentar en caso de error
                Timer(60, check_connection).start()  # Reintentar en 1 minuto si falla
        
        # Iniciar primer check
        Timer(300, check_connection).start()

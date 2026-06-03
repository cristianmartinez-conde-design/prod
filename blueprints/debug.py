from flask import Blueprint, render_template, Response, current_app, request
import logging
import os
import time
from datetime import datetime
from threading import Thread, Lock
import queue

debug_bp = Blueprint('debug', __name__)

# Cola global para los logs
log_queue = queue.Queue()
log_lock = Lock()  # Agregar un lock para sincronización

class SafeQueueHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lock = Lock()
    
    def emit(self, record):
        with self.lock:
            try:
                log_queue.put(self.format(record))
            except Exception:
                self.handleError(record)

@debug_bp.route('/debug-console')
def debug_console():
    # Verificar si es una solicitud AJAX
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    # Configurar el handler de cola si no existe
    app_logger = logging.getLogger('flask.app')
    
    # Verificar si ya existe un QueueHandler
    has_queue_handler = any(isinstance(h, SafeQueueHandler) for h in app_logger.handlers)
    
    if not has_queue_handler:
        queue_handler = SafeQueueHandler()
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        queue_handler.setFormatter(formatter)
        app_logger.addHandler(queue_handler)
    
    # Leer logs existentes de manera segura
    log_file = current_app.config.get('LOG_FILE', 'logs/flask.log')
    logs = []
    
    if os.path.exists(log_file):
        with log_lock:
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    logs = f.readlines()[-1000:]  # últimas 1000 líneas
            except UnicodeDecodeError:
                try:
                    with open(log_file, 'r', encoding='latin1') as f:
                        logs = f.readlines()[-1000:]
                except Exception as e:
                    current_app.logger.error(f"Error al leer archivo de logs: {str(e)}")
    
    # Si es una solicitud AJAX, solo devolver el contenido parcial
    if is_ajax:
        return render_template('debug/console_partial.html', logs=logs)
    
    return render_template('debug/console.html', logs=logs)

@debug_bp.route('/debug-console/stream')
def stream_logs():
    def generate():
        while True:
            try:
                log = log_queue.get(timeout=1)
                yield f"data: {log}\n\n"
            except queue.Empty:
                # Si no hay nuevos logs, enviar un heartbeat
                yield f"data: heartbeat {datetime.now()}\n\n"
            time.sleep(0.1)

    return Response(generate(), mimetype='text/event-stream') 
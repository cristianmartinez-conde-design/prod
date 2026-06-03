# app/__init__.py

from flask import Flask
from flask_login import LoginManager
from flask_caching import Cache
import logging
from logging.handlers import RotatingFileHandler
import os
from apscheduler.schedulers.background import BackgroundScheduler
import atexit
from datetime import datetime, timedelta
from azure.cosmos import CosmosClient, PartitionKey
from dateutil.relativedelta import relativedelta

from .config import Config
from .blueprints.views import views_bp
from .blueprints.auth_flask import login_manager_bp
from .blueprints.product import product_bp
from .blueprints.reports import reports_bp
from .blueprints.download import download_bp
from .blueprints.upload import upload_bp
from .blueprints.true_data import true_data_bp
from .blueprints.settings import settings_bp
from .blueprints.mine_to_port import mine_to_port_bp
from .blueprints.weekly_rp import 	weeklyrp_bp
from .blueprints.gastos import gastos_bp
from .models.user import User
from .services.user_service import get_user_info, UserService
from .blueprints.debug import debug_bp
from app.routes.pivot_table_routes import pivot_table_bp
from .blueprints.create_ticket import ticket_bp
from app.cache import cache, init_app as init_cache
from app.databricks.services.load_data_service import LoadDataService
from app.databricks.services.load_data_recorded_service import LoadDataRecordedService
from app.blueprints.time_series_plots import time_series_plots_bp
from .blueprints.results import results_bp

from .blueprints.admin import admin_bp
from . import commands
from .utils.template_filters import template_filters
from .routes.slides import slides_bp
from .blueprints.dynamic_table import dynamic_table_bp


def configure_logging(app):
	if not os.path.exists('logs'):
		os.makedirs('logs')
	
	# Configurar el handler con modo 'a' (append) y sin rotación
	file_handler = logging.FileHandler(
		'logs/flask.log',
		mode='a',
		encoding='utf-8'
	)
	
	# Usar un formato más simple para los logs
	file_handler.setFormatter(logging.Formatter(
		'%(asctime)s - %(levelname)s - %(message)s'
	))
	
	# Configurar el nivel de logging
	file_handler.setLevel(logging.WARNING)  # WARNING para reducir logs
	
	# Eliminar handlers existentes para evitar duplicados
	for handler in app.logger.handlers:
		app.logger.removeHandler(handler)
	
	# Agregar nuestro handler y establecer el nivel
	app.logger.addHandler(file_handler)
	app.logger.setLevel(logging.WARNING)


def create_flask_app(cosmos_credentials=None):
	app = Flask(__name__, template_folder='templates')
	
	# Initialize cache
	app.config.setdefault("PERF_DEBUG", True)
	init_cache(app)
	
	# Cargar configuración desde .env
	app.config['SECRET_KEY'] = 'dev'
	app.config['COSMOSDB_URI'] = os.getenv('COSMOSDB_URI')
	app.config['COSMOSDB_KEY'] = os.getenv('COSMOSDB_KEY')
	app.config['DATABASE_NAME'] = os.getenv('DATABASE_NAME')
	app.config['COSMOS_DATABASE'] = 'pogio'
	app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 3600  # 1h para /static/*

	# ✅ Email/Nombre del admin semilla 
	app.config["BOOTSTRAP_ADMIN_EMAIL"] = os.getenv("BOOTSTRAP_ADMIN_EMAIL") # Se puede agregar esta variable el .ENV para crear un Admin  
	app.config["BOOTSTRAP_ADMIN_NAME"] = os.getenv("BOOTSTRAP_ADMIN_NAME")   # Al iniciar la app
	
	if cosmos_credentials:
		Config.get_instance(cosmos_credentials)

	login_manager = LoginManager()
	login_manager.init_app(app)
	login_manager.login_view = 'login_manager_bp.login'
	
	@login_manager.user_loader
	def load_user(user_id):
	# 1. Llama al Singleton para obtener el servicio
		user_service = UserService.get_instance() 
		
		# 2. Obtén el objeto User (esto ya funciona)
		user_obj = user_service.get_user_by_id(user_id)
		
		if user_obj:
			return user_obj
	
	app.register_blueprint(views_bp)
	app.register_blueprint(login_manager_bp)
	app.register_blueprint(product_bp, url_prefix='/api')
	app.register_blueprint(reports_bp)
	app.register_blueprint(download_bp)
	app.register_blueprint(upload_bp)
	app.register_blueprint(true_data_bp)
	app.register_blueprint(debug_bp)
	app.register_blueprint(pivot_table_bp)
	app.register_blueprint(admin_bp)
	app.register_blueprint(template_filters)
	app.register_blueprint(settings_bp)
	app.register_blueprint(ticket_bp)
	app.register_blueprint(slides_bp)  # Registrar el blueprint de slides
	app.register_blueprint(mine_to_port_bp)  # Registrar el blueprint de Mine to Port
	app.register_blueprint(time_series_plots_bp)
	app.register_blueprint(results_bp)
	app.register_blueprint(weeklyrp_bp)

	app.register_blueprint(gastos_bp)
	app.register_blueprint(dynamic_table_bp)

	configure_logging(app)
	
	scheduler = BackgroundScheduler()

	def execute_load_data():
		load_data = LoadDataService()
		load_data.get_load_data()
		# load_data = LoadDataRecordedService()
		# load_data.get_load_recorded_data()  

	scheduler.add_job(func=execute_load_data, trigger="interval", seconds=86400)
	scheduler.start()

	atexit.register(lambda: scheduler.shutdown())

	# Configurar Cosmos DB y asegurar que existen los contenedores necesarios
	cosmos_client = CosmosClient(app.config['COSMOSDB_URI'], app.config['COSMOSDB_KEY'])
	database = cosmos_client.get_database_client(app.config['DATABASE_NAME'])
	
	# Crear contenedores si no existen
	containers_config = {
		'users': '/id',
		'roles': '/id',
		'slides': '/id',  # Cambiar sandbox por slides
		'kpis': '/id',
		'logs': '/id',
		'config_home': '/id',
		'cia_data_validation':'/id'
	}
	
	for container_id, partition_key in containers_config.items():
		try:
			database.create_container_if_not_exists(
				id=container_id,
				partition_key=PartitionKey(path=partition_key)
			)
		except Exception as e:
			app.logger.error(f"Error creating container '{container_id}': {str(e)}")

	app.cosmos_client = cosmos_client

	# Registrar comandos
	commands.init_app(app)

	# Añadir esto para inyectar Permission en todas las plantillas
	@app.context_processor
	def inject_permissions():
		from .models.role import Permission
		from .utils.security import has_perm
		return dict(Permission=Permission, has_perm=has_perm)

	# ✅ Disparar el bootstrap del admin apenas arranca la app (idempotente)
	# Lo hacemos dentro de un app_context para que current_app esté disponible.
	with app.app_context():
		try:
			# Instancia el servicio y garantiza el admin semilla
			svc = UserService.get_instance()
			# Por si el servicio se creó antes de tener app vinculada:
			svc.initialize_with_app(app)
		except Exception as e:
			app.logger.error(f"Bootstrap admin failed: {str(e)}")

	return app


def create_app(config_class=Config):
	app = Flask(__name__)
	app.config.from_object(config_class)

	# Inicializar extensiones
	db.init_app(app)
	migrate.init_app(app, db)

	# Registrar blueprints
	from app.routes.slides import slides_bp
	app.register_blueprint(slides_bp)

	# Importar modelos
	from app.models.slides import Presentation, Visualization

	return app

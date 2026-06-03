from flask import current_app
from azure.cosmos import PartitionKey, exceptions
import logging
import os
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

def get_tickets_container():
    """
    Obtiene el contenedor de tickets de Cosmos DB de manera segura.
    Si no existe la base de datos o el contenedor, los crea.
    """
    try:
        database_name = current_app.config.get('COSMOS_DATABASE', 'pogio')
        container_name = 'tickets'
        
        # Crear la base de datos si no existe
        try:
            database = current_app.cosmos_client.create_database_if_not_exists(id=database_name)
        except Exception as e:
            logger.error(f"Error al crear base de datos: {str(e)}")
            raise
        
        # Crear el contenedor si no existe
        try:
            container = database.create_container_if_not_exists(
                id=container_name,
                partition_key=PartitionKey(path="/id"),
                offer_throughput=400
            )
            if isinstance(container, tuple):
                container = container[0]
        except Exception as e:
            logger.error(f"Error al crear contenedor: {str(e)}")
            raise
        
        return container
    except Exception as e:
        logger.error(f"Error al obtener el contenedor de tickets: {str(e)}")
        raise

def get_slides_container():
    """
    Obtiene el contenedor de Slides de Cosmos DB de manera segura.
    Si no existe la base de datos o el contenedor, los crea.
    """
    try:
        database_name = current_app.config.get('COSMOS_DATABASE', 'pogio')
        container_name = 'slides'
        
        # Crear la base de datos si no existe
        try:
            database = current_app.cosmos_client.create_database_if_not_exists(id=database_name)
        except Exception as e:
            logger.error(f"Error al crear base de datos: {str(e)}")
            raise
        
        # Crear el contenedor si no existe
        try:
            container = database.create_container_if_not_exists(
                id=container_name,
                partition_key=PartitionKey(path="/id"),
                offer_throughput=400
            )
            if isinstance(container, tuple):
                container = container[0]
        except Exception as e:
            logger.error(f"Error al crear contenedor: {str(e)}")
            raise
        
        return container
    except Exception as e:
        logger.error(f"Error al obtener el contenedor de slides: {str(e)}")
        raise 


def get_user_container():
    """
    Obtiene el contenedor de configuración de usuario de Cosmos DB de manera segura.
    Si no existe la base de datos o el contenedor, los crea.
    """
    try:
        database_name = current_app.config.get('COSMOS_DATABASE', 'pogio')
        container_name = 'user_configs'  # Nombre del contenedor para configuraciones de usuario
        
        # Crear la base de datos si no existe
        try:
            database = current_app.cosmos_client.create_database_if_not_exists(id=database_name)
        except Exception as e:
            logger.error(f"Error al crear base de datos: {str(e)}")
            raise
        
        # Crear el contenedor si no existe
        try:
            container = database.create_container_if_not_exists(
                id=container_name,
                partition_key=PartitionKey(path="/user_id"),  # Clave de partición por user_id
                offer_throughput=400
            )
            if isinstance(container, tuple):
                container = container[0]
        except Exception as e:
            logger.error(f"Error al crear contenedor: {str(e)}")
            raise
        
        return container
    except Exception as e:
        logger.error(f"Error al obtener el contenedor de configuración de usuario: {str(e)}")
        raise

def get_time_series_container():
    """
    Obtiene el contenedor de Series de Tiempo de Cosmos DB de manera segura.
    Si no existe la base de datos o el contenedor, los crea.
    """
    try:
        database_name = current_app.config.get('COSMOS_DATABASE', 'pogio')
        container_name = 'time_series_config'
        
        # Crear la base de datos si no existe
        try:
            database = current_app.cosmos_client.create_database_if_not_exists(id=database_name)
        except Exception as e:
            logger.error(f"Error al crear base de datos: {str(e)}")
            raise
        
        # Crear el contenedor si no existe
        try:
            container = database.create_container_if_not_exists(
                id=container_name,
                partition_key=PartitionKey(path="/id"),
                offer_throughput=400
            )
            if isinstance(container, tuple):
                container = container[0]
        except Exception as e:
            logger.error(f"Error al crear contenedor: {str(e)}")
            raise
        
        return container
    except Exception as e:
        logger.error(f"Error al obtener el contenedor de time_series_config: {str(e)}")
        raise 

def get_results_container():
    """
    Obtiene el contenedor de resultados Cosmos DB de manera segura.
    Si no existe la base de datos o el contenedor, los crea.
    """
    try:
        database_name = current_app.config.get('COSMOS_DATABASE', 'pogio')
        container_name = 'results'
        
        # Crear la base de datos si no existe
        try:
            database = current_app.cosmos_client.create_database_if_not_exists(id=database_name)
        except Exception as e:
            logger.error(f"Error al crear base de datos: {str(e)}")
            raise
        
        # Crear el contenedor si no existe
        try:
            container = database.create_container_if_not_exists(
                id=container_name,
                partition_key=PartitionKey(path="/id"),
                offer_throughput=400
            )
            if isinstance(container, tuple):
                container = container[0]
        except Exception as e:
            logger.error(f"Error al crear contenedor: {str(e)}")
            raise
        
        return container
    except Exception as e:
        logger.error(f"Error al obtener el contenedor de get_results_container: {str(e)}")
        raise
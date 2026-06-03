import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from app.databricks.repositories.mine_to_port_repository_tree import MineToPortRepositoryTree

class MineToPortServiceTree:
    """Servicio para procesar datos del reporte Mine to Port"""
    
    def __init__(self):
        self.repository = MineToPortRepositoryTree()
        self.logger = logging.getLogger(__name__)
        
    def get_mine_to_port_tree(self):
        try:
            df_mina, df_concentradora, df_puerto, df_transporte, df_chancado = self.repository.get_tree_value()
            
            # Aplicar formato a los valores según el indicador
            df_mina = self._format_values(df_mina)
            df_concentradora = self._format_values(df_concentradora)
            df_puerto = self._format_values(df_puerto)
            df_transporte = self._format_values(df_transporte)
            df_chancado = self._format_values(df_chancado)
                       
            

            return {
                "df_mina": df_mina,
                "df_concentradora": df_concentradora,
                "df_puerto": df_puerto,
                "df_transporte": df_transporte,
                "df_chancado": df_chancado
            }
            
        except Exception as e:
            self.logger.error(f"Error al procesar datos Mine to Port: {str(e)}")
            raise
            
    def _format_values(self, df):
        """
        Formatea los valores de las columnas 'valor_diario' y 'valor_semanal' según el indicador
        
        Args:
            df: DataFrame con los datos a formatear
            
        Returns:
            DataFrame con los valores formateados
        """
        if df.empty:
            return df
            
        # Crear una copia para no modificar el original
        df_formatted = df.copy()
        
        # Iterar sobre cada fila del DataFrame
        for index, row in df_formatted.iterrows():
            indicador = row['indicador']
            
            # Formatear valor_diario
            if 'valor_diario' in df_formatted.columns and pd.notna(row['valor_diario']):
                df_formatted.at[index, 'valor_diario'] = self._format_value_by_indicator(row['valor_diario'], indicador)
                
            # Formatear valor_semanal
            if 'valor_semanal' in df_formatted.columns and pd.notna(row['valor_semanal']):
                df_formatted.at[index, 'valor_semanal'] = self._format_value_by_indicator(row['valor_semanal'], indicador)
                
        return df_formatted
        
    def _format_value_by_indicator(self, value, indicador):
        """
        Formatea un valor según el indicador
        
        Args:
            value: Valor a formatear
            indicador: Nombre del indicador
            
        Returns:
            Valor formateado
        """
        # Convertir a float para asegurar que es un número
        try:
            value_float = float(value)
        except (ValueError, TypeError):
            return value
            
        # Aplicar formato según el indicador
        if 'AxB' in indicador:
            # AxB [tbd] = numero entero
            return int(value_float)
            
        elif 'Cu Fino Producido' in indicador:
            # Cu Fino Producido [tmf] = 1 decimal
            return round(value_float, 1)
            
        elif 'Ley Cu Cabeza' in indicador:
            # Ley Cu Cabeza [%] = 2 decimales
            return round(value_float, 2)
            
        elif 'Recuperación Cu' in indicador:
            # Recuperación Cu [%] = 2 decimales
            return round(value_float, 2)
            
        elif 'Tratamiento' in indicador:
            # Tratamiento [kt] = numero entero
            return int(value_float)
            
        elif 'Extracción Mina' in indicador or 'Movimiento Mina' in indicador or 'Remanejo' in indicador:
            # Extracción Mina [kt] = numero entero
            # Movimiento Mina [kt] = numero entero
            # Remanejo [kt] = numero entero
            return int(value_float)
            
        elif 'StockPile Planta' in indicador:
            # StockPile Planta [kt] = numero entero
            return int(value_float)
            
        elif 'Cu Fino Env. Pagable' in indicador:
            # Cu Fino Env. Pagable [tmf] = 1 decimal
            return round(value_float, 1) 
            
        elif 'Arenas Compactadas' in indicador or 'Arenas Producidas' in indicador:
            # Arenas Compactadas [kt] = numero entero
            # Arenas Producidas [kt] = numero entero
            return int(value_float)
            
        elif 'Transportado STC' in indicador:
            # Transportado STC [t] = numero entero
            return int(value_float)
            
        # Por defecto, mantener el valor original
        return value
    

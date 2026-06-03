import json
from decimal import Decimal, InvalidOperation

class TableService:
    def __init__(self):
        try:
            with open('app/config/display_config.json', 'r') as f:
                self.config = json.load(f)
                print("=== Configuración cargada ===")
                # print(f"Configuración de tabla: {self.config['table_formats']}")
        except Exception as e:
            print(f"Error cargando configuración: {str(e)}")
            self.config = {}

    def format_value(self, value, indicator, column_name):
        print(f"\n=== Formateando valor ===")
        print(f"Valor original: {value}")
        print(f"Indicador: {indicator}")
        print(f"Columna: {column_name}")
        
        try:
            if not value or value == '':
                print("Valor vacío o None, retornando como está")
                return value

            indicator_config = self.config['table_formats']['indicators'].get(
                indicator, 
                self.config['table_formats']['indicators']['default']
            )
            print(f"Configuración del indicador: {indicator_config}")
            
            column_config = self.config['table_formats']['columns'].get(column_name, {})
            print(f"Configuración de la columna: {column_config}")
            
            if '%' in str(value):
                print("Valor es porcentaje, retornando como está")
                return value
            
            if column_config.get('type') == 'numeric':
                try:
                    clean_value = str(value).replace(',', '').split(' ')[0]
                    print(f"Valor limpio: {clean_value}")
                    
                    numeric_value = float(clean_value)
                    print(f"Valor numérico: {numeric_value}")
                    
                    decimals = indicator_config['decimals']
                    unit = indicator_config['unit']
                    print(f"Decimales: {decimals}")
                    print(f"Unidad: {unit}")
                    
                    formatted_value = f"{numeric_value:.{decimals}f}"
                    print(f"Valor formateado sin unidad: {formatted_value}")
                    
                    if unit:
                        formatted_value = f"{formatted_value} {unit}"
                    print(f"Valor final formateado: {formatted_value}")
                    
                    return formatted_value
                except (ValueError, InvalidOperation) as e:
                    print(f"Error convirtiendo valor numérico: {value} - {str(e)}")
                    return value
            
            print("Retornando valor sin cambios")
            return value
        except Exception as e:
            print(f"Error en format_value: {str(e)}")
            return value

class TableService:
    def get_table_data(self):
        # static table
        return {
            'data': [
                {'kpi': 'Cu Fino Producido', 'Unidad': 'tmf', 'Real WTD': 100, 'Plan Semanal': 110, 'Diff% WTD': '-9%'}
            ],
            'headers': [
                'Indicador', 'Unidad', 
                'Real WTD', 'Plan Semanal', 'Diff% WTD',
                'Real MTD', 'Plan Mensual', 'Diff% MTD',
                'Real YTD', 'Plan Anual', 'Diff% YTD'
            ],
            'options': {
                'categories': {
                    'Concentración': ['Tratamiento', 'Ley de Cu', 'Ley de Mo', 'Recuperación Cu'],
                    'Mina': ['Mov. Mina', 'Expit', 'Extraccion FASE 11'],
                    'Producción': ['Cu Fino Producido', 'Mo Fino Producido'],
                    'TFT': ['A. Producidas', 'A. Compactadas', 'Batimetria Mauro', 'Make Up Agua Fresca']
                },
                'groupByCategories': True,
                'highlightNegativeVariations': True
            },
            'id': 'executive_report',
            'title': 'Reporte Ejecutivo',
            'table_formats': self.config['table_formats']
        }
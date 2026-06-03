from dataclasses import dataclass
from typing import List, Dict, Optional

class KPIConfig:
    def __init__(self, title, value, target, previous_value, percent_difference, mtd_prom=0, icon='chart-bar', unit='', unit_calc='', color='primary', thousands_separator=True, decimals=0):
        self.title = title
        self.value = value
        self.target = target
        self.previous_value = previous_value
        self.difference = percent_difference  # Mantenemos el nombre original para compatibilidad
        self.percent_difference = percent_difference  # Agregamos el nuevo nombre
        self.mtd_prom = mtd_prom  # Valor promedio MTD
        self.icon = icon
        self.unit = unit
        self.unit_calc = unit_calc  # Unidad para cálculos (ktpd, etc.)
        self.color = color
        self.thousands_separator = thousands_separator
        self.decimals = decimals

    @property
    def variation(self) -> float:
        if self.previous_value == 0:
            return 0
        return ((self.value - self.previous_value) / self.previous_value) * 100

    @property
    def progress(self) -> float:
        if self.target == 0:
            return 0
        return (self.value / self.target) * 100 
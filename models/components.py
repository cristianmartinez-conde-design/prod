from dataclasses import dataclass
from typing import List, Dict, Optional, Union
from enum import Enum

class ChartType(Enum):
    LINE = "line"
    BAR = "bar"
    MIXED = "mixed"

@dataclass
class KPIConfig:
    title: str
    value: float
    target: float
    previous_value: float
    difference: float
    icon: str
    mtd_prom: float = 0
    unit: str = ""
    unit_calc: str = ""
    color: str = "primary"

    def __post_init__(self):
        self.value = round(self.value, 2)
        self.target = round(self.target, 2)
        self.previous_value = round(self.previous_value, 2)
        self.difference = round(self.difference, 2)
        self.mtd_prom = round(self.mtd_prom, 2)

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

@dataclass
class ChartConfig:
    type: ChartType
    title: str
    labels: List[str]
    datasets: List[Dict]
    options: Optional[Dict] = None 
"""
ChemRAG Refinery Simulator - Abstract Base Unit Model
Defines the interface that all process units must implement.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, TypeVar, Generic
from backend.core.stream import Stream


T = TypeVar('T', bound='UnitConfig')


@dataclass
class UnitConfig:
    """Base configuration class for all units"""
    name: str = "Unit"
    capacity_t_h: float = 100.0
    efficiency: float = 0.95
    
    def validate(self) -> list[str]:
        """Validate configuration parameters. Override in subclasses."""
        return []


@dataclass
class AlarmState:
    """Alarm state representation"""
    severity: str  # 'HARD', 'SOFT'
    variable: str
    value: float
    limit: float
    message: str


@dataclass
class UnitKPI:
    """Key Performance Indicator for a unit"""
    name: str
    value: float
    unit: str
    target: Optional[float] = None
    alarm_low: Optional[float] = None
    alarm_high: Optional[float] = None


class UnitModel(ABC, Generic[T]):
    """
    Abstract base class for all refinery process units.
    Each unit reads inlet streams (never mutates them) and calculates outlet streams.
    """

    config_class: type[T] = UnitConfig  # Override in subclasses
    
    def __init__(self, unit_id: str, config: T = None):
        self.unit_id = unit_id
        self.config = config or self.config_class()
        self.name = self.config.name if hasattr(self.config, 'name') else unit_id
        self.operating_conditions: Dict[str, float] = {}
        self.status = "idle"
        self.kpis: Dict[str, Any] = {}
        self.alarms: List[AlarmState] = []

    @abstractmethod
    def simulate(self, feed: Stream) -> Dict[str, Stream]:
        """Main simulation method - calculate outlet streams from inlets"""
        pass

    def _check_input(self, stream: Stream):
        """Validate input stream"""
        if stream is None:
            raise ValueError(f"Unit {self.name}: No feed stream provided")
        if stream.mass_flow <= 0:
            raise ValueError(f"Unit {self.name}: Invalid mass flow {stream.mass_flow}")

    def _check_alarms(self, variables: Dict[str, float]):
        """Check if any variables violate alarm limits"""
        self.alarms = []
        limits = self.get_alarm_limits()
        
        for var_name, value in variables.items():
            if var_name in limits:
                var_limits = limits[var_name]
                if 'hard_high' in var_limits and value > var_limits['hard_high']:
                    self.alarms.append(AlarmState(
                        severity='HARD',
                        variable=var_name,
                        value=value,
                        limit=var_limits['hard_high'],
                        message=f"{var_name} {value:.1f} > {var_limits['hard_high']}"
                    ))
                elif 'soft_high' in var_limits and value > var_limits['soft_high']:
                    self.alarms.append(AlarmState(
                        severity='SOFT',
                        variable=var_name,
                        value=value,
                        limit=var_limits['soft_high'],
                        message=f"{var_name} {value:.1f} > {var_limits['soft_high']}"
                    ))
                if 'hard_low' in var_limits and value < var_limits['hard_low']:
                    self.alarms.append(AlarmState(
                        severity='HARD',
                        variable=var_name,
                        value=value,
                        limit=var_limits['hard_low'],
                        message=f"{var_name} {value:.1f} < {var_limits['hard_low']}"
                    ))
    
    def get_alarm_limits(self) -> Dict[str, Dict[str, float]]:
        """Override in subclasses to define alarm limits"""
        return {}

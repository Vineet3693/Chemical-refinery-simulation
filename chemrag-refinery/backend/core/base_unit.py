"""
ChemRAG Refinery Simulator - Abstract Base Unit Model
Defines the interface that all process units must implement.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from backend.core.stream import Stream


class UnitModel(ABC):
    """
    Abstract base class for all refinery process units.
    
    Each unit:
    - Reads inlet streams (never mutates them)
    - Calculates outlet streams based on operating conditions
    - Returns unit-specific KPIs and status
    """
    
    def __init__(self, unit_id: str, name: str, capacity: float, 
                 design_limits: Dict[str, Any] = None):
        self.unit_id = unit_id
        self.name = name
        self.capacity = capacity  # t/h or appropriate unit
        self.design_limits = design_limits or {}
        self.operating_conditions: Dict[str, float] = {}
        self.status = "idle"  # idle, running, alarm, shutdown
        self.kpis: Dict[str, float] = {}
        
    @abstractmethod
    def simulate(self, inlet_streams: List[Stream]) -> Tuple[List[Stream], Dict[str, Any]]:
        """
        Main simulation method for the unit.
        
        Args:
            inlet_streams: List of input streams (not mutated)
            
        Returns:
            Tuple of (outlet_streams, unit_kpis)
            - outlet_streams: New stream objects created by this unit
            - unit_kpis: Unit-specific performance indicators
        """
        pass
    
    def set_operating_condition(self, param: str, value: float):
        """Set an operating condition parameter"""
        if param in self.design_limits:
            limits = self.design_limits[param]
            if 'min' in limits and value < limits['min']:
                value = limits['min']
            if 'max' in limits and value > limits['max']:
                value = limits['max']
        self.operating_conditions[param] = value
        
    def get_operating_condition(self, param: str, default: float = 0.0) -> float:
        """Get an operating condition parameter"""
        return self.operating_conditions.get(param, default)
    
    def check_alarms(self) -> List[Dict[str, Any]]:
        """
        Check if any operating conditions violate limits.
        
        Returns:
            List of alarm dictionaries with severity and message
        """
        alarms = []
        for param, value in self.operating_conditions.items():
            if param in self.design_limits:
                limits = self.design_limits[param]
                if 'hard_max' in limits and value > limits['hard_max']:
                    alarms.append({
                        'unit': self.unit_id,
                        'severity': 'HARD',
                        'parameter': param,
                        'value': value,
                        'limit': limits['hard_max'],
                        'message': f"{self.name}: {param} {value:.1f} exceeds hard limit {limits['hard_max']}"
                    })
                elif 'soft_max' in limits and value > limits['soft_max']:
                    alarms.append({
                        'unit': self.unit_id,
                        'severity': 'SOFT',
                        'parameter': param,
                        'value': value,
                        'limit': limits['soft_max'],
                        'message': f"{self.name}: {param} {value:.1f} exceeds soft limit {limits['soft_max']}"
                    })
                if 'hard_min' in limits and value < limits['hard_min']:
                    alarms.append({
                        'unit': self.unit_id,
                        'severity': 'HARD',
                        'parameter': param,
                        'value': value,
                        'limit': limits['hard_min'],
                        'message': f"{self.name}: {param} {value:.1f} below hard limit {limits['hard_min']}"
                    })
                elif 'soft_min' in limits and value < limits['soft_min']:
                    alarms.append({
                        'unit': self.unit_id,
                        'severity': 'SOFT',
                        'parameter': param,
                        'value': value,
                        'limit': limits['soft_min'],
                        'message': f"{self.name}: {param} {value:.1f} below soft limit {limits['soft_min']}"
                    })
        return alarms
    
    def get_loading_pct(self, current_throughput: float) -> float:
        """Calculate percentage loading of the unit"""
        if self.capacity > 0:
            return (current_throughput / self.capacity) * 100.0
        return 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize unit state to dictionary"""
        return {
            'unit_id': self.unit_id,
            'name': self.name,
            'capacity': self.capacity,
            'status': self.status,
            'operating_conditions': self.operating_conditions.copy(),
            'kpis': self.kpis.copy(),
            'loading_pct': self.kpis.get('loading_pct', 0.0)
        }

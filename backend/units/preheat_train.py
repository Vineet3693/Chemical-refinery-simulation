"""
Preheat Train Model - Heat Exchanger Network with Fouling
Calculates crude heating through multiple HX units using LMTD method
"""
from dataclasses import dataclass
from typing import List, Dict
import math

from backend.core.base_unit import UnitModel, UnitKPI
from backend.core.stream import Stream


@dataclass
class HXSpec:
    """Heat exchanger specification"""
    id: str
    name: str
    U_clean: float  # Clean overall heat transfer coefficient W/m²K
    area: float     # Heat transfer area m²
    hot_stream_id: str
    cold_stream_id: str
    fouling_coeff: float = 0.001  # Fouling rate per hour


@dataclass
class PreheatTrainConfig:
    """Configuration for preheat train"""
    hx_specs: List[HXSpec]
    target_temp: float = 370.0  # Target furnace inlet temp °C
    max_furnace_duty: float = 100.0  # MW


class PreheatTrain(UnitModel):
    """
    Preheat train model with fouling accumulation
    
    Uses LMTD method for each HX:
    Q = U × A × LMTD
    LMTD = (ΔT1 - ΔT2) / ln(ΔT1/ΔT2)
    
    Fouling model:
    U_fouled = U_clean × exp(-fouling_coeff × time)
    """
    
    def __init__(self, config: PreheatTrainConfig):
        self.config = config
        self.hx_states: Dict[str, Dict] = {}
        self.operating_hours = 0.0
        
        # Initialize HX states
        for hx in config.hx_specs:
            self.hx_states[hx.id] = {
                'U_current': hx.U_clean,
                'Q_duty': 0.0,
                'T_hot_out': 0.0,
                'T_cold_out': 0.0,
                'LMTD': 0.0
            }
    
    def calculate(self, inlet_streams: Dict[str, Stream]) -> Dict[str, Stream]:
        """Calculate preheat train outlet temperatures"""
        
        if not inlet_streams:
            return {}
        
        # Get crude feed stream
        crude_feed = None
        for stream in inlet_streams.values():
            if 'crude' in stream.name.lower() or stream.to_unit == self.unit_id:
                crude_feed = stream
                break
        
        if not crude_feed:
            crude_feed = list(inlet_streams.values())[0]
        
        # Copy crude stream to modify temperature
        crude_out = crude_feed.copy()
        crude_out.from_unit = self.unit_id
        crude_out.id = f"{crude_feed.id}_preheated"
        crude_out.name = f"{crude_feed.name}_preheated"
        
        T_current = crude_feed.temperature
        
        # Calculate Cp for crude (simplified)
        Cp_crude = 2.5  # kJ/kgK average for crude
        mass_flow_kg_s = crude_feed.mass_flow * 1000 / 3600  # t/h → kg/s
        
        # Process each HX in sequence
        total_duty = 0.0
        
        for hx in self.config.hx_specs:
            state = self.hx_states[hx.id]
            
            # Find hot stream (product stream heating the crude)
            hot_stream = inlet_streams.get(hx.hot_stream_id)
            if not hot_stream:
                continue
            
            # Current U with fouling
            U_current = hx.U_clean * math.exp(-hx.fouling_coeff * self.operating_hours)
            state['U_current'] = U_current
            
            # Estimate hot stream outlet temp (simplified effectiveness method)
            # Assume hot stream has similar Cp and flow for now
            T_hot_in = hot_stream.temperature
            
            # LMTD calculation - iterative approach
            # Initial guess for cold outlet
            T_cold_guess = T_current + 20  # Assume 20°C rise
            
            # Hot outlet estimate (energy balance)
            T_hot_out_guess = T_hot_in - (T_cold_guess - T_current)
            
            # LMTD
            delta_T1 = T_hot_in - T_cold_guess
            delta_T2 = T_hot_out_guess - T_current
            
            if delta_T1 > 0 and delta_T2 > 0 and abs(delta_T1 - delta_T2) > 0.1:
                LMTD = (delta_T1 - delta_T2) / math.log(delta_T1 / delta_T2)
            elif delta_T1 > 0 and delta_T2 > 0:
                LMTD = (delta_T1 + delta_T2) / 2  # Arithmetic mean when close
            else:
                LMTD = abs(delta_T1 - delta_T2)
            
            state['LMTD'] = LMTD
            
            # Heat duty
            Q = U_current * hx.area * LMTD / 1000  # kW
            state['Q_duty'] = Q
            
            # Update temperatures based on duty
            if mass_flow_kg_s > 0:
                delta_T_crude = Q / (mass_flow_kg_s * Cp_crude)
                T_new = T_current + delta_T_crude
                
                # Limit to hot stream temperature
                T_new = min(T_new, T_hot_in - 5)  # 5°C approach
                T_current = T_new
            
            total_duty += Q
            state['T_cold_out'] = T_current
        
        crude_out.temperature = T_current
        
        # Calculate furnace duty needed to reach target
        furnace_duty = 0.0
        if T_current < self.config.target_temp and mass_flow_kg_s > 0:
            delta_T_needed = self.config.target_temp - T_current
            furnace_duty = mass_flow_kg_s * Cp_crude * delta_T_needed / 1000  # MW
        
        # Store KPIs
        self.kpis = [
            UnitKPI(name="Crude Outlet Temp", value=T_current, unit="°C", target=self.config.target_temp),
            UnitKPI(name="Total HX Duty", value=total_duty/1000, unit="MW"),
            UnitKPI(name="Furnace Duty", value=furnace_duty, unit="MW"),
            UnitKPI(name="Operating Hours", value=self.operating_hours, unit="h"),
            UnitKPI(name="Avg U Coefficient", value=sum(s['U_current'] for s in self.hx_states.values())/len(self.hx_states) if self.hx_states else 0, unit="W/m²K")
        ]
        
        # Check alarms
        self.check_alarms({
            'T_out': T_current,
            'furnace_duty': furnace_duty
        })
        
        return {crude_out.id: crude_out}
    
    def update_fouling(self, hours: float):
        """Update fouling state by operating hours"""
        self.operating_hours += hours
        
        for hx in self.config.hx_specs:
            state = self.hx_states[hx.id]
            U_new = hx.U_clean * math.exp(-hx.fouling_coeff * self.operating_hours)
            state['U_current'] = U_new
    
    def clean_hx(self, hx_id: str):
        """Clean a specific HX (reset fouling)"""
        for hx in self.config.hx_specs:
            if hx.id == hx_id:
                self.hx_states[hx_id]['U_current'] = hx.U_clean
                self.operating_hours = 0.0
                break

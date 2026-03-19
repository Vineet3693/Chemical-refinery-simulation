"""
CCR Reformer Model - Catalytic Reforming
Produces high-octane reformate and hydrogen
"""
from dataclasses import dataclass
from typing import Dict, Optional
import math

from backend.core.base_unit import UnitModel, UnitKPI
from backend.core.stream import Stream


@dataclass
class ReformerConfig:
    """Configuration for CCR reformer"""
    num_reactors: int = 4
    total_catalyst_volume: float = 50.0  # m³
    design_severity: float = 0.7  # 0-1 scale
    design_temperature: float = 520.0  # °C average
    design_pressure: float = 8.0  # bar
    min_H2HC_ratio: float = 2.5  # mol/mol
    
    # Correlation parameters
    base_RON: float = 86.0
    RON_gain_per_severity: float = 14.0
    yield_loss_per_severity: float = 0.06  # vol% loss per severity unit
    H2_yield_base: float = 0.024  # wt fraction
    H2_yield_gain: float = 0.010  # wt fraction per severity


class CCRReformer(UnitModel):
    """
    Continuous Catalyst Regeneration (CCR) Reforming model
    
    Simplified correlations based on severity:
    severity = (T - 490)/50 + (10.5 - P)/10
    
    RON = base_RON + RON_gain × severity
    Reformate yield = 0.88 - 0.06 × severity (vol%)
    H2 yield = 0.024 + 0.010 × severity (wt%)
    
    Endothermic reaction - requires inter-heaters
    """
    
    def __init__(self, unit_id: str, config: ReformerConfig):
        super().__init__(unit_id, "CCR Reformer")
        self.config = config
        self.temperature = config.design_temperature
        self.pressure = config.design_pressure
        self.H2HC_ratio = 3.0  # Operating H2/hydrocarbon ratio
    
    def calculate(self, inlet_streams: Dict[str, Stream]) -> Dict[str, Stream]:
        """Calculate reformer performance"""
        
        if not inlet_streams:
            return {}
        
        # Get naphtha feed
        feed = None
        H2_recycle = None
        
        for stream in inlet_streams.values():
            if 'H2' not in stream.name.upper() and stream.to_unit == self.unit_id:
                feed = stream
            elif 'H2' in stream.name.upper():
                H2_recycle = stream
        
        if not feed:
            feed = list(inlet_streams.values())[0]
        
        # Calculate severity
        severity = ((self.temperature - 490) / 50 + 
                   (10.5 - self.pressure) / 10)
        severity = max(0.0, min(1.5, severity))  # Clamp to reasonable range
        
        # Product properties
        RON = (self.config.base_RON + 
               self.config.RON_gain_per_severity * severity)
        
        # Naphthene content effect (simplified - assume 30% naphthenes)
        naphthene_content = 0.30
        RON = RON - 2.0 * (1 - naphthene_content)
        
        # Reformate yield (volume%)
        reformate_yield_vol = 0.88 - self.config.yield_loss_per_severity * severity
        
        # H2 yield (weight%)
        H2_yield_wt = (self.config.H2_yield_base + 
                      self.config.H2_yield_gain * severity)
        
        # Light ends make (C1-C4 gas)
        gas_yield_wt = 0.02 + 0.015 * severity
        
        # Mass balance
        feed_mass = feed.mass_flow
        
        reformate_mass = feed_mass * (1 - H2_yield_wt - gas_yield_wt)
        H2_produced = feed_mass * H2_yield_wt
        gas_produced = feed_mass * gas_yield_wt
        
        # Create reformate product stream
        reformate = feed.copy()
        reformate.from_unit = self.unit_id
        reformate.id = f"{feed.id}_reformate"
        reformate.name = "Reformate"
        reformate.mass_flow = reformate_mass
        
        # Update density based on aromatics increase
        reformate.density = feed.density * (1 + 0.15 * severity)
        reformate.vol_flow = reformate.mass_flow / reformate.density
        
        # Estimate composition changes
        # Aromatics increase, naphthenes decrease
        reformate.naphtha_wt *= reformate_yield_vol
        
        # Create H2 product stream
        H2_product = Stream(
            id=f"h2_from_{self.unit_id}",
            name="Reformer H2",
            from_unit=self.unit_id,
            to_unit="h2_network",
            mass_flow=H2_produced,
            temperature=self.temperature - 50,  # Cooled after separation
            pressure=self.pressure,
            density=0.09,  # kg/m³ at STP approx
            phase='gas',
            h2_mol_pct=95.0  # High purity after separation
        )
        
        # Create offgas stream (light ends)
        offgas = Stream(
            id=f"offgas_from_{self.unit_id}",
            name="Reformer Offgas",
            from_unit=self.unit_id,
            to_unit="gas_plant",
            mass_flow=gas_produced,
            temperature=40.0,
            pressure=15.0,
            density=2.5,
            phase='gas',
            gas_wt=1.0
        )
        
        # Energy balance - endothermic heat duty
        # Approximate: 200-300 kWh/m³ feed
        feed_vol_m3h = feed.vol_flow if feed.vol_flow > 0 else feed.mass_flow / 800
        heat_duty_MW = feed_vol_m3h * 0.25 / 3.6  # Rough estimate
        
        # Store KPIs
        self.kpis = [
            UnitKPI(name="Average Temperature", value=self.temperature, unit="°C"),
            UnitKPI(name="Pressure", value=self.pressure, unit="bar"),
            UnitKPI(name="Severity", value=severity, unit="-"),
            UnitKPI(name="Product RON", value=RON, unit="RON"),
            UnitKPI(name="Reformate Yield", value=reformate_yield_vol*100, unit="vol%"),
            UnitKPI(name="H2 Production", value=H2_produced, unit="t/h"),
            UnitKPI(name="H2/HC Ratio", value=self.H2HC_ratio, unit="mol/mol"),
            UnitKPI(name="Heat Duty", value=heat_duty_MW, unit="MW")
        ]
        
        # Check alarms
        alarm_vars = {
            'temperature': self.temperature,
            'pressure': self.pressure,
            'H2HC_ratio': self.H2HC_ratio,
            'RON': RON
        }
        
        # Low H2/HC ratio is dangerous (coking risk)
        if self.H2HC_ratio < self.config.min_H2HC_ratio:
            alarm_vars['low_H2HC'] = True
        
        self.check_alarms(alarm_vars)
        
        return {
            reformate.id: reformate,
            H2_product.id: H2_product,
            offgas.id: offgas
        }
    
    def set_operating_conditions(self, temperature: Optional[float] = None,
                                pressure: Optional[float] = None,
                                H2HC_ratio: Optional[float] = None):
        """Update operating conditions"""
        if temperature is not None:
            self.temperature = temperature
        if pressure is not None:
            self.pressure = pressure
        if H2HC_ratio is not None:
            self.H2HC_ratio = H2HC_ratio
    
    @property
    def severity(self) -> float:
        """Calculate current severity"""
        return ((self.temperature - 490) / 50 + 
               (10.5 - self.pressure) / 10)

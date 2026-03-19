"""
Isomerization Unit Model
Converts light naphtha to high-octane isomerate
"""
from dataclasses import dataclass
from typing import Dict, Optional
import math

from backend.core.base_unit import UnitModel, UnitKPI
from backend.core.stream import Stream


@dataclass
class IsomConfig:
    """Configuration for isomerization unit"""
    reactor_volume: float = 30.0  # m³
    design_temperature: float = 160.0  # °C
    design_pressure: float = 25.0  # bar
    catalyst_activity: float = 1.0
    
    # Kinetic parameters
    k0_isom: float = 5.0e5  # Pre-exponential factor
    Ea_isom: float = 70000  # Activation energy J/mol
    
    # Equilibrium RON correlation
    RON_eq_base: float = 88.0
    RON_eq_temp_coeff: float = 8.0
    RON_eq_temp_ref: float = 30.0
    
    # DIH (Di-isopentyl hexane) recycle
    dih_recycle: bool = True
    dih_separation_efficiency: float = 0.85


class Isomerization(UnitModel):
    """
    Isomerization model for light naphtha
    
    RON_out = RON_feed + (RON_equilibrium - RON_feed) × (1 - exp(-k×τ))
    RON_equilibrium = f(T) = 88 + 8 × exp(-(T-150)/30)
    
    DIH recycle improves octane by separating and recycling n-hexane
    """
    
    def __init__(self, unit_id: str, config: IsomConfig):
        super().__init__(unit_id, "Isomerization")
        self.config = config
        self.temperature = config.design_temperature
        self.pressure = config.design_pressure
        self.LHSV = 2.0  # Liquid hourly space velocity
    
    def calculate(self, inlet_streams: Dict[str, Stream]) -> Dict[str, Stream]:
        """Calculate isomerization performance"""
        
        if not inlet_streams:
            return {}
        
        # Get light naphtha feed
        feed = None
        H2_feed = None
        
        for stream in inlet_streams.values():
            if 'H2' not in stream.name.upper() and stream.to_unit == self.unit_id:
                feed = stream
            elif 'H2' in stream.name.upper():
                H2_feed = stream
        
        if not feed:
            feed = list(inlet_streams.values())[0]
        
        # Feed properties (light naphtha typically RON 60-70)
        RON_feed = 65.0  # Assume typical light SR naphtha
        
        # Calculate residence time
        vol_flow_m3h = feed.vol_flow if feed.vol_flow > 0 else feed.mass_flow / max(feed.density, 1)
        tau = self.config.reactor_volume / max(vol_flow_m3h, 0.01)
        self.LHSV = vol_flow_m3h / max(self.config.reactor_volume, 0.01)
        
        # Temperature in Kelvin
        T_K = self.temperature + 273.15
        
        # Rate constant with Arrhenius dependence
        k_isom = (self.config.k0_isom * 
                 math.exp(-self.config.Ea_isom / (8.314 * T_K)) *
                 self.config.catalyst_activity)
        
        # Equilibrium RON at this temperature
        RON_eq = (self.config.RON_eq_base + 
                 self.config.RON_eq_temp_coeff * math.exp(-(self.temperature - 150) / 30))
        
        # Actual RON achieved
        conversion = 1.0 - math.exp(-k_isom * tau)
        RON_out = RON_feed + (RON_eq - RON_feed) * conversion
        
        # Yield (very high, minimal cracking)
        isomerate_yield = 0.98  # 2% loss to light ends
        
        # Mass balance
        feed_mass = feed.mass_flow
        isomerate_mass = feed_mass * isomerate_yield
        light_ends_mass = feed_mass * (1 - isomerate_yield)
        
        # Create isomerate product
        isomerate = feed.copy()
        isomerate.from_unit = self.unit_id
        isomerate.id = f"{feed.id}_isomerate"
        isomerate.name = "Isomerate"
        isomerate.mass_flow = isomerate_mass
        isomerate.vol_flow = isomerate_mass / 700  # Similar density to feed
        
        # Store RON as a property (would need to add to Stream class for full implementation)
        # For now, track in KPIs
        
        # Create light ends stream
        light_ends = None
        if light_ends_mass > 0.01:
            light_ends = Stream(
                id=f"lights_from_{self.unit_id}",
                name="Isom Light Ends",
                from_unit=self.unit_id,
                to_unit="gas_plant",
                mass_flow=light_ends_mass,
                temperature=40.0,
                pressure=15.0,
                density=2.0,
                phase='gas',
                gas_wt=1.0
            )
        
        # H2 consumption is minimal (only saturation of any olefins)
        H2_consumed = feed_mass * 0.0005  # ~0.05 wt%
        
        # DIH recycle benefit (if enabled)
        dih_benefit = 0.0
        if self.config.dih_recycle:
            # Separating n-hexane and recycling gives ~2-3 RON improvement
            dih_benefit = 2.5 * self.config.dih_separation_efficiency
            RON_out += dih_benefit
        
        # Store KPIs
        self.kpis = [
            UnitKPI(name="Temperature", value=self.temperature, unit="°C"),
            UnitKPI(name="Pressure", value=self.pressure, unit="bar"),
            UnitKPI(name="LHSV", value=self.LHSV, unit="h⁻¹"),
            UnitKPI(name="Feed RON", value=RON_feed, unit="RON"),
            UnitKPI(name="Product RON", value=RON_out, unit="RON"),
            UnitKPI(name="RON Gain", value=RON_out - RON_feed, unit="RON"),
            UnitKPI(name="Isomerate Yield", value=isomerate_yield*100, unit="wt%"),
            UnitKPI(name="DIH Benefit", value=dih_benefit, unit="RON")
        ]
        
        # Check alarms
        alarm_vars = {
            'temperature': self.temperature,
            'pressure': self.pressure
        }
        
        self.check_alarms(alarm_vars)
        
        # Return products
        result = {isomerate.id: isomerate}
        if light_ends:
            result[light_ends.id] = light_ends
        
        # Handle H2 stream if present
        if H2_feed:
            H2_out = H2_feed.copy()
            H2_out.from_unit = self.unit_id
            H2_out.id = f"{H2_feed.id}_out"
            H2_out.name = f"{H2_feed.name}_out"
            
            if H2_out.mass_flow > H2_consumed:
                H2_out.mass_flow -= H2_consumed
            
            result[H2_out.id] = H2_out
        
        return result
    
    def set_operating_conditions(self, temperature: Optional[float] = None,
                                pressure: Optional[float] = None):
        """Update operating conditions"""
        if temperature is not None:
            self.temperature = temperature
        if pressure is not None:
            self.pressure = pressure
    
    def update_catalyst_activity(self, activity: float):
        """Update catalyst activity"""
        self.config.catalyst_activity = max(0.0, min(1.0, activity))

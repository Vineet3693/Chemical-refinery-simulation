"""
Hydrotreater Units - NHT, DHT, Kero Hydrotreater
HDS and HDN kinetics with hydrogen consumption
"""
from dataclasses import dataclass
from typing import Dict, Optional
import math

from backend.core.base_unit import UnitModel, UnitKPI
from backend.core.stream import Stream


@dataclass
class HydrotreaterConfig:
    """Configuration for hydrotreater unit"""
    unit_type: str  # 'NHT', 'DHT', 'KERO'
    reactor_volume: float  # m³
    catalyst_activity: float = 1.0  # 0-1, fresh = 1.0
    design_LHSV: float = 2.0  # Liquid hourly space velocity h⁻¹
    design_H2_partial_pressure: float = 30.0  # bar
    design_temperature: float = 350.0  # °C
    
    # Kinetic parameters for HDS
    k0_HDS: float = 1.5e6  # Pre-exponential factor
    Ea_HDS: float = 85000  # Activation energy J/mol
    
    # Kinetic parameters for HDN
    k0_HDN: float = 8.0e5
    Ea_HDN: float = 95000
    
    # Reaction order
    n_HDS: float = 1.5
    n_HDN: float = 1.0
    
    # H2 consumption factors (wt% per wt% S or N removed)
    H2_per_S: float = 0.03
    H2_per_N: float = 0.05


class Hydrotreater(UnitModel):
    """
    Hydrotreater model for naphtha, diesel, and kerosene
    
    HDS kinetics: S_out = [S_in^(1-n) - (1-n) × k × τ]^(1/(1-n))
    HDN kinetics: N_out = N_in × exp(-k × τ)
    
    H2 consumption based on S and N removal
    """
    
    def __init__(self, unit_id: str, config: HydrotreaterConfig):
        super().__init__(unit_id, "Hydrotreater")
        self.config = config
        self.temperature = config.design_temperature
        self.H2_partial_pressure = config.design_H2_partial_pressure
        self.LHSV = config.design_LHSV
    
    def calculate(self, inlet_streams: Dict[str, Stream]) -> Dict[str, Stream]:
        """Calculate hydrotreater performance"""
        
        if not inlet_streams:
            return {}
        
        # Get feed stream
        feed = None
        H2_feed = None
        
        for stream in inlet_streams.values():
            if 'H2' not in stream.name.upper() and stream.to_unit == self.unit_id:
                feed = stream
            elif 'H2' in stream.name.upper():
                H2_feed = stream
        
        if not feed:
            feed = list(inlet_streams.values())[0]
        
        # Copy feed to create product stream
        product = feed.copy()
        product.from_unit = self.unit_id
        product.id = f"{feed.id}_treated"
        product.name = f"{feed.name}_treated"
        
        # Calculate residence time
        vol_flow_m3h = feed.vol_flow if feed.vol_flow > 0 else feed.mass_flow / max(feed.density, 1)
        tau = self.config.reactor_volume / max(vol_flow_m3h, 0.01)  # hours
        
        # Adjust for actual LHSV
        actual_LHSV = vol_flow_m3h / max(self.config.reactor_volume, 0.01)
        self.LHSV = actual_LHSV
        
        # Temperature in Kelvin
        T_K = self.temperature + 273.15
        T_ref = self.config.design_temperature + 273.15
        
        # Rate constants with Arrhenius temperature dependence
        k_HDS = (self.config.k0_HDS * 
                 math.exp(-self.config.Ea_HDS / (8.314 * T_K)) *
                 (self.H2_partial_pressure / self.config.design_H2_partial_pressure) ** 0.5 *
                 self.config.catalyst_activity)
        
        k_HDN = (self.config.k0_HDN * 
                 math.exp(-self.config.Ea_HDN / (8.314 * T_K)) *
                 self.config.catalyst_activity)
        
        # HDS calculation
        S_in = feed.sulfur_ppm / 1e6  # Convert to wt fraction
        if S_in > 0 and self.config.n_HDS != 1:
            term = S_in ** (1 - self.config.n_HDS) - (1 - self.config.n_HDS) * k_HDS * tau
            if term > 0:
                S_out = term ** (1 / (1 - self.config.n_HDS))
            else:
                S_out = 0
        else:
            S_out = S_in * math.exp(-k_HDS * tau)
        
        S_out_ppm = S_out * 1e6
        
        # HDN calculation
        N_in = feed.nitrogen_ppm / 1e6
        N_out = N_in * math.exp(-k_HDN * tau)
        N_out_ppm = N_out * 1e6
        
        # Update product stream
        product.sulfur_ppm = S_out_ppm
        product.nitrogen_ppm = N_out_ppm
        
        # H2 consumption
        S_removed = S_in - S_out
        N_removed = N_in - N_out
        
        H2_consumed_wt = (S_removed * self.config.H2_per_S + 
                         N_removed * self.config.H2_per_N)
        
        # Update product composition slightly (H2 addition is minimal)
        # In reality, H2 adds to the stream but we'll keep mass balance simple
        
        # For diesel/kerosene, check product specs
        spec_violations = []
        
        if self.config.unit_type == 'DHT':
            # BS-VI diesel spec: S ≤ 10 ppm
            if S_out_ppm > 10:
                spec_violations.append(f"Sulfur {S_out_ppm:.1f} ppm > 10 ppm (BS-VI)")
        elif self.config.unit_type == 'KERO':
            # Jet fuel spec: S ≤ 3000 ppm (typically much lower in practice)
            if S_out_ppm > 3000:
                spec_violations.append(f"Sulfur {S_out_ppm:.1f} ppm > 3000 ppm (Jet A-1)")
        elif self.config.unit_type == 'NHT':
            # Naphtha for reformer: S < 0.5 ppm typically
            if S_out_ppm > 0.5:
                spec_violations.append(f"Sulfur {S_out_ppm:.3f} ppm > 0.5 ppm (Reformer feed)")
        
        # Store KPIs
        self.kpis = [
            UnitKPI(name="Temperature", value=self.temperature, unit="°C"),
            UnitKPI(name="LHSV", value=actual_LHSV, unit="h⁻¹"),
            UnitKPI(name="H2 Partial Pressure", value=self.H2_partial_pressure, unit="bar"),
            UnitKPI(name="Sulfur Removal", value=(1 - S_out/S_in)*100 if S_in > 0 else 0, unit="%"),
            UnitKPI(name="Nitrogen Removal", value=(1 - N_out/N_in)*100 if N_in > 0 else 0, unit="%"),
            UnitKPI(name="Product Sulfur", value=S_out_ppm, unit="ppm"),
            UnitKPI(name="Product Nitrogen", value=N_out_ppm, unit="ppm"),
            UnitKPI(name="H2 Consumed", value=H2_consumed_wt * feed.mass_flow, unit="t/h")
        ]
        
        # Check alarms
        alarm_vars = {
            'temperature': self.temperature,
            'product_sulfur': S_out_ppm,
            'LHSV': actual_LHSV
        }
        
        if spec_violations:
            alarm_vars['spec_violation'] = True
        
        self.check_alarms(alarm_vars)
        
        # Create H2 outlet stream if H2 feed exists
        result = {product.id: product}
        
        if H2_feed:
            H2_out = H2_feed.copy()
            H2_out.from_unit = self.unit_id
            H2_out.id = f"{H2_feed.id}_out"
            H2_out.name = f"{H2_feed.name}_out"
            
            # Reduce H2 flow by consumption
            H2_consumed_mass = H2_consumed_wt * feed.mass_flow
            if H2_out.mass_flow > H2_consumed_mass:
                H2_out.mass_flow -= H2_consumed_mass
            
            result[H2_out.id] = H2_out
        
        return result
    
    def set_operating_conditions(self, temperature: Optional[float] = None,
                                H2_partial_pressure: Optional[float] = None,
                                LHSV: Optional[float] = None):
        """Update operating conditions"""
        if temperature is not None:
            self.temperature = temperature
        if H2_partial_pressure is not None:
            self.H2_partial_pressure = H2_partial_pressure
        if LHSV is not None:
            self.LHSV = LHSV
    
    def update_catalyst_activity(self, activity: float):
        """Update catalyst activity (deactivation over time)"""
        self.config.catalyst_activity = max(0.0, min(1.0, activity))

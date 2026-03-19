"""
Delayed Coker Model - Thermal Cracking
Produces coke, naphtha, LCGO, HCGO, and gas
"""
from dataclasses import dataclass
from typing import Dict, Optional
import math

from backend.core.base_unit import UnitModel, UnitKPI
from backend.core.stream import Stream


@dataclass
class CokerConfig:
    """Configuration for delayed coker"""
    num_drums: int = 2
    drum_volume: float = 150.0  # m³ per drum
    design_temperature: float = 500.0  # °C furnace outlet
    design_pressure: float = 2.5  # bar drum pressure
    cycle_time_hours: float = 30.0  # Total cycle: fill+steam+quench+cut
    
    # Yield correlations (Bauge)
    coke_yield_factor: float = 1.6  # × Conradson Carbon Residue
    base_gas_yield: float = 0.08
    temp_gas_factor: float = 0.12
    
    # Product split ratios (naphtha:LCGO:HCGO)
    product_split: tuple = (0.12, 0.18, 0.25)


class DelayedCoker(UnitModel):
    """
    Delayed Coking model
    
    Coke yield = 1.6 × CCR (Conradson Carbon Residue)
    Gas yield = 0.08 + 0.12 × (T_furnace - 490)/20
    Liquid split: Naphtha 12%, LCGO 18%, HCGO 25% (of liquid)
    
    Drum cycle: 16h fill + 2h steam + 6h quench + 6h cut = 30h
    """
    
    def __init__(self, unit_id: str, config: CokerConfig):
        super().__init__(unit_id, "Delayed Coker")
        self.config = config
        self.temperature = config.design_temperature
        self.pressure = config.design_pressure
        self.cycle_position = 0.0  # 0-1 through cycle
        self.active_drum = 0  # Which drum is filling (0 or 1)
    
    def calculate(self, inlet_streams: Dict[str, Stream]) -> Dict[str, Stream]:
        """Calculate coker performance"""
        
        if not inlet_streams:
            return {}
        
        # Get vacuum residue feed
        feed = None
        for stream in inlet_streams.values():
            if stream.to_unit == self.unit_id:
                feed = stream
                break
        
        if not feed:
            feed = list(inlet_streams.values())[0]
        
        # Estimate CCR from residue properties (simplified)
        # Typical VR has CCR 15-25 wt%
        CCR = 0.20  # Assume 20%
        
        # Calculate yields
        coke_yield = self.config.coke_yield_factor * CCR
        gas_yield = (self.config.base_gas_yield + 
                    self.config.temp_gas_factor * (self.temperature - 490) / 20)
        
        liquid_yield = 1.0 - coke_yield - gas_yield
        
        # Product split from liquid
        naphtha_yield = liquid_yield * self.config.product_split[0]
        lcgo_yield = liquid_yield * self.config.product_split[1]
        hcgo_yield = liquid_yield * self.config.product_split[2]
        
        # Mass balance
        feed_mass = feed.mass_flow
        
        coke_mass = feed_mass * coke_yield
        gas_mass = feed_mass * gas_yield
        naphtha_mass = feed_mass * naphtha_yield
        lcgo_mass = feed_mass * lcgo_yield
        hcgo_mass = feed_mass * hcgo_yield
        
        # Create product streams
        products = {}
        
        # Coke (solid)
        coke_stream = Stream(
            id=f"coke_from_{self.unit_id}",
            name="Petroleum Coke",
            from_unit=self.unit_id,
            to_unit="coke_storage",
            mass_flow=coke_mass,
            temperature=400.0,
            pressure=1.0,
            density=1200.0,
            phase='solid'
        )
        products[coke_stream.id] = coke_stream
        
        # Coker gas
        coker_gas = Stream(
            id=f"gas_from_{self.unit_id}",
            name="Coker Gas",
            from_unit=self.unit_id,
            to_unit="gas_plant",
            mass_flow=gas_mass,
            temperature=40.0,
            pressure=15.0,
            density=2.0,
            phase='gas',
            gas_wt=1.0
        )
        products[coker_gas.id] = coker_gas
        
        # Coker naphtha
        coker_naphtha = feed.copy()
        coker_naphtha.from_unit = self.unit_id
        coker_naphtha.id = f"naphtha_from_{self.unit_id}"
        coker_naphtha.name = "Coker Naphtha"
        coker_naphtha.mass_flow = naphtha_mass
        coker_naphtha.naphtha_wt = 1.0
        coker_naphtha.vol_flow = naphtha_mass / 700  # Lighter than feed
        products[coker_naphtha.id] = coker_naphtha
        
        # LCGO (Light Coker Gas Oil)
        lcgo = feed.copy()
        lcgo.from_unit = self.unit_id
        lcgo.id = f"lcgo_from_{self.unit_id}"
        lcgo.name = "LCGO"
        lcgo.mass_flow = lcgo_mass
        lcgo.diesel_wt = 1.0
        lcgo.vol_flow = lcgo_mass / 850
        products[lcgo.id] = lcgo
        
        # HCGO (Heavy Coker Gas Oil) - typically FCC or HCU feed
        hcgo = feed.copy()
        hcgo.from_unit = self.unit_id
        hcgo.id = f"hcgo_from_{self.unit_id}"
        hcgo.name = "HCGO"
        hcgo.mass_flow = hcgo_mass
        hcgo.vgo_wt = 1.0
        hcgo.vol_flow = hcgo_mass / 900
        products[hcgo.id] = hcgo
        
        # Furnace duty (endothermic cracking)
        # Approximate: 50-70 kWh/t feed
        furnace_duty_MW = feed_mass * 0.06 / 3.6
        
        # Update cycle position
        self.cycle_position += 1.0 / (self.config.cycle_time_hours * 3600)  # per second
        if self.cycle_position >= 1.0:
            self.cycle_position = 0.0
            self.active_drum = 1 - self.active_drum  # Switch drums
        
        # Store KPIs
        self.kpis = [
            UnitKPI(name="Furnace Temperature", value=self.temperature, unit="°C"),
            UnitKPI(name="Drum Pressure", value=self.pressure, unit="bar"),
            UnitKPI(name="Coke Yield", value=coke_yield*100, unit="wt%"),
            UnitKPI(name="Gas Yield", value=gas_yield*100, unit="wt%"),
            UnitKPI(name="Liquid Yield", value=liquid_yield*100, unit="wt%"),
            UnitKPI(name="Cycle Position", value=self.cycle_position*100, unit="%"),
            UnitKPI(name="Active Drum", value=self.active_drum + 1, unit="#"),
            UnitKPI(name="Furnace Duty", value=furnace_duty_MW, unit="MW")
        ]
        
        # Check alarms
        alarm_vars = {
            'temperature': self.temperature,
            'pressure': self.pressure
        }
        
        self.check_alarms(alarm_vars)
        
        return products
    
    def set_operating_conditions(self, temperature: Optional[float] = None,
                                pressure: Optional[float] = None):
        """Update operating conditions"""
        if temperature is not None:
            self.temperature = temperature
        if pressure is not None:
            self.pressure = pressure

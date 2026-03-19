"""
ChemRAG Refinery Simulator - Gas Plant Unit Model
LPG and Fuel Gas Separation from FCC/CDU wet gas
"""
from typing import Dict
from backend.core.base_unit import UnitModel, UnitConfig
from backend.core.stream import Stream


class GasPlantConfig(UnitConfig):
    """Configuration for Gas Plant"""
    c3_recovery: float = 0.95  # Propane recovery fraction
    ic4_split: float = 0.50   # iC4 split to LPG
    nc4_split: float = 0.30   # nC4 split to LPG
    c5_plus_recovery: float = 0.98


class GasPlant(UnitModel):
    """
    Gas Plant - Separates wet gas into LPG, fuel gas, and gasoline blendstock
    
    Process: Compression → Amine treating → Drying → Cryogenic separation
    Products: Fuel gas (C1-C2), LPG (C3-C4), Natural gasoline (C5+)
    """
    
    def __init__(self, config: GasPlantConfig):
        super().__init__("GasPlant", config)
        self.config: GasPlantConfig = config
        
    def simulate(self, feed: Stream) -> Dict[str, Stream]:
        """Run gas plant simulation"""
        self._check_input(feed)
        
        feed_mass = feed.mass_flow
        
        # Simplified composition split (typical FCC wet gas)
        # Assume feed composition: C1=15%, C2=10%, C3=20%, iC4=8%, nC4=7%, C5+=40%
        y_c1 = 0.15
        y_c2 = 0.10
        y_c3 = 0.20
        y_ic4 = 0.08
        y_nc4 = 0.07
        y_c5plus = 0.40
        
        # Fuel gas: all C1 + all C2 + small amount of C3
        fuel_gas_yield = (y_c1 + y_c2 + 0.05 * y_c3) * feed_mass
        
        # LPG: recovered C3 + split C4s
        lpg_yield = (self.config.c3_recovery * y_c3 + 
                    self.config.ic4_split * y_ic4 + 
                    self.config.nc4_split * y_nc4) * feed_mass
        
        # Natural gasoline (C5+): goes to gasoline blending
        natgas_yield = self.config.c5_plus_recovery * y_c5plus * feed_mass
        
        # Losses
        losses = feed_mass - fuel_gas_yield - lpg_yield - natgas_yield
        
        products = {}
        
        # Fuel gas
        products['fuel_gas'] = Stream.from_feed(
            feed, f"{self.name}_fuel_gas",
            mass_flow=fuel_gas_yield,
            extra={'phase': 'gas', 'heating_value_mj_kg': 50}
        )
        
        # LPG
        products['lpg'] = Stream.from_feed(
            feed, f"{self.name}_lpg",
            mass_flow=lpg_yield,
            temperature=40,
            extra={
                'phase': 'liquid',
                'vapor_pressure_bar': 12,
                'c3_content_pct': 60
            }
        )
        
        # Natural gasoline
        products['natgas'] = Stream.from_feed(
            feed, f"{self.name}_natgas",
            mass_flow=natgas_yield,
            temperature=50,
            extra={'phase': 'liquid', 'ron': 85}
        )
        
        self.kpis = {
            'fuel_gas_t_h': round(fuel_gas_yield, 2),
            'lpg_t_h': round(lpg_yield, 2),
            'natgas_t_h': round(natgas_yield, 2),
            'c3_recovery_pct': round(self.config.c3_recovery * 100, 1)
        }
        
        return products
    
    def get_alarm_limits(self) -> Dict[str, Dict[str, float]]:
        return {}

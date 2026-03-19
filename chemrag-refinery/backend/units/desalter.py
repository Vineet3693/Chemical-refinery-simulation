"""
ChemRAG Refinery Simulator - Electrostatic Desalter
Removes salt and water from crude oil using electrostatic coalescence.
"""
from typing import List, Dict, Any, Tuple
from backend.core.stream import Stream, Phase
from backend.core.base_unit import UnitModel


class Desalter(UnitModel):
    """
    Electrostatic desalter model.
    
    Removes salts and water from crude oil by:
    1. Mixing crude with wash water
    2. Applying high-voltage electric field to coalesce water droplets
    3. Settling and separating brine from desalted crude
    
    Key equations:
    - salt_out = salt_in × (1 − efficiency)
    - brine_flow = feed × wash_water_ratio × separation_efficiency
    """
    
    def __init__(self, capacity: float = 500.0):
        super().__init__(
            unit_id="desalter",
            name="Electrostatic Desalter",
            capacity=capacity,
            design_limits={
                'temperature': {'min': 90, 'max': 150, 'soft_max': 130, 'hard_max': 150},
                'pressure': {'min': 1.0, 'max': 4.0, 'soft_max': 3.0, 'hard_max': 4.0},
                'wash_water_ratio': {'min': 0.02, 'max': 0.15, 'soft_max': 0.10},
                'voltage_kv': {'min': 10, 'max': 35, 'soft_max': 30, 'hard_max': 35},
            }
        )
        # Default operating conditions
        self.operating_conditions = {
            'temperature': 120.0,  # °C
            'pressure': 2.0,       # bar
            'wash_water_ratio': 0.05,  # wt% of crude
            'voltage_kv': 25.0,    # kV
        }
        
    def simulate(self, inlet_streams: List[Stream]) -> Tuple[List[Stream], Dict[str, Any]]:
        """
        Simulate desalter performance.
        
        Args:
            inlet_streams: [crude_feed, wash_water]
            
        Returns:
            (outlet_streams, kpis)
        """
        if len(inlet_streams) < 1:
            raise ValueError("Desalter requires at least crude feed stream")
        
        crude_feed = inlet_streams[0]
        wash_water = inlet_streams[1] if len(inlet_streams) > 1 else None
        
        # Operating conditions
        T = self.operating_conditions.get('temperature', 120.0)
        P = self.operating_conditions.get('pressure', 2.0)
        wash_ratio = self.operating_conditions.get('wash_water_ratio', 0.05)
        voltage = self.operating_conditions.get('voltage_kv', 25.0)
        
        # Desalter efficiency depends on temperature and voltage
        # Higher T and V improve separation
        temp_factor = min(1.0, (T - 90) / 60)  # 0 at 90°C, 1 at 150°C
        voltage_factor = min(1.0, voltage / 30)  # 0 at 0kV, 1 at 30kV
        base_efficiency = 0.95  # 95% salt removal at optimal conditions
        efficiency = base_efficiency * (0.7 + 0.3 * temp_factor) * (0.8 + 0.2 * voltage_factor)
        
        # Salt removal
        salt_in = crude_feed.sulfur_wt * 0.1  # Approximate salt from sulfur
        salt_out = salt_in * (1 - efficiency)
        
        # Water removal (assume 90-99% of water removed)
        water_removal_eff = 0.95 * (0.8 + 0.2 * temp_factor)
        
        # Create desalted crude stream
        desalted_crude = crude_feed.copy()
        desalted_crude.id = f"{crude_feed.id}_desalted"
        desalted_crude.name = f"{crude_feed.name}_desalted"
        desalted_crude.from_unit = "desalter"
        desalted_crude.to_unit = "preheat_train"
        desalted_crude.temperature = T
        desalted_crude.pressure = P
        desalted_crude.sulfur_wt = salt_out * 10  # Convert back to ppm sulfur equivalent
        
        # Small mass loss due to water/salt removal
        water_in_crude = crude_feed.user_data.get('water_content', 0.01)  # Assume 1% water
        water_removed = water_in_crude * crude_feed.mass_flow * water_removal_eff
        mass_loss = water_removed + (salt_in - salt_out) * crude_feed.mass_flow / 1e6
        
        desalted_crude.mass_flow = max(0, crude_feed.mass_flow - mass_loss)
        
        # Create brine stream
        wash_water_flow = crude_feed.mass_flow * wash_ratio
        if wash_water:
            wash_water_flow = wash_water.mass_flow
            
        brine_flow = water_removed + wash_water_flow * 0.98  # 98% of wash water exits as brine
        
        brine = Stream(
            id="desalter_brine",
            name="Desalter Brine",
            from_unit="desalter",
            to_unit="sws",
            mass_flow=brine_flow,
            temperature=T - 5,
            pressure=P,
            phase=Phase.LIQUID,
            sulfur_wt=salt_out * 1000,  # High sulfur in brine
            user_data={'salt_content': salt_out, 'oil_content': 0.001}  # 1000 ppm oil in brine
        )
        
        # Calculate KPIs
        loading = self.get_loading_pct(crude_feed.mass_flow)
        salt_removal_pct = efficiency * 100
        water_removal_pct = water_removal_eff * 100
        
        self.kpis = {
            'loading_pct': loading,
            'salt_removal_pct': salt_removal_pct,
            'water_removal_pct': water_removal_pct,
            'brine_flow_t_h': brine_flow,
            'wash_water_rate_t_h': wash_water_flow,
            'temperature_C': T,
            'pressure_bar': P,
            'voltage_kv': voltage,
        }
        
        self.status = "running"
        
        return [desalted_crude, brine], self.kpis

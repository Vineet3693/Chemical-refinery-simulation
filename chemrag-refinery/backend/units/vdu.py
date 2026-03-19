"""
ChemRAG Refinery Simulator - Vacuum Distillation Unit (VDU)
Further separates atmospheric residue under vacuum conditions.
"""
from typing import List, Dict, Any, Tuple
from backend.core.stream import Stream, Phase
from backend.core.base_unit import UnitModel


class VDU(UnitModel):
    """
    Vacuum Distillation Unit.
    
    Separates atmospheric residue into:
    - Light VGO (LVGO)
    - Heavy VGO (HVGO)  
    - Vacuum residue
    
    Uses Cox chart for pressure-corrected temperatures.
    """
    
    def __init__(self, capacity: float = 200.0):
        super().__init__(
            unit_id="vdu",
            name="Vacuum Distillation Unit",
            capacity=capacity,
            design_limits={
                'furnace_temperature': {'min': 380, 'max': 430, 'soft_max': 415, 'hard_max': 430},
                'top_pressure': {'min': 0.01, 'max': 0.1, 'soft_max': 0.05, 'hard_max': 0.1},
                'bottom_pressure': {'min': 0.02, 'max': 0.15, 'soft_max': 0.08},
                'steam_stripping': {'min': 0.5, 'max': 5.0, 'soft_max': 3.0},
            }
        )
        self.operating_conditions = {
            'furnace_temperature': 405.0,  # °C
            'top_pressure': 0.03,          # bar absolute (~22 mmHg)
            'bottom_pressure': 0.05,       # bar
            'steam_stripping_t_h': 2.0,    # Steam rate
        }
        
    def _cox_correction(self, T_atm: float, P_vacuum: float) -> float:
        """
        Convert atmospheric boiling point to vacuum equivalent.
        Cox chart correlation: T_vac = T_atm × (P_vac/760)^0.38
        
        Args:
            T_atm: Temperature at atmospheric pressure (°C)
            P_vacuum: Vacuum pressure in mmHg
            
        Returns:
            Equivalent temperature at vacuum conditions
        """
        # Convert bar to mmHg
        P_mmhg = P_vacuum * 750.06
        # Cox chart exponent
        return (T_atm + 273.15) * (P_mmhg / 760.0) ** 0.38 - 273.15
    
    def simulate(self, inlet_streams: List[Stream]) -> Tuple[List[Stream], Dict[str, Any]]:
        """Simulate VDU separation."""
        if len(inlet_streams) < 1:
            raise ValueError("VDU requires atmospheric residue feed")
        
        ar_feed = inlet_streams[0]
        
        T_furnace = self.operating_conditions.get('furnace_temperature', 405.0)
        P_top = self.operating_conditions.get('top_pressure', 0.03)
        
        # Calculate effective cut temperatures under vacuum
        # At 0.03 bar (~22 mmHg), 540°C atm ≈ 380°C vac
        T_cut_lvgo = self._cox_correction(380, P_top)  # ~330°C
        T_cut_hvgo = self._cox_correction(540, P_top)  # ~380°C
        
        # Simplified yield model based on feed properties
        ccr = ar_feed.user_data.get('conradson_carbon', 15.0)
        
        # Yields depend on feed severity and vacuum level
        vacuum_factor = 0.05 / P_top  # Higher vacuum = more recovery
        lvgo_yield = 0.25 * vacuum_factor * (1 - ccr/20)
        hvgo_yield = 0.35 * vacuum_factor * (1 - ccr/20)
        residue_yield = 1.0 - lvgo_yield - hvgo_yield - 0.02  # 2% gas loss
        
        # Ensure non-negative
        lvgo_yield = max(0.05, min(0.35, lvgo_yield))
        hvgo_yield = max(0.10, min(0.45, hvgo_yield))
        residue_yield = max(0.30, 1.0 - lvgo_yield - hvgo_yield - 0.03)
        
        outlet_streams = []
        
        # LVGO stream
        lvgo_flow = ar_feed.mass_flow * lvgo_yield
        lvgo = Stream(
            id="vdu_lvgo",
            name="VDU Light VGO",
            from_unit="vdu",
            to_unit="hcu",
            mass_flow=lvgo_flow,
            temperature=T_cut_lvgo + 20,
            pressure=P_top + 0.02,
            phase=Phase.LIQUID,
            vgo_wt=1.0,
            api_gravity=28,
            density=880,
            sulfur_wt=ar_feed.sulfur_wt * 0.7,
            metals_ppm=ar_feed.metals_ppm * 0.3,
        )
        outlet_streams.append(lvgo)
        
        # HVGO stream
        hvgo_flow = ar_feed.mass_flow * hvgo_yield
        hvgo = Stream(
            id="vdu_hvgo",
            name="VDU Heavy VGO",
            from_unit="vdu",
            to_unit="fcc",
            mass_flow=hvgo_flow,
            temperature=T_cut_hvgo + 30,
            pressure=P_top + 0.03,
            phase=Phase.LIQUID,
            vgo_wt=1.0,
            api_gravity=20,
            density=920,
            sulfur_wt=ar_feed.sulfur_wt * 0.9,
            metals_ppm=ar_feed.metals_ppm * 0.6,
        )
        outlet_streams.append(hvgo)
        
        # Vacuum Residue
        vr_flow = ar_feed.mass_flow * residue_yield
        vr = Stream(
            id="vdu_vr",
            name="VDU Vacuum Residue",
            from_unit="vdu",
            to_unit="coker",
            mass_flow=vr_flow,
            temperature=T_furnace - 5,
            pressure=0.08,
            phase=Phase.LIQUID,
            residue_wt=1.0,
            api_gravity=2,
            density=1050,
            sulfur_wt=ar_feed.sulfur_wt * 1.5,
            metals_ppm=ar_feed.metals_ppm * 2.5,
            user_data={'conradson_carbon': ccr * 1.5}
        )
        outlet_streams.append(vr)
        
        # Steam ejector duty
        steam_duty = 0.5 * ar_feed.mass_flow ** 0.7  # MW approximation
        
        # Furnace duty
        cp_residue = 2.8
        delta_T = T_furnace - ar_feed.temperature
        furnace_duty = ar_feed.mass_flow * 1000 * cp_residue * delta_T / 3600
        
        loading = self.get_loading_pct(ar_feed.mass_flow)
        
        self.kpis = {
            'loading_pct': loading,
            'furnace_duty_MW': furnace_duty,
            'steam_ejector_duty_MW': steam_duty,
            'vacuum_level_mbar': P_top * 1000,
            'yield_lvgo': lvgo_yield * 100,
            'yield_hvgo': hvgo_yield * 100,
            'yield_vr': residue_yield * 100,
            'furnace_temperature_C': T_furnace,
            'top_pressure_bar': P_top,
        }
        
        self.status = "running"
        return outlet_streams, self.kpis

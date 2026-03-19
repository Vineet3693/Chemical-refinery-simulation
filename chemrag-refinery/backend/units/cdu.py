"""
ChemRAG Refinery Simulator - Atmospheric Distillation Unit (CDU)
Separates crude oil into fractions based on boiling point ranges.
"""
import math
from typing import List, Dict, Any, Tuple, Optional
from backend.core.stream import Stream, Phase
from backend.core.base_unit import UnitModel


class CDU(UnitModel):
    """
    Crude Distillation Unit (Atmospheric).
    
    Separates desalted crude into fractions:
    - Overhead gas/LPG
    - Light naphtha (IBP-70°C)
    - Heavy naphtha (70-180°C)
    - Kerosene/Jet fuel (180-240°C)
    - Diesel/LGO (240-340°C)
    - VGO/HGO (340-540°C)
    - Atmospheric residue (>540°C)
    
    Uses TBP curve interpolation with cut-point model.
    """
    
    def __init__(self, capacity: float = 500.0):
        super().__init__(
            unit_id="cdu",
            name="Crude Distillation Unit",
            capacity=capacity,
            design_limits={
                'furnace_temperature': {'min': 320, 'max': 380, 'soft_max': 365, 'hard_max': 380},
                'top_pressure': {'min': 0.5, 'max': 3.0, 'soft_max': 2.0, 'hard_max': 3.0},
                'bottom_pressure': {'min': 1.0, 'max': 4.0, 'soft_max': 3.0},
                'reflux_ratio': {'min': 0.5, 'max': 5.0, 'soft_max': 3.5},
                'overhead_temperature': {'min': 80, 'max': 150, 'soft_max': 120},
            }
        )
        # Default operating conditions
        self.operating_conditions = {
            'furnace_temperature': 360.0,  # °C at coil outlet
            'top_pressure': 1.5,           # bar
            'bottom_pressure': 2.5,        # bar
            'reflux_ratio': 2.0,           # reflux/distillate
            'overhead_temperature': 110.0, # °C
            'steam_stripping_t_h': 5.0,    # Steam injection rate
        }
        
    def _interpolate_tbp(self, tbp_curve: List[Dict], temperature: float) -> float:
        """
        Interpolate TBP curve to get cumulative volume % at given temperature.
        
        Args:
            tbp_curve: List of {T_celsius, cumulative_vol_pct}
            temperature: Temperature to interpolate
            
        Returns:
            Cumulative volume percentage at temperature
        """
        if not tbp_curve:
            return 0.0
            
        # Sort by temperature
        sorted_curve = sorted(tbp_curve, key=lambda x: x['T_celsius'])
        
        # Check bounds
        if temperature <= sorted_curve[0]['T_celsius']:
            return sorted_curve[0]['cumulative_vol_pct']
        if temperature >= sorted_curve[-1]['T_celsius']:
            return sorted_curve[-1]['cumulative_vol_pct']
        
        # Linear interpolation
        for i in range(len(sorted_curve) - 1):
            t1, v1 = sorted_curve[i]['T_celsius'], sorted_curve[i]['cumulative_vol_pct']
            t2, v2 = sorted_curve[i+1]['T_celsius'], sorted_curve[i+1]['cumulative_vol_pct']
            
            if t1 <= temperature <= t2:
                fraction = (temperature - t1) / (t2 - t1)
                return v1 + fraction * (v2 - v1)
        
        return 0.0
    
    def _calculate_cut_yield(self, tbp_curve: List[Dict], 
                             cut_start: float, cut_end: float,
                             api_gravity: float) -> float:
        """
        Calculate yield for a specific cut range.
        
        Args:
            tbp_curve: True Boiling Point curve
            cut_start: Start temperature of cut (°C)
            cut_end: End temperature of cut (°C)
            api_gravity: API gravity of crude for correction
            
        Returns:
            Weight fraction yield for this cut
        """
        # Get cumulative volumes at cut points
        vol_start = self._interpolate_tbp(tbp_curve, cut_start)
        vol_end = self._interpolate_tbp(tbp_curve, cut_end)
        
        # Volume difference
        vol_yield = vol_end - vol_start
        
        # Apply API-dependent correction factor
        # Heavier crudes (lower API) have slightly different separation efficiency
        api_correction = 1.0 + (35.0 - api_gravity) * 0.002
        
        # Convert volume to weight (approximate)
        # Assume average density difference between cuts
        wt_yield = vol_yield * api_correction * 0.98  # ~2% loss
        
        return max(0, wt_yield)
    
    def simulate(self, inlet_streams: List[Stream]) -> Tuple[List[Stream], Dict[str, Any]]:
        """
        Simulate CDU separation.
        
        Args:
            inlet_streams: [desalted_crude]
            
        Returns:
            (outlet_streams, kpis)
        """
        if len(inlet_streams) < 1:
            raise ValueError("CDU requires crude feed stream")
        
        crude_feed = inlet_streams[0]
        
        # Operating conditions
        T_furnace = self.operating_conditions.get('furnace_temperature', 360.0)
        P_top = self.operating_conditions.get('top_pressure', 1.5)
        reflux_ratio = self.operating_conditions.get('reflux_ratio', 2.0)
        T_overhead = self.operating_conditions.get('overhead_temperature', 110.0)
        
        # Get TBP curve from user_data or use default
        tbp_curve = crude_feed.user_data.get('tbp_curve', [
            {'T_celsius': 50, 'cumulative_vol_pct': 2.0},
            {'T_celsius': 100, 'cumulative_vol_pct': 8.0},
            {'T_celsius': 150, 'cumulative_vol_pct': 18.0},
            {'T_celsius': 200, 'cumulative_vol_pct': 28.0},
            {'T_celsius': 250, 'cumulative_vol_pct': 40.0},
            {'T_celsius': 300, 'cumulative_vol_pct': 52.0},
            {'T_celsius': 350, 'cumulative_vol_pct': 64.0},
            {'T_celsius': 400, 'cumulative_vol_pct': 74.0},
            {'T_celsius': 450, 'cumulative_vol_pct': 82.0},
            {'T_celsius': 500, 'cumulative_vol_pct': 88.0},
            {'T_celsius': 540, 'cumulative_vol_pct': 92.0},
            {'T_celsius': 600, 'cumulative_vol_pct': 98.0},
        ])
        
        # Define cut temperatures (°C)
        cuts = {
            'gas_lpg': (0, 40),      # IBP-40°C
            'lt_naphtha': (40, 70),   # 40-70°C
            'hv_naphtha': (70, 180),  # 70-180°C
            'kero': (180, 240),       # 180-240°C
            'diesel': (240, 340),     # 240-340°C
            'vgo': (340, 540),        # 340-540°C
            'residue': (540, 1000),   # >540°C
        }
        
        # Calculate yields for each cut
        yields = {}
        for cut_name, (t_start, t_end) in cuts.items():
            yields[cut_name] = self._calculate_cut_yield(
                tbp_curve, t_start, t_end, crude_feed.api_gravity
            )
        
        # Normalize yields to sum to 1.0
        total_yield = sum(yields.values())
        if total_yield > 0:
            for key in yields:
                yields[key] /= total_yield
        
        # Reflux ratio affects separation sharpness
        # Higher reflux = sharper separation but more energy
        separation_efficiency = min(1.0, 0.85 + reflux_ratio * 0.05)
        
        # Create product streams
        outlet_streams = []
        mass_balance = 0.0
        
        # Gas/LPG stream
        gas_lpg_flow = crude_feed.mass_flow * yields['gas_lpg']
        gas_lpg = Stream(
            id="cdu_overhead",
            name="CDU Overhead Gas/LPG",
            from_unit="cdu",
            to_unit="gas_plant",
            mass_flow=gas_lpg_flow,
            temperature=T_overhead,
            pressure=P_top,
            phase=Phase.GAS,
            gas_wt=0.4,
            lpg_wt=0.6,
            sulfur_wt=crude_feed.sulfur_wt * 0.3,  # Lighter fractions have less sulfur
        )
        outlet_streams.append(gas_lpg)
        mass_balance += gas_lpg_flow
        
        # Light naphtha
        lt_naphtha_flow = crude_feed.mass_flow * yields['lt_naphtha']
        lt_naphtha = Stream(
            id="cdu_lt_naphtha",
            name="CDU Light Naphtha",
            from_unit="cdu",
            to_unit="nht",
            mass_flow=lt_naphtha_flow,
            temperature=65,
            pressure=2.0,
            phase=Phase.LIQUID,
            lt_naphtha_wt=1.0,
            api_gravity=70,
            density=680,
            sulfur_wt=crude_feed.sulfur_wt * 0.5,
        )
        outlet_streams.append(lt_naphtha)
        mass_balance += lt_naphtha_flow
        
        # Heavy naphtha
        hv_naphtha_flow = crude_feed.mass_flow * yields['hv_naphtha']
        hv_naphtha = Stream(
            id="cdu_hv_naphtha",
            name="CDU Heavy Naphtha",
            from_unit="cdu",
            to_unit="reformer",
            mass_flow=hv_naphtha_flow,
            temperature=120,
            pressure=2.5,
            phase=Phase.LIQUID,
            hv_naphtha_wt=1.0,
            api_gravity=50,
            density=750,
            sulfur_wt=crude_feed.sulfur_wt * 0.7,
        )
        outlet_streams.append(hv_naphtha)
        mass_balance += hv_naphtha_flow
        
        # Kerosene/Jet fuel
        kero_flow = crude_feed.mass_flow * yields['kero']
        kero = Stream(
            id="cdu_kerosene",
            name="CDU Kerosene",
            from_unit="cdu",
            to_unit="kero_ht",
            mass_flow=kero_flow,
            temperature=200,
            pressure=2.0,
            phase=Phase.LIQUID,
            kero_wt=1.0,
            api_gravity=45,
            density=780,
            sulfur_wt=crude_feed.sulfur_wt * 0.9,
            user_data={'freeze_point': -45, 'smoke_point': 25}
        )
        outlet_streams.append(kero)
        mass_balance += kero_flow
        
        # Diesel
        diesel_flow = crude_feed.mass_flow * yields['diesel']
        diesel = Stream(
            id="cdu_diesel",
            name="CDU Diesel/LGO",
            from_unit="cdu",
            to_unit="dht",
            mass_flow=diesel_flow,
            temperature=280,
            pressure=2.5,
            phase=Phase.LIQUID,
            diesel_wt=1.0,
            api_gravity=35,
            density=840,
            sulfur_wt=crude_feed.sulfur_wt * 1.1,
            user_data={'cetane_number': 45}
        )
        outlet_streams.append(diesel)
        mass_balance += diesel_flow
        
        # VGO (Vacuum Gas Oil)
        vgo_flow = crude_feed.mass_flow * yields['vgo']
        vgo = Stream(
            id="cdu_vgo",
            name="CDU VGO",
            from_unit="cdu",
            to_unit="fcc",
            mass_flow=vgo_flow,
            temperature=340,
            pressure=2.5,
            phase=Phase.LIQUID,
            vgo_wt=1.0,
            api_gravity=25,
            density=900,
            sulfur_wt=crude_feed.sulfur_wt * 1.3,
            metals_ppm=crude_feed.metals_ppm * 0.1,
        )
        outlet_streams.append(vgo)
        mass_balance += vgo_flow
        
        # Atmospheric Residue
        residue_flow = crude_feed.mass_flow * yields['residue']
        residue = Stream(
            id="cdu_ar",
            name="CDU Atmospheric Residue",
            from_unit="cdu",
            to_unit="vdu",
            mass_flow=residue_flow,
            temperature=T_furnace - 10,
            pressure=3.0,
            phase=Phase.LIQUID,
            residue_wt=1.0,
            api_gravity=10,
            density=980,
            sulfur_wt=crude_feed.sulfur_wt * 1.8,
            metals_ppm=crude_feed.metals_ppm * 3.0,
            user_data={'conradson_carbon': 15.0}
        )
        outlet_streams.append(residue)
        mass_balance += residue_flow
        
        # Calculate furnace duty
        # Q = m × Cp × ΔT
        cp_crude = 2.5  # kJ/kg·K (average)
        T_preheat_in = crude_feed.temperature
        delta_T = T_furnace - T_preheat_in
        furnace_duty = crude_feed.mass_flow * 1000 * cp_crude * delta_T / 3600  # MW
        
        # Reflux heat removal
        overhead_heat = gas_lpg_flow * 1000 * 350 / 3600  # Approximate condensation duty
        
        # Calculate KPIs
        loading = self.get_loading_pct(crude_feed.mass_flow)
        
        self.kpis = {
            'loading_pct': loading,
            'furnace_duty_MW': furnace_duty,
            'overhead_heat_MW': overhead_heat,
            'total_furnace_energy_MW': furnace_duty + overhead_heat * 0.1,
            'separation_efficiency': separation_efficiency,
            'reflux_ratio': reflux_ratio,
            'yield_gas_lpg': yields['gas_lpg'] * 100,
            'yield_lt_naphtha': yields['lt_naphtha'] * 100,
            'yield_hv_naphtha': yields['hv_naphtha'] * 100,
            'yield_kero': yields['kero'] * 100,
            'yield_diesel': yields['diesel'] * 100,
            'yield_vgo': yields['vgo'] * 100,
            'yield_residue': yields['residue'] * 100,
            'mass_balance_error': abs(mass_balance - crude_feed.mass_flow) / crude_feed.mass_flow * 100,
            'furnace_temperature_C': T_furnace,
            'top_pressure_bar': P_top,
            'overhead_temperature_C': T_overhead,
        }
        
        self.status = "running"
        
        return outlet_streams, self.kpis

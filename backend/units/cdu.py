"""
ChemRAG Refinery Simulator - CDU Unit Model
Atmospheric Crude Distillation Unit with TBP curve interpolation
"""
import math
from typing import Dict, List, Optional
from backend.core.base_unit import UnitModel, UnitConfig, AlarmState
from backend.core.stream import Stream


class CDUConfig(UnitConfig):
    """Configuration for Atmospheric Distillation Unit"""
    furnace_temp: float = 370.0  # °C
    top_pressure: float = 1.8  # bar
    reflux_ratio: float = 2.5
    cut_points: Dict[str, float] = None
    
    def __post_init__(self):
        if self.cut_points is None:
            # Default cut points in °C
            self.cut_points = {
                'naphtha_end': 165,
                'kero_end': 240,
                'diesel_end': 340,
                'vgo_end': 540
            }


class CDU(UnitModel):
    """
    Atmospheric Crude Distillation Unit
    
    Uses TBP (True Boiling Point) curve from crude assay to calculate
    product yields based on cut temperatures. Applies separation
    efficiency corrections based on reflux ratio.
    """
    
    def __init__(self, config: CDUConfig):
        super().__init__("CDU", config)
        self.config: CDUConfig = config
        
    def _interpolate_tbp(self, tbp_curve: List[Dict], temperature: float) -> float:
        """Interpolate cumulative volume % at given temperature from TBP curve"""
        if not tbp_curve:
            return 0.0
            
        # Handle both dict and tuple formats
        if isinstance(tbp_curve[0], tuple):
            # Format: [(cumulative_vol_pct, temperature), ...]
            sorted_curve = sorted(tbp_curve, key=lambda x: x[1])
            
            # Check bounds
            if temperature <= sorted_curve[0][1]:
                return sorted_curve[0][0]
            if temperature >= sorted_curve[-1][1]:
                return sorted_curve[-1][0]
                
            # Linear interpolation
            for i in range(len(sorted_curve) - 1):
                v1, t1 = sorted_curve[i]
                v2, t2 = sorted_curve[i+1]
                
                if t1 <= temperature <= t2:
                    fraction = (temperature - t1) / (t2 - t1)
                    return v1 + fraction * (v2 - v1)
        else:
            # Dict format: [{'temperature': x, 'cumulative_vol_pct': y}, ...]
            sorted_curve = sorted(tbp_curve, key=lambda x: x['temperature'])
            
            # Check bounds
            if temperature <= sorted_curve[0]['temperature']:
                return sorted_curve[0]['cumulative_vol_pct']
            if temperature >= sorted_curve[-1]['temperature']:
                return sorted_curve[-1]['cumulative_vol_pct']
                
            # Linear interpolation
            for i in range(len(sorted_curve) - 1):
                t1, v1 = sorted_curve[i]['temperature'], sorted_curve[i]['cumulative_vol_pct']
                t2, v2 = sorted_curve[i+1]['temperature'], sorted_curve[i+1]['cumulative_vol_pct']
                
                if t1 <= temperature <= t2:
                    fraction = (temperature - t1) / (t2 - t1)
                    return v1 + fraction * (v2 - v1)
                
        return 0.0
    
    def _calculate_yield(self, tbp_curve: List[Dict], t_start: float, t_end: float) -> float:
        """Calculate yield between two cut points"""
        v_start = self._interpolate_tbp(tbp_curve, t_start)
        v_end = self._interpolate_tbp(tbp_curve, t_end)
        return max(0.0, v_end - v_start)
    
    def _apply_separation_efficiency(self, yield_raw: float, reflux_ratio: float) -> float:
        """
        Adjust yield based on separation efficiency
        Higher reflux = sharper separation
        """
        # Base efficiency at reflux = 2.0
        base_reflux = 2.0
        efficiency_factor = 1.0 + 0.05 * (reflux_ratio - base_reflux)
        efficiency_factor = max(0.85, min(1.15, efficiency_factor))
        return yield_raw * efficiency_factor
    
    def simulate(self, feed: Stream) -> Dict[str, Stream]:
        """Run CDU simulation"""
        self._check_input(feed)
        
        # Extract crude properties
        tbp_curve = feed.extra.get('tbp_curve', [])
        api = feed.api_gravity
        sulfur = feed.sulfur_wt
        
        # Calculate raw yields from TBP
        cut_points = self.config.cut_points
        
        # Naphtha: IBP to 165°C
        yield_naphtha = self._calculate_yield(tbp_curve, 0, cut_points['naphtha_end'])
        
        # Kerosene: 165°C to 240°C
        yield_kero = self._calculate_yield(tbp_curve, cut_points['naphtha_end'], cut_points['kero_end'])
        
        # Diesel: 240°C to 340°C
        yield_diesel = self._calculate_yield(tbp_curve, cut_points['kero_end'], cut_points['diesel_end'])
        
        # VGO: 340°C to 540°C
        yield_vgo = self._calculate_yield(tbp_curve, cut_points['diesel_end'], cut_points['vgo_end'])
        
        # Residue: >540°C
        yield_residue = self._calculate_yield(tbp_curve, cut_points['vgo_end'], 650)
        
        # Apply separation efficiency corrections
        reflux = self.config.reflux_ratio
        yield_naphtha = self._apply_separation_efficiency(yield_naphtha, reflux)
        yield_kero = self._apply_separation_efficiency(yield_kero, reflux)
        yield_diesel = self._apply_separation_efficiency(yield_diesel, reflux)
        yield_vgo = self._apply_separation_efficiency(yield_vgo, reflux)
        
        # Normalize to 100%
        total = yield_naphtha + yield_kero + yield_diesel + yield_vgo + yield_residue
        if total > 0:
            norm_factor = 100.0 / total
            yield_naphtha *= norm_factor
            yield_kero *= norm_factor
            yield_diesel *= norm_factor
            yield_vgo *= norm_factor
            yield_residue *= norm_factor
        
        # Calculate separation efficiency for KPI
        efficiency_factor = 0.85 + 0.1 * min(reflux / 3.0, 1.0)  # Simplified model
        
        # Calculate furnace duty
        feed_mass = feed.mass_flow
        cp_crude = 2.5  # kJ/kg·°C average
        delta_t = self.config.furnace_temp - feed.temperature
        furnace_duty_mw = (feed_mass * 1000 * cp_crude * delta_t) / 3600 / 1000  # MW
        
        # Create product streams
        products = {}
        
        # Overhead gas (small amount)
        gas_yield = 0.5  # wt%
        products['gas'] = Stream.from_feed(
            feed, f"{self.name}_gas",
            mass_flow=feed_mass * gas_yield / 100,
            extra={'phase': 'gas'}
        )
        
        # Naphtha
        products['naphtha'] = Stream.from_feed(
            feed, f"{self.name}_naphtha",
            mass_flow=feed_mass * yield_naphtha / 100,
            temperature=120,
            extra={
                'phase': 'liquid',
                'boiling_range': (30, cut_points['naphtha_end']),
                'sulfur_wt': sulfur * 0.7  # Lighter fractions have less sulfur
            },
            lt_naphtha_wt=yield_naphtha * 0.6 / 100,
            hv_naphtha_wt=yield_naphtha * 0.4 / 100
        )
        
        # Kerosene
        products['kerosene'] = Stream.from_feed(
            feed, f"{self.name}_kerosene",
            mass_flow=feed_mass * yield_kero / 100,
            temperature=180,
            extra={
                'phase': 'liquid',
                'boiling_range': (cut_points['naphtha_end'], cut_points['kero_end']),
                'sulfur_wt': sulfur * 0.9
            },
            kero_wt=yield_kero / 100
        )
        
        # Diesel
        products['diesel'] = Stream.from_feed(
            feed, f"{self.name}_diesel",
            mass_flow=feed_mass * yield_diesel / 100,
            temperature=280,
            extra={
                'phase': 'liquid',
                'boiling_range': (cut_points['kero_end'], cut_points['diesel_end']),
                'sulfur_wt': sulfur * 1.1
            },
            diesel_wt=yield_diesel / 100
        )
        
        # VGO (Vacuum Gas Oil)
        products['vgo'] = Stream.from_feed(
            feed, f"{self.name}_vgo",
            mass_flow=feed_mass * yield_vgo / 100,
            temperature=380,
            extra={
                'phase': 'liquid',
                'boiling_range': (cut_points['diesel_end'], cut_points['vgo_end']),
                'sulfur_wt': sulfur * 1.3
            },
            vgo_wt=yield_vgo / 100
        )
        
        # AR (Atmospheric Residue) - goes to VDU
        products['ar'] = Stream.from_feed(
            feed, f"{self.name}_ar",
            mass_flow=feed_mass * yield_residue / 100,
            temperature=self.config.furnace_temp,
            extra={
                'phase': 'liquid',
                'boiling_range': (cut_points['vgo_end'], 650),
                'sulfur_wt': sulfur * 1.8
            },
            residue_wt=yield_residue / 100
        )
        
        # Update KPIs
        self.kpis = {
            'furnace_duty_mw': round(furnace_duty_mw, 2),
            'reflux_ratio': reflux,
            'top_pressure_bar': self.config.top_pressure,
            'yield_naphtha_pct': round(yield_naphtha, 1),
            'yield_kero_pct': round(yield_kero, 1),
            'yield_diesel_pct': round(yield_diesel, 1),
            'yield_vgo_pct': round(yield_vgo, 1),
            'yield_residue_pct': round(yield_residue, 1),
            'separation_efficiency': round(efficiency_factor, 3)
        }
        
        # Check alarms
        self._check_alarms({
            'furnace_temp': self.config.furnace_temp,
            'pressure': self.config.top_pressure,
            'reflux_ratio': reflux
        })
        
        return products
    
    def get_alarm_limits(self) -> Dict[str, Dict[str, float]]:
        return {
            'furnace_temp': {'soft_high': 375, 'hard_high': 380},
            'pressure': {'soft_high': 2.2, 'hard_high': 3.0},
            'reflux_ratio': {'soft_low': 1.5, 'hard_low': 1.2}
        }

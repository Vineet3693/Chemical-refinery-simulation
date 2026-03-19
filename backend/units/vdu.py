"""
ChemRAG Refinery Simulator - VDU Unit Model
Vacuum Distillation Unit with Cox chart pressure corrections
"""
import math
from typing import Dict, List
from backend.core.base_unit import UnitModel, UnitConfig
from backend.core.stream import Stream


class VDUConfig(UnitConfig):
    """Configuration for Vacuum Distillation Unit"""
    furnace_temp: float = 390.0  # °C
    top_pressure_mbar: float = 40  # mbar absolute
    steam_rate: float = 0.02  # kg steam / kg feed
    cut_points: Dict[str, float] = None
    
    def __post_init__(self):
        if self.cut_points is None:
            self.cut_points = {
                'lvgo_end': 480,  # Light VGO
                'hvgo_end': 560,  # Heavy VGO
            }


class VDU(UnitModel):
    """
    Vacuum Distillation Unit
    
    Operates under vacuum to distill atmospheric residue without thermal cracking.
    Uses Cox chart correlation to convert atmospheric TBP to vacuum conditions.
    """
    
    def __init__(self, config: VDUConfig):
        super().__init__("VDU", config)
        self.config: VDUConfig = config
        
    def _pressure_corrected_temperature(self, t_atm: float, p_vac_mbar: float) -> float:
        """
        Convert atmospheric boiling point to equivalent vacuum temperature
        Using Cox chart correlation: T_vac = T_atm * (P_vac/760)^0.38
        """
        p_atm_mbar = 760  # standard atmospheric pressure in mbar
        ratio = (p_vac_mbar / p_atm_mbar) ** 0.38
        return t_atm * ratio
    
    def _interpolate_tbp(self, tbp_curve: List[Dict], temperature: float) -> float:
        """Interpolate cumulative volume % at given temperature"""
        if not tbp_curve:
            return 0.0
            
        sorted_curve = sorted(tbp_curve, key=lambda x: x['temperature'])
        
        if temperature <= sorted_curve[0]['temperature']:
            return 0.0
        if temperature >= sorted_curve[-1]['temperature']:
            return sorted_curve[-1]['cumulative_vol_pct']
            
        for i in range(len(sorted_curve) - 1):
            t1, v1 = sorted_curve[i]['temperature'], sorted_curve[i]['cumulative_vol_pct']
            t2, v2 = sorted_curve[i+1]['temperature'], sorted_curve[i+1]['cumulative_vol_pct']
            
            if t1 <= temperature <= t2:
                fraction = (temperature - t1) / (t2 - t1)
                return v1 + fraction * (v2 - v1)
                
        return 0.0
    
    def simulate(self, feed: Stream) -> Dict[str, Stream]:
        """Run VDU simulation"""
        self._check_input(feed)
        
        # Feed is atmospheric residue from CDU
        feed_mass = feed.mass_flow
        sulfur = feed.extra.get('sulfur_wt', feed.sulfur_wt)
        tbp_curve = feed.extra.get('tbp_curve', [])
        
        # Calculate effective cut points under vacuum
        p_vac = self.config.top_pressure_mbar
        lvgo_cut_vac = self._pressure_corrected_temperature(
            self.config.cut_points['lvgo_end'], p_vac
        )
        hvgo_cut_vac = self._pressure_corrected_temperature(
            self.config.cut_points['hvgo_end'], p_vac
        )
        
        # For VDU, we work with the heavy end of the TBP curve
        # Assume feed starts at ~540°C atmospheric equivalent
        t_feed_start = 540
        
        # Calculate yields based on atmospheric equivalent temperatures
        # LVGO: 540-480°C (atm equiv)
        yield_lvgo = self._interpolate_tbp(tbp_curve, self.config.cut_points['lvgo_end']) - \
                     self._interpolate_tbp(tbp_curve, t_feed_start)
        
        # HVGO: 480-560°C (atm equiv)
        yield_hvgo = self._interpolate_tbp(tbp_curve, self.config.cut_points['hvgo_end']) - \
                     self._interpolate_tbp(tbp_curve, self.config.cut_points['lvgo_end'])
        
        # VVR (Vacuum Vacuum Residue): >560°C
        yield_vvr = 100.0 - self._interpolate_tbp(tbp_curve, self.config.cut_points['hvgo_end'])
        
        # Ensure non-negative and normalize
        yield_lvgo = max(0, yield_lvgo)
        yield_hvgo = max(0, yield_hvgo)
        yield_vvr = max(0, yield_vvr)
        
        total = yield_lvgo + yield_hvgo + yield_vvr
        if total > 0:
            norm = 100.0 / total
            yield_lvgo *= norm
            yield_hvgo *= norm
            yield_vvr *= norm
        
        # Steam consumption
        steam_consumption = feed_mass * self.config.steam_rate
        
        # Furnace duty
        cp_residue = 2.8  # kJ/kg·°C
        delta_t = self.config.furnace_temp - feed.temperature
        furnace_duty_mw = (feed_mass * 1000 * cp_residue * delta_t) / 3600 / 1000
        
        # Create product streams
        products = {}
        
        # LVGO (Light Vacuum Gas Oil) - FCC/HCU feed
        products['lvgo'] = Stream.from_feed(
            feed, f"{self.name}_lvgo",
            mass_flow=feed_mass * yield_lvgo / 100,
            temperature=340,
            extra={
                'phase': 'liquid',
                'boiling_range': (t_feed_start, self.config.cut_points['lvgo_end']),
                'sulfur_wt': sulfur * 1.2
            }
        )
        
        # HVGO (Heavy VGO) - FCC/coker feed
        products['hvgo'] = Stream.from_feed(
            feed, f"{self.name}_hvgo",
            mass_flow=feed_mass * yield_hvgo / 100,
            temperature=370,
            extra={
                'phase': 'liquid',
                'boiling_range': (self.config.cut_points['lvgo_end'], self.config.cut_points['hvgo_end']),
                'sulfur_wt': sulfur * 1.5
            }
        )
        
        # VVR (Vacuum Residue) - coker/asphalt
        products['vvr'] = Stream.from_feed(
            feed, f"{self.name}_vvr",
            mass_flow=feed_mass * yield_vvr / 100,
            temperature=self.config.furnace_temp,
            extra={
                'phase': 'liquid',
                'boiling_range': (self.config.cut_points['hvgo_end'], 700),
                'sulfur_wt': sulfur * 2.0
            }
        )
        
        # Overheads (light ends + water)
        overhead_yield = 1.0  # Small amount of light ends
        products['overhead'] = Stream.from_feed(
            feed, f"{self.name}_overhead",
            mass_flow=feed_mass * overhead_yield / 100,
            temperature=120,
            extra={'phase': 'gas'}
        )
        
        # Update KPIs
        self.kpis = {
            'furnace_duty_mw': round(furnace_duty_mw, 2),
            'steam_consumption_t_h': round(steam_consumption, 2),
            'vacuum_mbar': p_vac,
            'yield_lvgo_pct': round(yield_lvgo, 1),
            'yield_hvgo_pct': round(yield_hvgo, 1),
            'yield_vvr_pct': round(yield_vvr, 1),
            'effective_separation_temp_c': round(lvgo_cut_vac, 1)
        }
        
        # Check alarms
        self._check_alarms({
            'furnace_temp': self.config.furnace_temp,
            'vacuum': p_vac
        })
        
        return products
    
    def get_alarm_limits(self) -> Dict[str, Dict[str, float]]:
        return {
            'furnace_temp': {'soft_high': 395, 'hard_high': 410},
            'vacuum': {'soft_high': 60, 'hard_high': 100}  # mbar
        }

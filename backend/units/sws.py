"""
ChemRAG Refinery Simulator - Sour Water Stripper Unit Model
Removes H2S and NH3 from sour water streams
"""
from typing import Dict
from backend.core.base_unit import UnitModel, UnitConfig
from backend.core.stream import Stream


class SWSConfig(UnitConfig):
    """Configuration for Sour Water Stripper"""
    column_pressure: float = 2.0  # bar
    bottom_temp: float = 165.0  # °C
    top_temp: float = 110.0  # °C
    steam_rate: float = 0.15  # kg steam / kg water
    trays: int = 20


class SWS(UnitModel):
    """
    Sour Water Stripper
    
    Removes dissolved H2S and NH3 from refinery sour water streams
    using steam stripping. Stripped gases go to amine unit or SRU.
    
    Process: Feed preheat → Stripper column → Overhead gas → Clean water
    """
    
    def __init__(self, config: SWSConfig):
        super().__init__("SWS", config)
        self.config: SWSConfig = config
        
    def simulate(self, feed: Stream) -> Dict[str, Stream]:
        """Run sour water stripper simulation"""
        self._check_input(feed)
        
        feed_mass = feed.mass_flow
        
        # Typical sour water composition (ppm wt)
        h2s_in_ppm = feed.extra.get('h2s_wt_ppm', 5000)
        nh3_in_ppm = feed.extra.get('nh3_wt_ppm', 3000)
        co2_in_ppm = feed.extra.get('co2_wt_ppm', 500)
        
        # Removal efficiencies (typical for well-operated SWR)
        h2s_removal = 0.998  # 99.8% H2S removal
        nh3_removal = 0.995  # 99.5% NH3 removal
        co2_removal = 0.999  # Nearly complete CO2 removal
        
        # Mass flows of contaminants
        h2s_in_kg_h = feed_mass * 1000 * h2s_in_ppm / 1e6
        nh3_in_kg_h = feed_mass * 1000 * nh3_in_ppm / 1e6
        co2_in_kg_h = feed_mass * 1000 * co2_in_ppm / 1e6
        
        # Removed amounts
        h2s_removed = h2s_in_kg_h * h2s_removal
        nh3_removed = nh3_in_kg_h * nh3_removal
        co2_removed = co2_in_kg_h * co2_removal
        
        # Steam consumption
        steam_consumption = feed_mass * self.config.steam_rate
        
        # Overhead gas composition (acid gas to SRU or flare)
        overhead_total_kg_h = h2s_removed + nh3_removed + co2_removed + steam_consumption * 1000 * 0.01
        
        # Create product streams
        products = {}
        
        # Stripped overhead gas
        products['overhead_gas'] = Stream.from_feed(
            feed, f"{self.name}_overhead",
            mass_flow=overhead_total_kg_h / 1000,
            temperature=self.config.top_temp,
            extra={
                'phase': 'gas',
                'h2s_mol_pct': 35,
                'nh3_mol_pct': 15,
                'co2_mol_pct': 5,
                'steam_pct': 45
            }
        )
        
        # Clean water (to API separator or biological treatment)
        h2s_out_ppm = h2s_in_ppm * (1 - h2s_removal)
        nh3_out_ppm = nh3_in_ppm * (1 - nh3_removal)
        
        products['clean_water'] = Stream.from_feed(
            feed, f"{self.name}_clean_water",
            mass_flow=feed_mass * 0.99,  # Small loss to overhead
            temperature=self.config.bottom_temp,
            extra={
                'phase': 'liquid',
                'h2s_wt_ppm': h2s_out_ppm,
                'nh3_wt_ppm': nh3_out_ppm,
                'cod_ppm': 100
            }
        )
        
        # Update KPIs
        self.kpis = {
            'h2s_removal_pct': round(h2s_removal * 100, 2),
            'nh3_removal_pct': round(nh3_removal * 100, 2),
            'steam_consumption_t_h': round(steam_consumption, 2),
            'overhead_gas_t_h': round(overhead_total_kg_h / 1000, 2),
            'clean_water_h2s_ppm': round(h2s_out_ppm, 1),
            'clean_water_nh3_ppm': round(nh3_out_ppm, 1)
        }
        
        return products
    
    def get_alarm_limits(self) -> Dict[str, Dict[str, float]]:
        return {
            'bottom_temp': {'soft_high': 170, 'hard_high': 180},
            'clean_water_h2s_ppm': {'soft_high': 50, 'hard_high': 100}
        }

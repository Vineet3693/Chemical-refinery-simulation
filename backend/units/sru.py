"""
ChemRAG Refinery Simulator - SRU Unit Model
Claus Sulfur Recovery Unit with Tail Gas Treatment
"""
from typing import Dict
from backend.core.base_unit import UnitModel, UnitConfig
from backend.core.stream import Stream


class SRUConfig(UnitConfig):
    """Configuration for Claus Sulfur Recovery Unit"""
    stages: int = 2  # Number of catalytic stages
    thermal_stage_temp: float = 1250.0  # °C
    catalytic_stage_temp: float = 280.0  # °C
    air_ratio: float = 1.0  # Stoichiometric air ratio
    tgtu_enabled: bool = True  # Tail Gas Treatment Unit


class SRU(UnitModel):
    """
    Claus Sulfur Recovery Unit
    
    Converts H2S from acid gas to elemental sulfur.
    Process: Thermal stage → Condenser → Catalytic stages → TGTU
    Overall recovery: 95% (2-stage Claus) + 4.5% (TGTU) = 99.5%
    
    Reactions:
    Thermal: 2H2S + 3O2 → 2SO2 + 2H2O
    Catalytic: 2H2S + SO2 → 3S + 2H2O
    """
    
    def __init__(self, config: SRUConfig):
        super().__init__("SRU", config)
        self.config: SRUConfig = config
        
    def simulate(self, feed: Stream) -> Dict[str, Stream]:
        """Run SRU simulation"""
        self._check_input(feed)
        
        feed_mass = feed.mass_flow
        h2s_mol_pct = feed.extra.get('h2s_mol_pct', 80)
        co2_mol_pct = feed.extra.get('co2_mol_pct', 20)
        
        # Molar flow of feed (MW H2S = 34, CO2 = 44)
        avg_mw = h2s_mol_pct/100 * 34 + co2_mol_pct/100 * 44
        feed_kmol_h = feed_mass * 1000 / avg_mw
        h2s_kmol_h = feed_kmol_h * h2s_mol_pct / 100
        
        # Claus reaction stoichiometry: 2H2S + SO2 → 3S + 2H2O
        # Theoretical sulfur production
        s_theoretical_kmol_h = h2s_kmol_h * 1.5  # 2 mol H2S → 3 mol S
        
        # Stage-wise recovery (typical values)
        thermal_recovery = 0.65  # Thermal stage
        catalytic_recovery_per_stage = 0.20  # Per catalytic stage
        
        total_claus_recovery = thermal_recovery + self.config.stages * catalytic_recovery_per_stage
        
        if self.config.tgtu_enabled:
            tgtu_recovery = 0.045  # Additional 4.5% from TGTU
            total_recovery = total_claus_recovery + tgtu_recovery
        else:
            total_recovery = total_claus_recovery
            tgtu_recovery = 0
        
        # Ensure max 99.5%
        total_recovery = min(total_recovery, 0.995)
        
        # Actual sulfur production
        s_produced_kmol_h = h2s_kmol_h * total_recovery
        s_produced_t_h = s_produced_kmol_h * 32 / 1000  # MW S = 32
        
        # Unreacted H2S in tail gas
        h2s_tail_kmol_h = h2s_kmol_h * (1 - total_recovery)
        
        # Air requirement (thermal stage: 2H2S + 3O2 → 2SO2 + 2H2O)
        o2_required_kmol_h = h2s_kmol_h * thermal_recovery * 1.5 * 0.5  # Half goes to SO2
        air_required_kmol_h = o2_required_kmol_h / 0.21
        air_required_kg_h = air_required_kmol_h * 29
        
        # Heat recovery (exothermic reaction)
        delta_h = -518  # kJ/mol H2S reacted (thermal stage)
        heat_released_mw = abs(delta_h) * h2s_kmol_h * thermal_recovery / 3600
        
        # Steam generation from waste heat boiler
        steam_lambda = 2200  # kJ/kg
        steam_generated_t_h = heat_released_mw * 3600 / steam_lambda / 1000
        
        # Create product streams
        products = {}
        
        # Liquid sulfur product
        products['sulfur'] = Stream.from_feed(
            feed, f"{self.name}_sulfur",
            mass_flow=s_produced_t_h,
            temperature=140,  # Liquid sulfur temp
            extra={'phase': 'liquid', 'purity_wt_pct': 99.9}
        )
        
        # Tail gas (to incinerator)
        tail_gas_mass = feed_mass + air_required_kg_h/1000 - s_produced_t_h
        products['tail_gas'] = Stream.from_feed(
            feed, f"{self.name}_tail_gas",
            mass_flow=tail_gas_mass,
            temperature=self.config.catalytic_stage_temp,
            extra={
                'phase': 'gas',
                'h2s_mol_pct': h2s_tail_kmol_h / (feed_kmol_h * 0.1) * 100 if feed_kmol_h > 0 else 0,
                'so2_mol_pct': 0.5,
                'cos_cs2_ppm': 500
            }
        )
        
        # Update KPIs
        self.kpis = {
            'sulfur_production_t_h': round(s_produced_t_h, 2),
            'total_recovery_pct': round(total_recovery * 100, 2),
            'claus_recovery_pct': round(total_claus_recovery * 100, 2),
            'tgtu_recovery_pct': round(tgtu_recovery * 100, 2),
            'air_flow_kg_h': round(air_required_kg_h, 0),
            'heat_release_mw': round(heat_released_mw, 2),
            'steam_generated_t_h': round(steam_generated_t_h, 2),
            'thermal_stage_temp_c': self.config.thermal_stage_temp
        }
        
        return products
    
    def get_alarm_limits(self) -> Dict[str, Dict[str, float]]:
        return {
            'thermal_stage_temp': {'soft_high': 1300, 'hard_high': 1400},
            'tail_gas_h2s_pct': {'soft_high': 2.0, 'hard_high': 5.0}
        }

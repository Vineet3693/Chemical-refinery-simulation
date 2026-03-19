"""
ChemRAG Refinery Simulator - Amine Unit Model
H2S and CO2 removal from sour gas streams using MDEA/DEA
"""
from typing import Dict
from backend.core.base_unit import UnitModel, UnitConfig
from backend.core.stream import Stream


class AmineConfig(UnitConfig):
    """Configuration for Amine Treating Unit"""
    amine_type: str = "MDEA"  # MDEA or DEA
    amine_concentration: float = 0.50  # wt% in water
    circulation_rate: float = 150.0  # m3/h
    lean_loading: float = 0.02  # mol H2S/mol amine
    rich_loading_target: float = 0.40  # mol H2S/mol amine
    absorber_temp: float = 45.0  # °C
    regenerator_temp: float = 120.0  # °C


class AmineUnit(UnitModel):
    """
    Amine Treating Unit
    
    Removes H2S and CO2 from sour gas streams using alkanolamine solvents.
    Process: Absorber (contact sour gas with lean amine) → Flash → Regenerator
    Products: Sweet gas, Acid gas (to SRU), Lean amine (recycled)
    """
    
    def __init__(self, config: AmineConfig):
        super().__init__("Amine", config)
        self.config: AmineConfig = config
        
    def simulate(self, feed: Stream) -> Dict[str, Stream]:
        """Run amine unit simulation"""
        self._check_input(feed)
        
        feed_mass = feed.mass_flow
        h2s_in_ppm = feed.extra.get('h2s_mol_ppm', 50000)  # Typical sour gas
        co2_in_pct = feed.extra.get('co2_mol_pct', 5.0)
        
        # Convert to molar flows (approximate MW = 20 for gas mix)
        feed_kmol_h = feed_mass * 1000 / 20
        h2s_in_kmol_h = feed_kmol_h * h2s_in_ppm / 1e6
        co2_in_kmol_h = feed_kmol_h * co2_in_pct / 100
        
        # Absorption efficiency (typical 98-99% for H2S, 30-50% for CO2 with MDEA)
        h2s_removal = 0.985
        co2_removal = 0.40 if self.config.amine_type == "MDEA" else 0.70
        
        h2s_absorbed = h2s_in_kmol_h * h2s_removal
        co2_absorbed = co2_in_kmol_h * co2_removal
        
        # Rich amine loading check
        amine_mw = 119 if self.config.amine_type == "MDEA" else 105  # g/mol
        amine_circulation_kmol_h = (self.config.circulation_rate * 1000 * 
                                    self.config.amine_concentration / amine_mw)
        
        rich_loading = (h2s_absorbed + co2_absorbed) / amine_circulation_kmol_h if amine_circulation_kmol_h > 0 else 0
        
        # Regenerator duty (heat of desorption)
        delta_h_h2s = 50  # kJ/mol H2S
        delta_h_co2 = 70  # kJ/mol CO2
        regen_duty_mw = (h2s_absorbed * delta_h_h2s + co2_absorbed * delta_h_co2) / 3600
        
        # Steam consumption for regeneration
        steam_lambda = 2200  # kJ/kg steam
        steam_consumption = regen_duty_mw * 3600 / steam_lambda if steam_lambda > 0 else 0
        
        # Acid gas composition (to SRU)
        acid_gas_total = h2s_absorbed + co2_absorbed
        h2s_purity = h2s_absorbed / acid_gas_total if acid_gas_total > 0 else 0
        
        # Create product streams
        products = {}
        
        # Sweet gas (treated)
        h2s_out_ppm = h2s_in_ppm * (1 - h2s_removal)
        products['sweet_gas'] = Stream.from_feed(
            feed, f"{self.name}_sweet_gas",
            mass_flow=feed_mass * 0.98,  # Small loss
            extra={
                'phase': 'gas',
                'h2s_mol_ppm': h2s_out_ppm,
                'co2_mol_pct': co2_in_pct * (1 - co2_removal)
            }
        )
        
        # Acid gas (to SRU)
        acid_gas_mass = h2s_absorbed * 34 / 1000 + co2_absorbed * 44 / 1000  # t/h
        products['acid_gas'] = Stream.from_feed(
            feed, f"{self.name}_acid_gas",
            mass_flow=acid_gas_mass,
            temperature=50,
            extra={
                'phase': 'gas',
                'h2s_mol_pct': h2s_purity * 100,
                'co2_mol_pct': (1 - h2s_purity) * 100
            }
        )
        
        # Update KPIs
        self.kpis = {
            'h2s_removal_pct': round(h2s_removal * 100, 1),
            'co2_removal_pct': round(co2_removal * 100, 1),
            'rich_loading': round(rich_loading, 3),
            'lean_loading': self.config.lean_loading,
            'regen_duty_mw': round(regen_duty_mw, 2),
            'steam_consumption_t_h': round(steam_consumption, 2),
            'acid_gas_h2s_pct': round(h2s_purity * 100, 1)
        }
        
        return products
    
    def get_alarm_limits(self) -> Dict[str, Dict[str, float]]:
        return {
            'rich_loading': {'soft_high': 0.45, 'hard_high': 0.50},
            'h2s_slip_ppm': {'soft_high': 20, 'hard_high': 50}
        }

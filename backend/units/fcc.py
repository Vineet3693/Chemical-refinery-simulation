"""
ChemRAG Refinery Simulator - FCC Unit Model
Fluid Catalytic Cracker with 4-lump Weekman-Nace kinetics
"""
import math
from typing import Dict, List
from backend.core.base_unit import UnitModel, UnitConfig
from backend.core.stream import Stream


class FCCConfig(UnitConfig):
    """Configuration for Fluid Catalytic Cracker"""
    riser_temp: float = 530.0  # °C
    regenerator_temp: float = 720.0  # °C
    catalyst_oil_ratio: float = 6.0  # mass ratio
    space_time: float = 2.5  # seconds
    air_flow_rate: float = 150.0  # kg/s
    
    # Kinetic parameters (4-lump model)
    k1: float = 0.08  # VGO -> Gasoline
    k2: float = 0.05  # VGO -> LCO/HCO
    k3: float = 0.02  # VGO -> Gas + Coke
    k4: float = 0.03  # Gasoline -> Gas


class FCC(UnitModel):
    """
    Fluid Catalytic Cracker
    
    Uses 4-lump kinetic model (Weekman & Nace):
    - Lump A: VGO (feed)
    - Lump B: Gasoline (desired product)
    - Lump C: LCO + HCO (light/heavy cycle oils)
    - Lump D: Gas + Coke
    
    Includes catalyst deactivation and regenerator model.
    """
    
    def __init__(self, config: FCCConfig):
        super().__init__("FCC", config)
        self.config: FCCConfig = config
        
    def _arrhenius(self, k0: float, ea: float, temp_k: float) -> float:
        """Calculate rate constant using Arrhenius equation"""
        R = 8.314  # J/mol·K
        return k0 * math.exp(-ea / (R * temp_k))
    
    def _catalyst_deactivation(self, coke_on_catalyst: float, alpha: float = 0.5) -> float:
        """Calculate catalyst deactivation factor"""
        return math.exp(-alpha * coke_on_catalyst)
    
    def simulate(self, feed: Stream) -> Dict[str, Stream]:
        """Run FCC simulation with 4-lump kinetics"""
        self._check_input(feed)
        
        feed_mass = feed.mass_flow
        sulfur = feed.extra.get('sulfur_wt', 20000)  # VGO typically high sulfur
        nitrogen = feed.extra.get('nitrogen_ppm', 2000)
        
        # Convert to weight fractions for kinetic model
        # Assume feed is 100% VGO (Lump A)
        C_A0 = 1.0  # VGO initial concentration
        C_B0 = 0.0  # Gasoline
        C_C0 = 0.0  # LCO/HCO
        C_D0 = 0.0  # Gas + Coke
        
        # Operating conditions
        T_riser = self.config.riser_temp + 273.15  # K
        theta = self.config.space_time  # residence time in seconds
        COR = self.config.catalyst_oil_ratio
        
        # Simplified kinetic integration (pseudo-steady state)
        # Using simplified analytical solution for consecutive reactions
        
        # Effective rate constants with temperature correction
        # Reference temperature 500°C = 773K
        T_ref = 773.0
        Ea_R = 15000  # Typical activation energy / R
        
        temp_factor = math.exp(Ea_R * (1/T_ref - 1/T_riser))
        
        k1_eff = self.config.k1 * temp_factor
        k2_eff = self.config.k2 * temp_factor
        k3_eff = self.config.k3 * temp_factor
        k4_eff = self.config.k4 * temp_factor
        
        # Catalyst deactivation (simplified)
        phi = 0.85  # Typical activity factor
        
        # Integrate over space time (simplified Euler method)
        dt = 0.1  # time step
        C_A, C_B, C_C, C_D = C_A0, C_B0, C_C0, C_D0
        
        for _ in range(int(theta/dt)):
            dC_A = -(k1_eff + k2_eff + k3_eff) * (C_A ** 2) * phi * dt
            dC_B = (k1_eff * (C_A ** 2) - k4_eff * C_B) * phi * dt
            dC_C = k2_eff * (C_A ** 2) * phi * dt
            dC_D = (k3_eff * (C_A ** 2) + k4_eff * C_B) * phi * dt
            
            C_A += dC_A
            C_B += dC_B
            C_C += dC_C
            C_D += dC_D
        
        # Ensure mass balance
        total = C_A + C_B + C_C + C_D
        if total > 0:
            C_A /= total
            C_B /= total
            C_C /= total
            C_D /= total
        
        # Split lump D into gas and coke (typical split: 70% gas, 30% coke)
        coke_yield = C_D * 0.30
        gas_yield = C_D * 0.70
        
        # Calculate coke on catalyst
        coke_on_cat = coke_yield / COR if COR > 0 else 0
        
        # Regenerator model - burn off coke
        # Air requirement: C + O2 -> CO2 (stoichiometric)
        carbon_burned = coke_yield * feed_mass * 1000 / 12  # kmol/h
        o2_required = carbon_burned  # 1:1 stoichiometry
        air_required_kmol = o2_required / 0.21  # air is 21% O2
        air_required_kg_s = air_required_kmol * 29 / 3600  # kg/s (MW air ≈ 29)
        
        # Flue gas composition (simplified)
        co2_produced = carbon_burned * 0.95  # 95% complete combustion
        co_produced = carbon_burned * 0.05
        
        # Heat of combustion (used to heat catalyst)
        delta_h_combustion = 393.5  # kJ/mol CO2
        heat_released_mw = (co2_produced * delta_h_combustion) / 3600  # MW
        
        # Product yields as mass flows
        yield_vgo_unconverted = C_A * feed_mass
        yield_gasoline = C_B * feed_mass
        yield_lco_hco = C_C * feed_mass
        yield_gas = gas_yield * feed_mass
        yield_coke = coke_yield * feed_mass
        
        # Create product streams
        products = {}
        
        # Unconverted VGO (recycle or blend)
        products['unconverted_vgo'] = Stream.from_feed(
            feed, f"{self.name}_vgo",
            mass_flow=yield_vgo_unconverted,
            extra={'phase': 'liquid', 'source': 'fcc'}
        )
        
        # Gasoline (high octane FCC gasoline)
        products['gasoline'] = Stream.from_feed(
            feed, f"{self.name}_gasoline",
            mass_flow=yield_gasoline,
            temperature=180,
            extra={
                'phase': 'liquid',
                'ron': 92,  # High RON from olefins
                'sulfur_wt': sulfur * 0.6  # Some sulfur removal
            }
        )
        
        # LCO (Light Cycle Oil - diesel blendstock)
        products['lco'] = Stream.from_feed(
            feed, f"{self.name}_lco",
            mass_flow=yield_lco_hco * 0.6,
            temperature=220,
            extra={
                'phase': 'liquid',
                'cetane': 30,  # Low cetane
                'density_kg_m3': 920,
                'sulfur_wt': sulfur * 0.8
            }
        )
        
        # HCO (Heavy Cycle Oil)
        products['hco'] = Stream.from_feed(
            feed, f"{self.name}_hco",
            mass_flow=yield_lco_hco * 0.4,
            temperature=280,
            extra={
                'phase': 'liquid',
                'density_kg_m3': 980
            }
        )
        
        # Wet gas (C1-C4)
        products['wet_gas'] = Stream.from_feed(
            feed, f"{self.name}_wet_gas",
            mass_flow=yield_gas,
            temperature=120,
            extra={'phase': 'gas'}
        )
        
        # Update KPIs
        self.kpis = {
            'riser_temp_c': self.config.riser_temp,
            'regenerator_temp_c': self.config.regenerator_temp,
            'cor': COR,
            'yield_gasoline_pct': round(C_B * 100, 1),
            'yield_lco_hco_pct': round(C_C * 100, 1),
            'yield_gas_pct': round(gas_yield * 100, 1),
            'yield_coke_pct': round(coke_yield * 100, 1),
            'conversion_pct': round((1 - C_A) * 100, 1),
            'air_flow_kg_s': round(air_required_kg_s, 1),
            'heat_release_mw': round(heat_released_mw, 2),
            'catalyst_activity': round(phi, 3)
        }
        
        # Check alarms
        self._check_alarms({
            'riser_temp': self.config.riser_temp,
            'regenerator_temp': self.config.regenerator_temp
        })
        
        return products
    
    def get_alarm_limits(self) -> Dict[str, Dict[str, float]]:
        return {
            'riser_temp': {'soft_high': 540, 'hard_high': 560},
            'regenerator_temp': {'soft_high': 740, 'hard_high': 760}
        }

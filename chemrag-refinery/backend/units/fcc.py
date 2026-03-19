"""
ChemRAG Refinery Simulator - Fluid Catalytic Cracker (FCC)
Converts heavy gas oils to gasoline and lighter products using catalyst.
4-lump kinetic model (Weekman & Nace).
"""
import math
from typing import List, Dict, Any, Tuple
from backend.core.stream import Stream, Phase
from backend.core.base_unit import UnitModel


class FCC(UnitModel):
    """
    Fluid Catalytic Cracker with 4-lump kinetic model.
    
    Lumps:
    - A: VGO (feed)
    - B: Gasoline
    - C: LCO/HCO (light cycle oil + heavy cycle oil)
    - D: Gas + Coke
    
    Kinetics: dC/dθ = k × C^n × φ (with catalyst deactivation)
    """
    
    def __init__(self, capacity: float = 150.0):
        super().__init__(
            unit_id="fcc",
            name="Fluid Catalytic Cracker",
            capacity=capacity,
            design_limits={
                'riser_temperature': {'min': 480, 'max': 560, 'soft_max': 540, 'hard_max': 560},
                'regenerator_temperature': {'min': 600, 'max': 760, 'soft_max': 720, 'hard_max': 760},
                'catalyst_oil_ratio': {'min': 3, 'max': 12, 'soft_max': 9},
                'oxygen_in_flue_gas_ppm': {'min': 0, 'max': 1000, 'soft_max': 500, 'hard_max': 1000},
            }
        )
        self.operating_conditions = {
            'riser_temperature': 525.0,   # °C
            'regenerator_temperature': 700.0,  # °C
            'catalyst_oil_ratio': 6.0,     # wt/wt
            'catalyst_circulation_t_h': 900.0,  # t/h
            'air_flow_knmol_h': 150.0,
        }
        # 4-lump kinetic constants (Arrhenius form)
        self.kinetics = {
            'k1_0': 1.2e6,    # VGO → Gasoline
            'Ea1': 18000,     # cal/mol
            'k2_0': 8.0e5,    # VGO → LCO
            'Ea2': 20000,
            'k3_0': 4.0e5,    # VGO → Gas+Coke
            'Ea3': 22000,
            'k4_0': 2.0e5,    # Gasoline → Gas
            'Ea4': 24000,
            'alpha': 0.5,     # Deactivation coefficient
        }
        
    def _arrhenius(self, k0: float, Ea: float, T: float) -> float:
        """Calculate rate constant using Arrhenius equation."""
        R = 1.987  # cal/mol·K
        T_K = T + 273.15
        return k0 * math.exp(-Ea / (R * T_K))
    
    def _solve_4lump(self, vgo_feed: float, residence_time: float, 
                     T_riser: float) -> Dict[str, float]:
        """
        Solve 4-lump kinetic equations.
        
        Simplified analytical solution for second-order kinetics.
        """
        # Calculate rate constants at riser temperature
        k1 = self._arrhenius(self.kinetics['k1_0'], self.kinetics['Ea1'], T_riser)
        k2 = self._arrhenius(self.kinetics['k2_0'], self.kinetics['Ea2'], T_riser)
        k3 = self._arrhenius(self.kinetics['k3_0'], self.kinetics['Ea3'], T_riser)
        k4 = self._arrhenius(self.kinetics['k4_0'], self.kinetics['Ea4'], T_riser)
        
        k_total = k1 + k2 + k3
        
        # Catalyst deactivation factor (depends on coke on catalyst)
        # Simplified: assume steady-state coke level
        coke_on_cat = 0.01  # 1 wt%
        phi = math.exp(-self.kinetics['alpha'] * coke_on_cat * 100)
        
        # Dimensionless contact time
        theta = k_total * residence_time * phi
        
        # Analytical solutions for second-order kinetics
        # CA = VGO, CB = Gasoline, CC = LCO, CD = Gas+Coke
        
        # VGO conversion
        XA = theta / (1 + theta)  # Fractional conversion
        
        # Gasoline yield (intermediate product - can crack further)
        selectivity_B = k1 / k_total
        XB = selectivity_B * XA * math.exp(-k4 * residence_time * phi * 0.5)
        
        # LCO yield
        selectivity_C = k2 / k_total
        XC = selectivity_C * XA
        
        # Gas + Coke yield
        XD = 1.0 - XA - XB - XC
        
        return {
            'vgo_unconverted': 1.0 - XA,
            'gasoline': max(0, XB),
            'lco_hco': max(0, XC),
            'gas_coke': max(0, XD),
            'conversion': XA,
        }
    
    def simulate(self, inlet_streams: List[Stream]) -> Tuple[List[Stream], Dict[str, Any]]:
        """Simulate FCC unit."""
        if len(inlet_streams) < 1:
            raise ValueError("FCC requires VGO feed")
        
        vgo_feed = inlet_streams[0]
        
        T_riser = self.operating_conditions.get('riser_temperature', 525.0)
        T_regen = self.operating_conditions.get('regenerator_temperature', 700.0)
        cor = self.operating_conditions.get('catalyst_oil_ratio', 6.0)
        
        # Residence time in riser (seconds)
        residence_time = 2.5  # typical value
        
        # Solve 4-lump kinetics
        yields = self._solve_4lump(vgo_feed.mass_flow, residence_time, T_riser)
        
        outlet_streams = []
        
        # Gasoline stream
        gasoline_flow = vgo_feed.mass_flow * yields['gasoline']
        gasoline = Stream(
            id="fcc_gasoline",
            name="FCC Gasoline",
            from_unit="fcc",
            to_unit="nht",
            mass_flow=gasoline_flow,
            temperature=180,
            pressure=2.0,
            phase=Phase.LIQUID,
            lt_naphtha_wt=0.4,
            hv_naphtha_wt=0.6,
            api_gravity=55,
            density=730,
            sulfur_wt=vgo_feed.sulfur_wt * 0.6,  # Some S removal
            user_data={'ron': 92, 'mon': 80}
        )
        outlet_streams.append(gasoline)
        
        # LCO stream
        lco_flow = vgo_feed.mass_flow * yields['lco_hco'] * 0.6
        lco = Stream(
            id="fcc_lco",
            name="FCC LCO",
            from_unit="fcc",
            to_unit="dht",
            mass_flow=lco_flow,
            temperature=250,
            pressure=2.5,
            phase=Phase.LIQUID,
            diesel_wt=1.0,
            api_gravity=28,
            density=890,
            sulfur_wt=vgo_feed.sulfur_wt * 0.8,
            user_data={'cetane_number': 25}  # Low cetane
        )
        outlet_streams.append(lco)
        
        # HCO stream
        hco_flow = vgo_feed.mass_flow * yields['lco_hco'] * 0.4
        hco = Stream(
            id="fcc_hco",
            name="FCC HCO",
            from_unit="fcc",
            to_unit="blending",
            mass_flow=hco_flow,
            temperature=280,
            pressure=2.5,
            phase=Phase.LIQUID,
            vgo_wt=1.0,
            api_gravity=18,
            density=940,
            sulfur_wt=vgo_feed.sulfur_wt * 0.9,
        )
        outlet_streams.append(hco)
        
        # Fuel gas + LPG
        gas_flow = vgo_feed.mass_flow * yields['gas_coke'] * 0.4
        fuel_gas = Stream(
            id="fcc_gas",
            name="FCC Fuel Gas",
            from_unit="fcc",
            to_unit="gas_plant",
            mass_flow=gas_flow,
            temperature=100,
            pressure=3.0,
            phase=Phase.GAS,
            gas_wt=0.7,
            lpg_wt=0.3,
            sulfur_wt=vgo_feed.sulfur_wt * 0.3,
        )
        outlet_streams.append(fuel_gas)
        
        # Coke (burned in regenerator)
        coke_yield = vgo_feed.mass_flow * yields['gas_coke'] * 0.6
        
        # Unconverted VGO (recycle)
        unconv_flow = vgo_feed.mass_flow * yields['vgo_unconverted']
        if unconv_flow > 0.1:
            unconv = Stream(
                id="fcc_unconverted",
                name="FCC Unconverted VGO",
                from_unit="fcc",
                to_unit="fcc",  # Recycle
                mass_flow=unconv_flow,
                temperature=320,
                pressure=2.5,
                phase=Phase.LIQUID,
                vgo_wt=1.0,
                api_gravity=22,
                density=910,
                sulfur_wt=vgo_feed.sulfur_wt * 1.1,
                user_data={'recycle': True}
            )
            outlet_streams.append(unconv)
        
        # Regenerator heat balance
        # Coke combustion: C + O2 → CO2, ΔH = -393.5 kJ/mol
        coke_burned = coke_yield * 0.95  # 95% burn efficiency
        air_required = coke_burned * 3.67 / 0.23  # Stoichiometric air
        flue_gas_heat = coke_burned * 33000 / 3600  # MW (33 MJ/kg coke)
        
        # Calculate KPIs
        loading = self.get_loading_pct(vgo_feed.mass_flow)
        
        self.kpis = {
            'loading_pct': loading,
            'conversion_pct': yields['conversion'] * 100,
            'yield_gasoline': yields['gasoline'] * 100,
            'yield_lco': yields['lco_hco'] * 0.6 * 100,
            'yield_hco': yields['lco_hco'] * 0.4 * 100,
            'yield_gas': yields['gas_coke'] * 0.4 * 100,
            'yield_coke': yields['gas_coke'] * 0.6 * 100,
            'coke_burned_t_h': coke_burned,
            'flue_gas_heat_MW': flue_gas_heat,
            'air_flow_knmol_h': self.operating_conditions.get('air_flow_knmol_h', 150),
            'riser_temperature_C': T_riser,
            'regenerator_temperature_C': T_regen,
            'catalyst_oil_ratio': cor,
            'o2_in_flue_pct': 2.0,  # Typical excess O2
        }
        
        self.status = "running"
        return outlet_streams, self.kpis

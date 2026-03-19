"""
Emissions Calculator - CO2, SO2, NOx tracking
"""
from dataclasses import dataclass
from typing import Dict


@dataclass
class EmissionsResult:
    """Emissions calculation result"""
    co2_total: float  # t/h
    so2_total: float  # t/h
    nox_total: float  # t/h
    co2_per_bbl: float  # kg CO2/bbl
    breakdown: Dict[str, float]


class EmissionsCalculator:
    """
    Calculate refinery emissions
    
    CO2 factors (kgCO2/GJ):
      - Fuel gas: 56.1
      - Flare: 75.0
      - FCC regenerator: from coke burn (C → CO2, 3.67 factor)
    
    SO2 = sulfur_in_fuel × 2.0 (stoichiometry S + O2 → SO2)
    NOx = furnace_duty × 0.05 (generic factor)
    """
    
    def __init__(self):
        # Emission factors
        self.co2_factor_fuel_gas = 56.1  # kgCO2/GJ
        self.co2_factor_flare = 75.0  # kgCO2/GJ
        self.co2_factor_coke = 3.67  # kgCO2/kg coke (C → CO2)
        self.sox_factor = 2.0  # kgSO2/kg S
        self.nox_factor = 0.05  # kgNOx/GJ furnace duty
    
    def calculate(self,
                  fuel_gas_gj_h: float = 0.0,
                  flare_gj_h: float = 0.0,
                  coke_burned_t_h: float = 0.0,
                  sulfur_burned_t_h: float = 0.0,
                  furnace_duty_gj_h: float = 0.0,
                  feed_rate_t_h: float = 0.0) -> EmissionsResult:
        """
        Calculate total emissions
        
        Args:
            fuel_gas_gj_h: Fuel gas combustion GJ/h
            flare_gj_h: Flare combustion GJ/h
            coke_burned_t_h: Coke burned in FCC regenerator t/h
            sulfur_burned_t_h: Sulfur burned (converted to SO2) t/h
            furnace_duty_gj_h: Total furnace duty GJ/h
            feed_rate_t_h: Crude feed rate t/h
        """
        
        # CO2 calculations
        co2_from_fuel = fuel_gas_gj_h * self.co2_factor_fuel_gas / 1000  # t/h
        co2_from_flare = flare_gj_h * self.co2_factor_flare / 1000  # t/h
        co2_from_coke = coke_burned_t_h * self.co2_factor_coke  # t/h
        
        co2_total = co2_from_fuel + co2_from_flare + co2_from_coke
        
        # SO2 calculations
        so2_total = sulfur_burned_t_h * self.sox_factor  # t/h
        
        # NOx calculations
        nox_total = furnace_duty_gj_h * self.nox_factor / 1000  # t/h
        
        # CO2 per barrel
        bbl_per_h = feed_rate_t_h * 7.33 if feed_rate_t_h > 0 else 1
        co2_per_bbl = (co2_total * 1000) / max(bbl_per_h, 0.01)  # kg/bbl
        
        breakdown = {
            'co2_fuel_gas': co2_from_fuel,
            'co2_flare': co2_from_flare,
            'co2_fcc_regenerator': co2_from_coke,
            'so2_total': so2_total,
            'nox_total': nox_total
        }
        
        return EmissionsResult(
            co2_total=co2_total,
            so2_total=so2_total,
            nox_total=nox_total,
            co2_per_bbl=co2_per_bbl,
            breakdown=breakdown
        )

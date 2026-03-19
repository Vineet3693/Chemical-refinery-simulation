"""Kerosene Hydrotreater Unit Model."""

from dataclasses import dataclass
import math
from backend.core.base_unit import UnitModel, UnitConfig
from backend.core.stream import Stream


@dataclass
class KeroHTConfig(UnitConfig):
    """Configuration for kerosene/jet fuel hydrotreater."""
    temperature_c: float = 340.0
    pressure_bar: float = 50.0
    whsv: float = 1.5  # Weight hourly space velocity
    h2_oil_ratio_nm3_m3: float = 150.0  # Normal m³ H₂ per m³ oil
    
    # Kinetics
    k_hds_base: float = 0.20  # Base HDS rate constant
    activation_energy_kj_mol: float = 80.0
    
    def validate(self) -> list[str]:
        errors = []
        if not 300.0 <= self.temperature_c <= 380.0:
            errors.append(f"Temperature {self.temperature_c} out of range [300-380]°C")
        if not 30.0 <= self.pressure_bar <= 70.0:
            errors.append(f"Pressure {self.pressure_bar} out of range [30-70] bar")
        if not 0.5 <= self.whsv <= 3.0:
            errors.append(f"WHSV {self.whsv} out of range [0.5-3.0]")
        return errors


class KeroseneHydrotreater(UnitModel[KeroHTConfig]):
    """
    Kerosene/Jet Fuel Hydrotreater for sulfur removal and quality improvement.
    
    Purpose:
    - Remove sulfur to meet Jet A-1 specification (< 3000 ppm, typically < 1000 ppm)
    - Saturate aromatics to improve smoke point
    - Remove nitrogen and oxygenates
    - Improve thermal stability (JFTOT test)
    
    Key Specifications (Jet A-1):
    - Sulfur: ≤ 3000 ppm (typical target < 1000 ppm)
    - Smoke point: ≥ 25 mm (aromatics saturation helps)
    - Freeze point: ≤ -47°C
    - Thermal stability: JFTOT pass at 260°C
    """
    
    config_class = KeroHTConfig
    
    def __init__(self, config: KeroHTConfig):
        super().__init__(config)
        self._sulfur_out_ppm: float = 0.0
        self._h2_consumed_tph: float = 0.0
        self._smoke_point_mm: float = 0.0
    
    def _execute(self, inlet_streams: list[Stream]) -> tuple[list[Stream], list[Stream]]:
        """Execute kerosene hydrotreater simulation."""
        if len(inlet_streams) != 1:
            raise ValueError("Kerosene HT requires exactly 1 inlet stream")
        
        feed = inlet_streams[0]
        cfg = self.config
        
        # Calculate residence time
        tau = 1.0 / cfg.whsv
        
        # Temperature correction (Arrhenius)
        R = 8.314e-3  # kJ/mol-K
        T_ref = 613.0  # Reference temp (340°C)
        T_actual = cfg.temperature_c + 273.15
        k_temp_factor = math.exp(-cfg.activation_energy_kj_mol / R * (1/T_actual - 1/T_ref))
        
        # HDS rate constant with H2 partial pressure effect
        h2_partial_pressure = cfg.pressure_bar * 0.85  # Assume 85% H2 purity
        k_hds = cfg.k_hds_base * k_temp_factor * (h2_partial_pressure / 40.0)**0.5
        
        # Sulfur removal kinetics
        # S_out = [S_in^(1-n) - (1-n)*k*τ]^(-1/(n-1)), n=1.5 for kerosene HDS
        n = 1.5
        sulfur_in_ppm = feed.sulfur_wt * 1e6 if feed.sulfur_wt else 2000
        
        sulfur_term = sulfur_in_ppm**(1 - n) - (1 - n) * k_hds * tau
        if sulfur_term > 0:
            sulfur_out_ppm = sulfur_term**(1 / (1 - n))
        else:
            sulfur_out_ppm = 10.0  # Minimum achievable
        self._sulfur_out_ppm = max(sulfur_out_ppm, 10.0)
        
        # Aromatics saturation (improves smoke point)
        # Typical saturation: 10-20% of mono-aromatics, less for di-aromatics
        aromatics_saturation = 0.15  # 15% saturation
        smoke_point_improvement = aromatics_saturation * 8.0  # mm improvement
        self._smoke_point_mm = min(30.0, 20.0 + smoke_point_improvement)  # Base 20mm + improvement
        
        # Hydrogen consumption
        # H2 for HDS: ~0.03 wt% per wt% S removed
        s_removed = (sulfur_in_ppm - self._sulfur_out_ppm) * 1e-6
        h2_hds = feed.mass_flow * s_removed * 0.03
        
        # H2 for aromatics saturation: ~0.02 wt% per % aromatics saturated
        h2_arom = feed.mass_flow * aromatics_saturation * 0.02
        
        self._h2_consumed_tph = h2_hds + h2_arom
        
        # Product stream
        product_flow = feed.mass_flow - self._h2_consumed_tph * 0.5  # Small loss to gas
        
        treated_kero = Stream(
            id=f"{self.unit_id}_out",
            name=f"{self.name} Outlet",
            from_unit=self.unit_id,
            to_unit="product_blend",
            mass_flow=product_flow,
            temperature=cfg.temperature_c - 15.0,  # Cooled after reaction
            pressure=12.0,  # Pressure drop
            phase="liquid",
            api_gravity=feed.api_gravity + 1.0,  # Slight API increase from saturation
            sulfur_wt=self._sulfur_out_ppm * 1e-6,
            kero_wt=0.98,
            diesel_wt=0.02,  # Small heavies
            freeze_point_c=feed.freeze_point_c if hasattr(feed, 'freeze_point_c') else -48.0,
            smoke_point_mm=self._smoke_point_mm,
            aromatic_wt=feed.aromatic_wt * (1 - aromatics_saturation) if hasattr(feed, 'aromatic_wt') else 18.0,
        )
        
        # Offgas stream (H2S, light ends)
        h2s_produced = feed.mass_flow * s_removed * (34.0/32.0)  # S → H2S
        
        offgas = Stream(
            id=f"{self.unit_id}_offgas",
            name=f"{self.name} Offgas",
            from_unit=self.unit_id,
            to_unit="amine_unit",
            mass_flow=self._h2_consumed_tph * 0.15,
            temperature=40.0,
            pressure=10.0,
            phase="gas",
            h2_mol_pct=85.0,
            h2s_mol_pct=8.0,
            ch4_mol_pct=5.0,
            c2_mol_pct=2.0,
        )
        
        # Update KPIs
        self.kpi.process_variable["outlet_sulfur_ppm"] = self._sulfur_out_ppm
        self.kpi.process_variable["smoke_point_mm"] = self._smoke_point_mm
        self.kpi.calculated_properties["h2_consumed"] = self._h2_consumed_tph
        self.kpi.calculated_properties["aromatics_saturation"] = aromatics_saturation * 100.0
        
        # Check Jet A-1 spec compliance
        jet_spec_pass = (
            self._sulfur_out_ppm <= 3000 and
            self._smoke_point_mm >= 25.0
        )
        self.kpi.process_variable["jet_a1_compliant"] = 1.0 if jet_spec_pass else 0.0
        
        return [treated_kero], [offgas]
    
    def get_alarm_conditions(self) -> dict[str, tuple[float, float]]:
        """Return alarm limits for kerosene hydrotreater."""
        return {
            "temperature": (300.0, 380.0),
            "pressure": (30.0, 70.0),
            "outlet_sulfur_ppm": (2500.0, 3000.0),  # Warning at 2500, alarm at 3000
            "smoke_point_mm": (25.0, 30.0),  # Warning below 25mm
        }
    
    @property
    def summary(self) -> str:
        return (
            f"{self.name}: S {self._sulfur_out_ppm:.0f}ppm, "
            f"Smoke {self._smoke_point_mm:.1f}mm, "
            f"H₂ {self._h2_consumed_tph:.2f} t/h"
        )

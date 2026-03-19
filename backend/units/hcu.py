"""Hydrocracker Unit Model - Two-stage hydrocracking process."""

from dataclasses import dataclass
from typing import Optional
import math
from backend.core.base_unit import UnitModel, UnitConfig, UnitKPI
from backend.core.stream import Stream


@dataclass
class HCUConfig(UnitConfig):
    """Configuration for two-stage hydrocracker."""
    # Stage 1 (HDS/HDN) parameters
    stage1_temperature_c: float = 380.0
    stage1_pressure_bar: float = 180.0
    stage1_whsv: float = 0.5  # Weight hourly space velocity
    
    # Stage 2 (Cracking) parameters
    stage2_temperature_c: float = 400.0
    stage2_pressure_bar: float = 175.0
    stage2_whsv: float = 0.4
    h2_partial_pressure_bar: float = 140.0
    
    # Catalyst and kinetics
    k_hds_base: float = 0.15  # Base HDS rate constant
    k_hdn_base: float = 0.08  # Base HDN rate constant
    k_crack_base: float = 0.25  # Base cracking rate constant
    activation_energy_kj_mol: float = 85.0
    
    # Product distribution
    naphtha_selectivity: float = 0.20
    jet_selectivity: float = 0.35
    diesel_selectivity: float = 0.40
    
    def validate(self) -> list[str]:
        errors = []
        if not 350.0 <= self.stage1_temperature_c <= 420.0:
            errors.append(f"Stage 1 temp {self.stage1_temperature_c} out of range [350-420]°C")
        if not 360.0 <= self.stage2_temperature_c <= 440.0:
            errors.append(f"Stage 2 temp {self.stage2_temperature_c} out of range [360-440]°C")
        if not 100.0 <= self.stage1_pressure_bar <= 200.0:
            errors.append(f"Stage 1 pressure {self.stage1_pressure_bar} out of range [100-200] bar")
        if not 0.2 <= self.stage1_whsv <= 1.5:
            errors.append(f"Stage 1 WHSV {self.stage1_whsv} out of range [0.2-1.5]")
        total_sel = self.naphtha_selectivity + self.jet_selectivity + self.diesel_selectivity
        if abs(total_sel - 1.0) > 0.05:
            errors.append(f"Product selectivities sum to {total_sel}, should be ~1.0")
        return errors


class Hydrocracker(UnitModel[HCUConfig]):
    """
    Two-Stage Hydrocracker for converting VGO/LVGO to clean products.
    
    Stage 1: Hydrotreating (HDS/HDN)
    - Removes sulfur and nitrogen to protect cracking catalyst
    - Saturates aromatics partially
    
    Stage 2: Hydrocracking
    - Cracks heavy molecules to lighter products
    - High hydrogen partial pressure suppresses coke
    - Produces high-quality naphtha, jet fuel, diesel
    
    Key Features:
    - Near-complete sulfur removal (< 10 ppm)
    - High cetane diesel (cetane > 60)
    - Flexible product slate via temperature control
    - Unconverted oil recycle option
    """
    
    config_class = HCUConfig
    
    def __init__(self, config: HCUConfig):
        super().__init__(config)
        self._conversion: float = 0.0
        self._h2_consumed_tph: float = 0.0
        self._stage1_sulfur_out_ppm: float = 0.0
        self._stage2_conversion: float = 0.0
    
    def _execute(self, inlet_streams: list[Stream]) -> tuple[list[Stream], list[Stream]]:
        """Execute hydrocracker simulation."""
        if len(inlet_streams) < 1:
            raise ValueError("Hydrocracker requires at least 1 inlet stream (VGO feed)")
        
        # Combine all inlet streams (fresh feed + recycle UCO if present)
        feed = inlet_streams[0]
        for s in inlet_streams[1:]:
            feed = self._blend_streams(feed, s)
        
        cfg = self.config
        
        # === STAGE 1: HYDROTREATING ===
        # HDS kinetics: S_out = [S_in^(1-n) - (1-n)*k*τ]^(-1/(n-1))
        # Using n = 1.5 for typical HDS
        n_hds = 1.5
        tau_stage1 = 1.0 / cfg.stage1_whsv  # Residence time proxy
        
        # Temperature correction (Arrhenius)
        R = 8.314e-3  # kJ/mol-K
        T_ref = 653.0  # Reference temp (380°C)
        T_actual = cfg.stage1_temperature_c + 273.15
        k_temp_factor = math.exp(-cfg.activation_energy_kj_mol / R * (1/T_actual - 1/T_ref))
        
        k_hds = cfg.k_hds_base * k_temp_factor * (cfg.h2_partial_pressure_bar / 100.0)**0.5
        k_hdn = cfg.k_hdn_base * k_temp_factor * (cfg.h2_partial_pressure_bar / 100.0)**0.5
        
        # Sulfur removal
        sulfur_in_ppm = feed.sulfur_wt * 1e6 if feed.sulfur_wt else 10000
        sulfur_term = sulfur_in_ppm**(1 - n_hds) - (1 - n_hds) * k_hds * tau_stage1
        if sulfur_term > 0:
            sulfur_out_ppm = sulfur_term**(1 / (1 - n_hds))
        else:
            sulfur_out_ppm = 5.0  # Minimum achievable
        self._stage1_sulfur_out_ppm = max(sulfur_out_ppm, 5.0)
        
        # Nitrogen removal (first-order)
        nitrogen_in_ppm = feed.nitrogen_ppm if feed.nitrogen_ppm else 2000
        nitrogen_out_ppm = nitrogen_in_ppm * math.exp(-k_hdn * tau_stage1)
        nitrogen_out_ppm = max(nitrogen_out_ppm, 10.0)  # Minimum
        
        # Aromatics saturation (simplified)
        aromatics_saturation = 0.30  # 30% saturation in stage 1
        
        # === STAGE 2: CRACKING ===
        # Conversion model: X = 1 - exp(-k * (P_H2/P_ref)^0.5 * (T/T_ref)^2 / LHSV)
        tau_stage2 = 1.0 / cfg.stage2_whsv
        k_crack = cfg.k_crack_base * k_temp_factor
        
        T_ref_crack = 673.0  # 400°C reference
        conversion_factor = (cfg.h2_partial_pressure_bar / 100.0)**0.5 * \
                           (T_actual / T_ref_crack)**2
        self._stage2_conversion = 1.0 - math.exp(-k_crack * conversion_factor * tau_stage2)
        self._conversion = min(self._stage2_conversion, 0.95)  # Max 95%
        
        # Product distribution based on conversion
        cracked_fraction = feed.mass_flow * self._conversion
        unconverted = feed.mass_flow * (1.0 - self._conversion)
        
        # Product yields from cracked portion
        naphtha_yield = cracked_fraction * cfg.naphtha_selectivity
        jet_yield = cracked_fraction * cfg.jet_selectivity
        diesel_yield = cracked_fraction * cfg.diesel_selectivity
        
        # Hydrogen consumption
        # H2 for HDS: ~0.03 wt% per wt% S removed
        s_removed = (sulfur_in_ppm - self._stage1_sulfur_out_ppm) * 1e-6
        h2_hds = feed.mass_flow * s_removed * 0.03
        
        # H2 for HDN: ~0.05 wt% per wt% N removed
        n_removed = (nitrogen_in_ppm - nitrogen_out_ppm) * 1e-6
        h2_hdn = feed.mass_flow * n_removed * 0.05
        
        # H2 for saturation and cracking
        h2_cracking = feed.mass_flow * self._conversion * 0.02  # ~2% of converted feed
        
        self._h2_consumed_tph = h2_hds + h2_hdn + h2_cracking
        
        # === OUTPUT STREAMS ===
        # Clean naphtha product
        naphtha_stream = Stream(
            id=f"{self.unit_id}_naphtha",
            name=f"{self.name} Naphtha",
            from_unit=self.unit_id,
            to_unit="nht",
            mass_flow=naphtha_yield,
            temperature=cfg.stage2_temperature_c - 20.0,
            pressure=15.0,
            phase="liquid",
            api_gravity=55.0,  # Light naphtha
            sulfur_wt=self._stage1_sulfur_out_ppm * 1e-6,
            nitrogen_ppm=nitrogen_out_ppm * 0.5,
            lt_naphtha_wt=1.0,  # Pure naphtha
            # Quality
            ron=(feed.api_gravity * 0.5 + 30),  # Approximate
        )
        
        # Jet fuel product
        jet_stream = Stream(
            id=f"{self.unit_id}_jet",
            name=f"{self.name} Jet Fuel",
            from_unit=self.unit_id,
            to_unit="product_blend",
            mass_flow=jet_yield,
            temperature=cfg.stage2_temperature_c - 20.0,
            pressure=15.0,
            phase="liquid",
            api_gravity=45.0,
            sulfur_wt=self._stage1_sulfur_out_ppm * 1e-6,
            kero_wt=1.0,
            freeze_point_c=-50.0,  # Excellent freeze point
            smoke_point_mm=25.0,  # High smoke point
        )
        
        # Diesel product
        diesel_stream = Stream(
            id=f"{self.unit_id}_diesel",
            name=f"{self.name} Diesel",
            from_unit=self.unit_id,
            to_unit="product_blend",
            mass_flow=diesel_yield,
            temperature=cfg.stage2_temperature_c - 20.0,
            pressure=15.0,
            phase="liquid",
            api_gravity=38.0,
            sulfur_wt=self._stage1_sulfur_out_ppm * 1e-6,
            diesel_wt=1.0,
            cetane_number=65.0,  # High cetane
            cloud_point_c=-10.0,
        )
        
        # Unconverted oil (UCO) - may be recycled
        uco_stream = Stream(
            id=f"{self.unit_id}_uco",
            name=f"{self.name} UCO",
            from_unit=self.unit_id,
            to_unit="recycle" if unconverted > 0.1 else "fuel_oil_blend",
            mass_flow=unconverted,
            temperature=cfg.stage2_temperature_c - 10.0,
            pressure=15.0,
            phase="liquid",
            api_gravity=20.0,
            sulfur_wt=self._stage1_sulfur_out_ppm * 1e-6,
            vgo_wt=0.3,
            residue_wt=0.7,
        )
        
        # Spent hydrogen stream (contains H2S, NH3)
        h2s_produced = feed.mass_flow * s_removed * (34.0/32.0)  # S → H2S
        nh3_produced = feed.mass_flow * n_removed * (17.0/14.0)  # N → NH3
        
        h2_offgas = Stream(
            id=f"{self.unit_id}_h2_offgas",
            name=f"{self.name} H2 Offgas",
            from_unit=self.unit_id,
            to_unit="amine_unit",
            mass_flow=self._h2_consumed_tph * 0.1,  # Purge stream
            temperature=40.0,
            pressure=12.0,
            phase="gas",
            h2_mol_pct=75.0,
            h2s_mol_pct=5.0,
            nh3_mol_pct=2.0,
            ch4_mol_pct=10.0,
            c2_mol_pct=5.0,
            c3_mol_pct=3.0,
        )
        
        # Update KPIs
        self.kpi.process_variable["conversion"] = self._conversion * 100.0
        self.kpi.process_variable["stage1_sulfur_ppm"] = self._stage1_sulfur_out_ppm
        self.kpi.process_variable["stage2_conversion"] = self._stage2_conversion * 100.0
        self.kpi.calculated_properties["h2_consumed"] = self._h2_consumed_tph
        self.kpi.calculated_properties["naphtha_yield"] = naphtha_yield
        self.kpi.calculated_properties["jet_yield"] = jet_yield
        self.kpi.calculated_properties["diesel_yield"] = diesel_yield
        
        product_streams = [naphtha_stream, jet_stream, diesel_stream]
        if unconverted > 0.1:
            product_streams.append(uco_stream)
        
        return product_streams, [h2_offgas]
    
    def _blend_streams(self, s1: Stream, s2: Stream) -> Stream:
        """Blend two streams together."""
        total_flow = s1.mass_flow + s2.mass_flow
        if total_flow < 0.01:
            return s1
        
        # Weighted average properties
        return Stream(
            id=f"{s1.id}_blended",
            name=f"{s1.name}+{s2.name}",
            from_unit="mixer",
            to_unit=s1.to_unit,
            mass_flow=total_flow,
            temperature=(s1.temperature * s1.mass_flow + s2.temperature * s2.mass_flow) / total_flow,
            pressure=min(s1.pressure, s2.pressure),
            phase="liquid",
            api_gravity=(s1.api_gravity * s1.mass_flow + s2.api_gravity * s2.mass_flow) / total_flow if s1.api_gravity and s2.api_gravity else s1.api_gravity,
            sulfur_wt=(s1.sulfur_wt * s1.mass_flow + s2.sulfur_wt * s2.mass_flow) / total_flow if s1.sulfur_wt and s2.sulfur_wt else s1.sulfur_wt,
            lt_naphtha_wt=(s1.lt_naphtha_wt * s1.mass_flow + s2.lt_naphtha_wt * s2.mass_flow) / total_flow,
            hv_naphtha_wt=(s1.hv_naphtha_wt * s1.mass_flow + s2.hv_naphtha_wt * s2.mass_flow) / total_flow,
            kero_wt=(s1.kero_wt * s1.mass_flow + s2.kero_wt * s2.mass_flow) / total_flow,
            diesel_wt=(s1.diesel_wt * s1.mass_flow + s2.diesel_wt * s2.mass_flow) / total_flow,
            vgo_wt=(s1.vgo_wt * s1.mass_flow + s2.vgo_wt * s2.mass_flow) / total_flow,
            residue_wt=(s1.residue_wt * s1.mass_flow + s2.residue_wt * s2.mass_flow) / total_flow,
        )
    
    def get_alarm_conditions(self) -> dict[str, tuple[float, float]]:
        """Return alarm limits for hydrocracker."""
        return {
            "stage1_temperature": (350.0, 420.0),
            "stage2_temperature": (360.0, 430.0),  # RUNAWAY RISK above 430°C
            "stage1_pressure": (100.0, 200.0),
            "conversion": (50.0, 95.0),
            "stage1_sulfur_ppm": (50.0, 100.0),  # Warning if > 50 ppm
            "h2_purity": (70.0, 100.0),
        }
    
    @property
    def summary(self) -> str:
        return (
            f"{self.name}: Conv {self._conversion*100:.1f}%, "
            f"S {self._stage1_sulfur_out_ppm:.1f}ppm, "
            f"H₂ cons {self._h2_consumed_tph:.1f} t/h"
        )

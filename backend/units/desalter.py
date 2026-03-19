"""Electrostatic Desalter Unit Model."""

from dataclasses import dataclass
from typing import Optional
from backend.core.base_unit import UnitModel, UnitConfig, UnitKPI
from backend.core.stream import Stream


@dataclass
class DesalterConfig(UnitConfig):
    """Configuration for electrostatic desalter."""
    wash_water_ratio: float = 0.05  # wt% of crude feed
    field_strength_kv: float = 25.0  # kV/cm
    temperature_c: float = 120.0
    residence_time_min: float = 20.0
    efficiency: float = 0.90  # Salt removal efficiency (85-95%)
    
    def validate(self) -> list[str]:
        errors = []
        if not 0.02 <= self.wash_water_ratio <= 0.10:
            errors.append(f"Wash water ratio {self.wash_water_ratio} out of range [0.02-0.10]")
        if not 15.0 <= self.field_strength_kv <= 35.0:
            errors.append(f"Field strength {self.field_strength_kv} out of range [15-35] kV")
        if not 100.0 <= self.temperature_c <= 150.0:
            errors.append(f"Temperature {self.temperature_c} out of range [100-150]°C")
        if not 0.80 <= self.efficiency <= 0.98:
            errors.append(f"Efficiency {self.efficiency} out of range [0.80-0.98]")
        return errors


class Desalter(UnitModel[DesalterConfig]):
    """
    Electrostatic Desalter for salt and water removal from crude oil.
    
    Mechanism:
    - Wash water mixes with crude to dissolve salts
    - High-voltage electric field coalesces water droplets
    - Settling separates brine from desalted crude
    
    Performance:
    - Salt removal: 85-95% (target < 10 PTB)
    - Water removal: >99% (target < 0.1% BS&W)
    - Typical outlet: < 5 PTB salt, < 0.1% water
    """
    
    config_class = DesalterConfig
    
    def __init__(self, config: DesalterConfig):
        super().__init__(config)
        self._salt_removed_tph: float = 0.0
        self._water_removed_tph: float = 0.0
    
    def _execute(self, inlet_streams: list[Stream]) -> tuple[list[Stream], list[Stream]]:
        """Execute desalter simulation."""
        if len(inlet_streams) != 1:
            raise ValueError("Desalter requires exactly 1 inlet stream (crude feed)")
        
        feed = inlet_streams[0]
        cfg = self.config
        
        # Calculate salt in feed (convert PTB to mass fraction)
        # 1 PTB ≈ 2.85 g/m³ ≈ 2.85e-6 mass fraction for typical crude
        salt_in_wt = feed.salt_ptb * 2.85e-6 if feed.salt_ptb else 0.0
        salt_in_tph = feed.mass_flow * salt_in_wt
        
        # Salt removal efficiency
        salt_out_tph = salt_in_tph * (1.0 - cfg.efficiency)
        self._salt_removed_tph = salt_in_tph - salt_out_tph
        
        # Water balance
        wash_water_tph = feed.mass_flow * cfg.wash_water_ratio
        water_in_feed = feed.water_wt * feed.mass_flow if feed.water_wt else 0.0
        total_water_in = water_in_feed + wash_water_tph
        
        # Water removal (assume 99%+ efficiency)
        water_removal_eff = 0.995
        water_out_tph = total_water_in * (1.0 - water_removal_eff)
        self._water_removed_tph = total_water_in - water_out_tph
        
        # Brine stream (removed water + dissolved salts)
        brine_flow = water_out_tph + (salt_in_tph - salt_out_tph)
        brine_stream = Stream(
            id=f"{self.unit_id}_brine",
            name=f"{self.name} Brine",
            from_unit=self.unit_id,
            to_unit="wastewater",
            mass_flow=brine_flow,
            temperature=cfg.temperature_c - 5.0,  # Slight cooling
            pressure=1.5,  # Near atmospheric
            phase="liquid_aqueous",
            water_wt=0.95,  # 95% water
            salt_ptb=(salt_in_tph - salt_out_tph) / brine_flow * 350000 if brine_flow > 0 else 0.0
        )
        
        # Desalted crude outlet
        crude_out_flow = feed.mass_flow - self._water_removed_tph
        salt_out_wt = salt_out_tph / crude_out_flow if crude_out_flow > 0 else 0.0
        salt_out_ptb = salt_out_wt / 2.85e-6 if salt_out_wt > 0 else 0.0
        water_out_wt = water_out_tph / crude_out_flow if crude_out_flow > 0 else 0.0
        
        crude_out = Stream(
            id=f"{self.unit_id}_out",
            name=f"{self.name} Outlet",
            from_unit=self.unit_id,
            to_unit="preheat_train",
            mass_flow=crude_out_flow,
            temperature=cfg.temperature_c,
            pressure=feed.pressure - 0.2,  # Small pressure drop
            phase="liquid",
            api_gravity=feed.api_gravity,
            sulfur_wt=feed.sulfur_wt,
            nitrogen_ppm=feed.nitrogen_ppm,
            metals_ppm=feed.metals_ppm,
            salt_ptb=salt_out_ptb,
            water_wt=water_out_wt,
            # Copy composition fractions
            gas_wt=feed.gas_wt,
            lpg_wt=feed.lpg_wt,
            lt_naphtha_wt=feed.lt_naphtha_wt,
            hv_naphtha_wt=feed.hv_naphtha_wt,
            kero_wt=feed.kero_wt,
            diesel_wt=feed.diesel_wt,
            vgo_wt=feed.vgo_wt,
            residue_wt=feed.residue_wt
        )
        
        # Update KPIs
        self.kpi.process_variable["outlet_salt_ptb"] = salt_out_ptb
        self.kpi.process_variable["outlet_water_wt"] = water_out_wt * 100.0  # as %
        self.kpi.process_variable["wash_water_rate"] = wash_water_tph
        self.kpi.calculated_properties["salt_removed"] = self._salt_removed_tph
        self.kpi.calculated_properties["water_removed"] = self._water_removed_tph
        
        return [crude_out], [brine_stream]
    
    def get_alarm_conditions(self) -> dict[str, tuple[float, float]]:
        """Return alarm limits for desalter."""
        return {
            "outlet_salt_ptb": (10.0, 20.0),  # Soft: 10 PTB, Hard: 20 PTB
            "outlet_water_wt": (0.15, 0.30),  # Soft: 0.15%, Hard: 0.30%
            "temperature": (100.0, 150.0),
            "field_strength_kv": (15.0, 35.0)
        }
    
    @property
    def summary(self) -> str:
        return (
            f"{self.name}: Salt {self.kpi.process_variable.get('outlet_salt_ptb', 0):.1f} PTB "
            f"(removal {self.config.efficiency*100:.1f}%), "
            f"Water {self.kpi.process_variable.get('outlet_water_wt', 0):.2f}%"
        )

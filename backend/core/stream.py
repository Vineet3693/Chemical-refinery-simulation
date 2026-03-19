"""
ChemRAG Refinery Simulator - Core Stream Dataclass
The backbone of the entire simulation - every unit reads inlets and writes outlets.
A unit NEVER mutates an inlet stream.
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from enum import Enum


class Phase(Enum):
    LIQUID = "liquid"
    VAPOR = "vapor"
    MIXED = "mixed"
    GAS = "gas"


@dataclass
class Stream:
    """
    Stream object with five field groups:
    - identity: id, name, from_unit, to_unit, active, phase
    - flow: mass_flow(t/h), vol_flow(m³/h), T(°C), P(bar)
    - physical: density(kg/m³), API, viscosity(cSt), enthalpy(kJ/kg)
    - composition: wt fractions of crude fractions
    - quality: sulfur_wt(ppm), nitrogen_ppm, metals_ppm, H2_mol_pct
    - derived: energy_flow(MW), watson_K, product_value($) [computed]
    """
    
    # Identity
    id: str
    name: str
    from_unit: Optional[str] = None
    to_unit: Optional[str] = None
    active: bool = True
    phase: Phase = Phase.LIQUID
    
    # Flow properties
    mass_flow: float = 0.0  # t/h
    vol_flow: float = 0.0   # m³/h
    extra: Dict[str, Any] = field(default_factory=dict)
    temperature: float = 25.0  # °C
    pressure: float = 1.013    # bar
    
    # Physical properties
    density: float = 850.0     # kg/m³
    api_gravity: float = 35.0
    viscosity: float = 2.5     # cSt
    enthalpy: float = 0.0      # kJ/kg
    
    # Composition - weight fractions (must sum to ~1.0)
    gas_wt: float = 0.0
    lpg_wt: float = 0.0
    lt_naphtha_wt: float = 0.0  # Light naphtha (IBP-70°C)
    hv_naphtha_wt: float = 0.0  # Heavy naphtha (70-180°C)
    kero_wt: float = 0.0        # Kerosene/Jet fuel (180-240°C)
    diesel_wt: float = 0.0      # Diesel/LGO (240-340°C)
    vgo_wt: float = 0.0         # VGO (340-540°C)
    residue_wt: float = 0.0     # Residue (>540°C)
    
    # Quality parameters
    sulfur_wt: float = 0.0      # ppm
    nitrogen_ppm: float = 0.0
    metals_ppm: float = 0.0     # Ni+V+Fe
    h2_mol_pct: float = 0.0
    
    # Additional metadata
    user_data: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Calculate derived properties after initialization"""
        self._calculate_derived_properties()
    
    def _calculate_derived_properties(self):
        """Calculate derived properties from base values"""
        # Watson Characterization Factor
        if self.density > 0 and self.viscosity > 0:
            # Approximate Watson K from API and mean average boiling point
            # K = (Tb^(1/3)) / SG where Tb is in Rankine
            sg = 141.5 / (self.api_gravity + 131.5)
            # Simplified estimate
            self.watson_k = (self.api_gravity + 460) ** (1/3) / sg
        else:
            self.watson_k = 11.9  # default
        
        # Energy flow (MW) - simplified
        # Assuming average heating value ~42 MJ/kg for hydrocarbons
        self.energy_flow = self.mass_flow * 42.0 / 3600.0  # MW
        
        # Volume flow from mass flow and density
        if self.density > 0:
            self.vol_flow = (self.mass_flow * 1000) / self.density  # m³/h
        
        # Check composition sum
        comp_sum = (self.gas_wt + self.lpg_wt + self.lt_naphtha_wt + 
                   self.hv_naphtha_wt + self.kero_wt + self.diesel_wt + 
                   self.vgo_wt + self.residue_wt)
        if abs(comp_sum - 1.0) > 0.01 and comp_sum > 0:
            # Normalize if not zero
            if comp_sum > 0:
                self.gas_wt /= comp_sum
                self.lpg_wt /= comp_sum
                self.lt_naphtha_wt /= comp_sum
                self.hv_naphtha_wt /= comp_sum
                self.kero_wt /= comp_sum
                self.diesel_wt /= comp_sum
                self.vgo_wt /= comp_sum
                self.residue_wt /= comp_sum
    
    def copy(self) -> 'Stream':
        """Create a deep copy of this stream"""
        return Stream(
            id=f"{self.id}_copy",
            name=f"{self.name}_copy",
            from_unit=self.from_unit,
            to_unit=self.to_unit,
            active=self.active,
            phase=self.phase,
            mass_flow=self.mass_flow,
            vol_flow=self.vol_flow,
            temperature=self.temperature,
            pressure=self.pressure,
            density=self.density,
            api_gravity=self.api_gravity,
            viscosity=self.viscosity,
            enthalpy=self.enthalpy,
            gas_wt=self.gas_wt,
            lpg_wt=self.lpg_wt,
            lt_naphtha_wt=self.lt_naphtha_wt,
            hv_naphtha_wt=self.hv_naphtha_wt,
            kero_wt=self.kero_wt,
            diesel_wt=self.diesel_wt,
            vgo_wt=self.vgo_wt,
            residue_wt=self.residue_wt,
            sulfur_wt=self.sulfur_wt,
            nitrogen_ppm=self.nitrogen_ppm,
            metals_ppm=self.metals_ppm,
            h2_mol_pct=self.h2_mol_pct,
            user_data=self.user_data.copy()
        )
    
    def get_product_value(self, prices: Dict[str, float]) -> float:
        """Calculate approximate product value based on composition"""
        value = 0.0
        value += self.gas_wt * self.mass_flow * prices.get('fuel_gas', 0.0)
        value += self.lpg_wt * self.mass_flow * prices.get('lpg', 0.0)
        value += self.lt_naphtha_wt * self.mass_flow * prices.get('naphtha', 0.0)
        value += self.hv_naphtha_wt * self.mass_flow * prices.get('reformate', 0.0)
        value += self.kero_wt * self.mass_flow * prices.get('jet', 0.0)
        value += self.diesel_wt * self.mass_flow * prices.get('diesel', 0.0)
        value += self.vgo_wt * self.mass_flow * prices.get('vgo', 0.0)
        value += self.residue_wt * self.mass_flow * prices.get('fuel_oil', 0.0)
        return value
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'name': self.name,
            'from_unit': self.from_unit,
            'to_unit': self.to_unit,
            'active': self.active,
            'phase': self.phase.value,
            'mass_flow': self.mass_flow,
            'vol_flow': self.vol_flow,
            'temperature': self.temperature,
            'pressure': self.pressure,
            'density': self.density,
            'api_gravity': self.api_gravity,
            'viscosity': self.viscosity,
            'enthalpy': self.enthalpy,
            'gas_wt': self.gas_wt,
            'lpg_wt': self.lpg_wt,
            'lt_naphtha_wt': self.lt_naphtha_wt,
            'hv_naphtha_wt': self.hv_naphtha_wt,
            'kero_wt': self.kero_wt,
            'diesel_wt': self.diesel_wt,
            'vgo_wt': self.vgo_wt,
            'residue_wt': self.residue_wt,
            'sulfur_wt': self.sulfur_wt,
            'nitrogen_ppm': self.nitrogen_ppm,
            'metals_ppm': self.metals_ppm,
            'h2_mol_pct': self.h2_mol_pct,
            'energy_flow': self.energy_flow,
            'watson_k': self.watson_k,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Stream':
        """Create Stream from dictionary"""
        phase = Phase(data.pop('phase', 'liquid')) if isinstance(data.get('phase'), str) else data.get('phase', Phase.LIQUID)
        return cls(phase=phase, **data)
    
    @classmethod
    def from_feed(cls, feed: 'Stream', name: str, mass_flow: float = None, 
                  temperature: float = None, extra: Dict[str, Any] = None, **kwargs) -> 'Stream':
        """
        Create a product stream from a feed stream, inheriting properties.
        
        Args:
            feed: The feed stream to copy properties from
            name: Name for the new stream
            mass_flow: Optional new mass flow (defaults to feed's mass_flow)
            temperature: Optional new temperature
            extra: Optional extra dict to merge into user_data
            **kwargs: Additional properties to override
        """
        import uuid
        return cls(
            id=str(uuid.uuid4())[:8],
            name=name,
            from_unit=feed.to_unit,
            to_unit=None,
            active=feed.active,
            phase=Phase(extra.get('phase', 'liquid')) if extra and 'phase' in extra else feed.phase,
            mass_flow=mass_flow if mass_flow is not None else feed.mass_flow,
            temperature=temperature if temperature is not None else feed.temperature,
            pressure=feed.pressure,
            density=feed.density,
            api_gravity=feed.api_gravity,
            viscosity=feed.viscosity,
            enthalpy=feed.enthalpy,
            gas_wt=kwargs.get('gas_wt', 0.0),
            lpg_wt=kwargs.get('lpg_wt', 0.0),
            lt_naphtha_wt=kwargs.get('lt_naphtha_wt', 0.0),
            hv_naphtha_wt=kwargs.get('hv_naphtha_wt', 0.0),
            kero_wt=kwargs.get('kero_wt', 0.0),
            diesel_wt=kwargs.get('diesel_wt', 0.0),
            vgo_wt=kwargs.get('vgo_wt', 0.0),
            residue_wt=kwargs.get('residue_wt', 0.0),
            sulfur_wt=kwargs.get('sulfur_wt', feed.sulfur_wt),
            nitrogen_ppm=kwargs.get('nitrogen_ppm', feed.nitrogen_ppm),
            metals_ppm=kwargs.get('metals_ppm', feed.metals_ppm),
            h2_mol_pct=kwargs.get('h2_mol_pct', feed.h2_mol_pct),
            user_data=extra.copy() if extra else {}
        )

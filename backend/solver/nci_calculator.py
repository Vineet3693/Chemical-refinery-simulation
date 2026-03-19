"""Nelson Complexity Index Calculator."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class UnitComplexity:
    """Complexity factor for a refinery unit."""
    unit_name: str
    capacity: float  # kbpstream-day or t/h
    complexity_factor: float  # Nelson factor
    base_unit: str = "CDU"  # Reference unit


class NelsonComplexityCalculator:
    """
    Calculate Nelson Complexity Index (NCI) for a refinery.
    
    NCI = Σ (capacity_i / capacity_CDU) × complexity_factor_i
    
    Complexity factors (typical values):
    - CDU/VDU: 1.0 (base)
    - Vacuum Distillation: 2.0
    - Thermal Cracking (Coker): 4.5-6.0
    - FCC: 4.0-5.0
    - Hydrocracker: 6.0-8.0
    - Catalytic Reformer: 5.0
    - Hydrotreater: 2.0-3.0
    - Isomerization: 5.0
    - Alkylation: 8.0-10.0
    - Lube Plant: 10.0-20.0
    - H2 Plant: 5.0
    - SRU: 1.0-2.0
    
    Interpretation:
    - NCI < 5: Simple refinery (hydroskimming)
    - NCI 5-10: Complex refinery (conversion)
    - NCI > 10: Very complex refinery (deep conversion)
    - NCI > 15: Ultra-complex (petrochemical integration)
    
    Example: Jamnagar R1 (Reliance) has NCI ≈ 21.1
    """
    
    # Standard Nelson complexity factors
    COMPLEXITY_FACTORS = {
        'cd': 1.0,           # Atmospheric distillation (base)
        'vdu': 2.0,          # Vacuum distillation
        'fcc': 4.5,          # Fluid catalytic cracker
        'hcu': 6.5,          # Hydrocracker
        'coker': 5.0,        # Delayed coker
        'reformer': 5.0,     # Catalytic reformer
        'isom': 5.0,         # Isomerization
        'nht': 2.5,          # Naphtha hydrotreater
        'dht': 2.5,          # Diesel hydrotreater
        'kero_ht': 2.5,      # Kerosene hydrotreater
        'hdt': 2.5,          # Generic hydrotreater
        'amine': 1.5,        # Amine treating
        'sru': 1.5,          # Sulfur recovery (Claus)
        'sws': 1.0,          # Sour water stripper
        'gas_plant': 1.5,    # Gas plant/LPG recovery
        'h2_plant': 5.0,     # Hydrogen plant
        'alkylation': 9.0,   # Alkylation unit
        'aromatics': 6.0,    # Aromatics extraction (BTX)
        'lube': 15.0,        # Lube oil plant
        'asphalt': 2.0,      # Asphalt/blowing
        'desalter': 0.5,     # Desalter (minor contribution)
        'preheat': 0.3,      # Preheat train (minor)
        'blending': 0.5,     # Product blending
    }
    
    def __init__(self, cdu_capacity: float):
        """
        Initialize with CDU capacity as reference.
        
        Args:
            cdu_capacity: CDU capacity in kbpstream-day or consistent units
        """
        self.cdu_capacity = cdu_capacity
        self._units: list[UnitComplexity] = []
    
    def add_unit(
        self,
        unit_name: str,
        capacity: float,
        custom_factor: Optional[float] = None
    ) -> 'NelsonComplexityCalculator':
        """
        Add a unit to the complexity calculation.
        
        Args:
            unit_name: Name/type of unit (e.g., 'fcc', 'hcu')
            capacity: Capacity in same units as CDU
            custom_factor: Optional custom complexity factor
            
        Returns:
            Self for method chaining
        """
        unit_key = unit_name.lower().replace(' ', '_').replace('-', '_')
        
        if custom_factor is not None:
            factor = custom_factor
        else:
            factor = self.COMPLEXITY_FACTORS.get(unit_key, 1.0)
        
        self._units.append(UnitComplexity(
            unit_name=unit_name,
            capacity=capacity,
            complexity_factor=factor,
            base_unit="CDU"
        ))
        
        return self
    
    def calculate_nci(self) -> float:
        """
        Calculate the Nelson Complexity Index.
        
        Returns:
            NCI value (dimensionless)
        """
        if self.cdu_capacity <= 0:
            return 0.0
        
        nci = 1.0  # Base CDU contributes 1.0
        
        for unit in self._units:
            capacity_ratio = unit.capacity / self.cdu_capacity
            contribution = capacity_ratio * unit.complexity_factor
            nci += contribution
        
        return nci
    
    def get_breakdown(self) -> dict[str, float]:
        """
        Get NCI contribution breakdown by unit.
        
        Returns:
            Dictionary mapping unit names to their NCI contributions
        """
        if self.cdu_capacity <= 0:
            return {}
        
        breakdown = {'CDU': 1.0}  # Base contribution
        
        for unit in self._units:
            capacity_ratio = unit.capacity / self.cdu_capacity
            contribution = capacity_ratio * unit.complexity_factor
            breakdown[unit.unit_name] = contribution
        
        return breakdown
    
    def get_complexity_category(self) -> str:
        """
        Classify refinery complexity.
        
        Returns:
            Category string
        """
        nci = self.calculate_nci()
        
        if nci < 5.0:
            return "Simple (Hydroskimming)"
        elif nci < 10.0:
            return "Complex (Conversion)"
        elif nci < 15.0:
            return "Very Complex (Deep Conversion)"
        elif nci < 20.0:
            return "Ultra-Complex"
        else:
            return "Mega-Complex (Petrochemical Integration)"
    
    def compare_to_benchmark(self, benchmark_nci: float) -> dict[str, float]:
        """
        Compare to a benchmark refinery.
        
        Args:
            benchmark_nci: NCI of benchmark refinery
            
        Returns:
            Dictionary with comparison metrics
        """
        nci = self.calculate_nci()
        
        return {
            'this_nci': nci,
            'benchmark_nci': benchmark_nci,
            'difference': nci - benchmark_nci,
            'ratio': nci / benchmark_nci if benchmark_nci > 0 else 0.0,
            'percent_of_benchmark': (nci / benchmark_nci * 100) if benchmark_nci > 0 else 0.0
        }
    
    @classmethod
    def get_india_benchmarks(cls) -> dict[str, dict]:
        """
        Get NCI benchmarks for major Indian refineries.
        
        Returns:
            Dictionary of refinery names to their details
        """
        return {
            'Jamnagar_R1': {
                'operator': 'Reliance',
                'capacity_mtpa': 33.0,
                'nci': 21.1,
                'description': 'World\\'s most complex refinery'
            },
            'Jamnagar_R2': {
                'operator': 'Reliance',
                'capacity_mtpa': 37.0,
                'nci': 18.5,
                'description': 'Export-oriented complex'
            },
            'Panipat': {
                'operator': 'IOCL',
                'capacity_mtpa': 15.0,
                'nci': 10.3,
                'description': 'Major PSU complex'
            },
            'Kochi': {
                'operator': 'BPCL',
                'capacity_mtpa': 15.5,
                'nci': 9.8,
                'description': 'Coastal complex'
            },
            'Mumbai': {
                'operator': 'BPCL',
                'capacity_mtpa': 12.0,
                'nci': 10.1,
                'description': 'Metro refinery'
            },
            'Visakhapatnam': {
                'operator': 'HPCL',
                'capacity_mtpa': 8.33,
                'nci': 9.1,
                'description': 'East coast complex'
            },
            'Mathura': {
                'operator': 'IOCL',
                'capacity_mtpa': 8.0,
                'nci': 8.5,
                'description': 'Landlocked refinery'
            },
            'Chennai': {
                'operator': 'CPCL',
                'capacity_mtpa': 11.5,
                'nci': 9.2,
                'description': 'South India hub'
            },
            'Paradip': {
                'operator': 'IOCL',
                'capacity_mtpa': 15.0,
                'nci': 11.0,
                'description': 'New deep-conversion complex'
            },
            'Bhatinda': {
                'operator': 'HPCL',
                'capacity_mtpa': 9.0,
                'nci': 10.5,
                'description': 'North India complex'
            }
        }

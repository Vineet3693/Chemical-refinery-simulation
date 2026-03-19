"""Blending Mathematics for Product Quality Calculation."""

from dataclasses import dataclass
from typing import Optional
import math


@dataclass
class BlendComponent:
    """A component stream in a blend."""
    stream_id: str
    flow_rate: float  # t/h or bbl/h
    property_value: float  # Property of interest (e.g., RON, sulfur)
    
    @property
    def weight_fraction(self, total_flow: float) -> float:
        return self.flow_rate / total_flow if total_flow > 0 else 0.0


class BlendingCalculator:
    """
    Calculate blended product properties using various blending indices.
    
    Different properties blend differently:
    - Linear: density, sulfur, nitrogen (mass-weighted average)
    - Non-linear: octane, cetane, viscosity, flash point (require indices)
    """
    
    @staticmethod
    def linear_blend(components: list[BlendComponent]) -> float:
        """
        Linear blending by mass fraction.
        
        Used for: sulfur, nitrogen, density, metals
        """
        total_flow = sum(c.flow_rate for c in components)
        if total_flow < 1e-10:
            return 0.0
        
        weighted_sum = sum(
            c.property_value * c.flow_rate 
            for c in components
        )
        return weighted_sum / total_flow
    
    @staticmethod
    def octane_blend(components: list[BlendComponent]) -> float:
        """
        Calculate blended Research Octane Number (RON).
        
        Uses blending octane numbers with interaction terms.
        Simplified model: linear blending with octane index.
        
        For more accuracy, use:
        RON_blend = Σ(wi × Bi) + ΣΣ(wi × wj × kij)
        where Bi is blending octane and kij are interaction coefficients.
        """
        total_flow = sum(c.flow_rate for c in components)
        if total_flow < 1e-10:
            return 0.0
        
        # Convert RON to octane blending index (OBI)
        # OBI = RON^2.5 / 100^1.5 (empirical correlation)
        obi_sum = 0.0
        for comp in components:
            ron = comp.property_value
            obi = (ron ** 2.5) / (100 ** 1.5)
            obi_sum += obi * comp.flow_rate
        
        obi_blend = obi_sum / total_flow
        
        # Convert back to RON
        ron_blend = (obi_blend * (100 ** 1.5)) ** (1/2.5)
        return min(ron_blend, 120.0)  # Cap at reasonable maximum
    
    @staticmethod
    def cetane_blend(components: list[BlendComponent]) -> float:
        """
        Calculate blended Cetane Number.
        
        Uses linear blending index with aromatic correction.
        """
        total_flow = sum(c.flow_rate for c in components)
        if total_flow < 1e-10:
            return 0.0
        
        # Simple linear blending (good approximation for diesel)
        cn_sum = sum(c.property_value * c.flow_rate for c in components)
        return cn_sum / total_flow
    
    @staticmethod
    def viscosity_blend(
        components: list[BlendComponent],
        temperature_c: float = 40.0
    ) -> float:
        """
        Calculate blended kinematic viscosity using Refutas equation.
        
        Steps:
        1. Convert viscosity to Viscosity Blending Number (VBN)
        2. Blend VBN linearly
        3. Convert back to viscosity
        
        VBN = 14.534 × ln(ln(v + 0.8)) + 10.975
        where v is viscosity in cSt
        """
        total_flow = sum(c.flow_rate for c in components)
        if total_flow < 1e-10:
            return 0.0
        
        vbn_sum = 0.0
        for comp in components:
            nu = comp.property_value  # viscosity in cSt
            if nu > 0.5:  # Valid range for Refutas
                vbn = 14.534 * math.log(math.log(nu + 0.8)) + 10.975
                vbn_sum += vbn * comp.flow_rate
        
        vbn_blend = vbn_sum / total_flow
        
        # Convert back to viscosity
        # v = exp(exp((VBN - 10.975) / 14.534)) - 0.8
        try:
            nu_blend = math.exp(math.exp((vbn_blend - 10.975) / 14.534)) - 0.8
            return max(nu_blend, 0.5)  # Minimum viscosity
        except (ValueError, OverflowError):
            # Fallback to linear blend
            return BlendingCalculator.linear_blend(components)
    
    @staticmethod
    def flash_point_blend(components: list[BlendComponent]) -> float:
        """
        Calculate blended flash point using Huibers equation.
        
        FP_blend = 1 / Σ(wi / FP_i)
        where FP is in Kelvin
        
        Lower flash point components dominate the blend.
        """
        total_flow = sum(c.flow_rate for c in components)
        if total_flow < 1e-10:
            return 0.0
        
        reciprocal_sum = 0.0
        for comp in components:
            fp_k = comp.property_value + 273.15  # Convert to Kelvin
            if fp_k > 200.0:  # Reasonable minimum
                weight_frac = comp.flow_rate / total_flow
                reciprocal_sum += weight_frac / fp_k
        
        if reciprocal_sum > 0:
            fp_blend_k = 1.0 / reciprocal_sum
            return fp_blend_k - 273.15  # Convert back to Celsius
        else:
            return BlendingCalculator.linear_blend(components)
    
    @staticmethod
    def pour_point_blend(components: list[BlendComponent]) -> float:
        """
        Calculate blended pour point.
        
        Pour point blends non-linearly; higher pour points dominate.
        Empirical correlation: PP_blend ≈ max(PP_i) - 3°C per equal component
        """
        if not components:
            return 0.0
        
        # Simplified: weighted average with bias toward highest
        total_flow = sum(c.flow_rate for c in components)
        if total_flow < 1e-10:
            return 0.0
        
        # Find maximum pour point
        max_pp = max(c.property_value for c in components)
        
        # Weighted average
        avg_pp = sum(c.property_value * c.flow_rate for c in components) / total_flow
        
        # Blend is closer to max than linear average
        return 0.7 * max_pp + 0.3 * avg_pp
    
    @staticmethod
    def density_blend(components: list[BlendComponent]) -> float:
        """
        Calculate blended density (mass-weighted average).
        
        For volumetric blending, would need to convert to specific volume first.
        """
        return BlendingCalculator.linear_blend(components)
    
    @staticmethod
    def sulfur_blend(components: list[BlendComponent]) -> float:
        """
        Calculate blended sulfur content (mass-weighted average).
        """
        return BlendingCalculator.linear_blend(components)
    
    @staticmethod
    def check_spec(
        value: float,
        spec_min: Optional[float] = None,
        spec_max: Optional[float] = None,
        margin: float = 0.05
    ) -> tuple[bool, str]:
        """
        Check if a property meets specification.
        
        Args:
            value: Actual property value
            spec_min: Minimum specification limit (None if no minimum)
            spec_max: Maximum specification limit (None if no maximum)
            margin: Required safety margin as fraction (default 5%)
            
        Returns:
            (meets_spec, message)
        """
        issues = []
        
        if spec_min is not None:
            min_with_margin = spec_min * (1 + margin)
            if value < min_with_margin:
                issues.append(f"Below minimum {spec_min} (with margin: {min_with_margin:.1f})")
        
        if spec_max is not None:
            max_with_margin = spec_max * (1 - margin)
            if value > max_with_margin:
                issues.append(f"Above maximum {spec_max} (with margin: {max_with_margin:.1f})")
        
        if issues:
            return False, "; ".join(issues)
        else:
            return True, "Meets specification"

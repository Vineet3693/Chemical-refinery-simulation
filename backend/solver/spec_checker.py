"""Product Specification Checker for BS-VI, Euro 6, and Jet A-1."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ProductSpec:
    """Specification limit for a product property."""
    property_name: str
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    unit: str = ""
    critical: bool = False  # Critical quality attribute


@dataclass
class ProductStandard:
    """Complete product standard specification."""
    name: str
    region: str
    effective_date: str
    properties: list[ProductSpec]


class SpecChecker:
    """
    Check product qualities against regulatory specifications.
    
    Supported standards:
    - BS-VI (India 2020): Petrol, Diesel
    - Euro 6 (Europe): Petrol, Diesel
    - Jet A-1 (ASTM D1655 / DEF STAN 91-91)
    - LPG (IS 4576)
    """
    
    # BS-VI India Specifications (2020 onwards)
    BS_VI_PETROL = ProductStandard(
        name="BS-VI Petrol",
        region="India",
        effective_date="2020-04-01",
        properties=[
            ProductSpec("RON", min_value=91.0, unit="", critical=True),
            ProductSpec("Sulfur", max_value=10.0, unit="ppm", critical=True),
            ProductSpec("Benzene", max_value=1.0, unit="vol%"),
            ProductSpec("Aromatics", max_value=35.0, unit="vol%"),
            ProductSpec("Olefins", max_value=18.0, unit="vol%"),
            ProductSpec("Oxygenates", max_value=27.0, unit="vol%"),
            ProductSpec("Methanol", max_value=3.0, unit="vol%"),
            ProductSpec("RVP_summer", max_value=60.0, unit="kPa"),
            ProductSpec("RVP_winter", max_value=90.0, unit="kPa"),
            ProductSpec("Distillation_E70", max_value=45.0, unit="vol%"),
            ProductSpec("Distillation_E100", min_value=75.0, unit="vol%"),
        ]
    )
    
    BS_VI_DIESEL = ProductStandard(
        name="BS-VI Diesel",
        region="India",
        effective_date="2020-04-01",
        properties=[
            ProductSpec("Cetane Number", min_value=51.0, unit="", critical=True),
            ProductSpec("Sulfur", max_value=10.0, unit="ppm", critical=True),
            ProductSpec("Density_15C", min_value=820.0, max_value=845.0, unit="kg/m³"),
            ProductSpec("Viscosity_40C", min_value=2.0, max_value=4.5, unit="cSt"),
            ProductSpec("Flash_Point", min_value=60.0, unit="°C"),
            ProductSpec("CFPP_summer", max_value=-5.0, unit="°C"),
            ProductSpec("CFPP_winter", max_value=-15.0, unit="°C"),
            ProductSpec("PAH", max_value=8.0, unit="wt%"),
            ProductSpec("FAME", max_value=7.0, unit="vol%"),
            ProductSpec("Ash", max_value=0.01, unit="wt%"),
        ]
    )
    
    # Euro 6 Specifications
    EURO6_PETROL = ProductStandard(
        name="Euro 6 Petrol",
        region="Europe",
        effective_date="2014-09-01",
        properties=[
            ProductSpec("RON", min_value=95.0, unit=""),
            ProductSpec("MON", min_value=85.0, unit=""),
            ProductSpec("Sulfur", max_value=10.0, unit="ppm", critical=True),
            ProductSpec("Benzene", max_value=1.0, unit="vol%"),
            ProductSpec("Aromatics", max_value=35.0, unit="vol%"),
            ProductSpec("Olefins", max_value=18.0, unit="vol%"),
            ProductSpec("Oxygen", max_value=3.7, unit="wt%"),
            ProductSpec("Ethanol", max_value=10.0, unit="vol%"),
        ]
    )
    
    EURO6_DIESEL = ProductStandard(
        name="Euro 6 Diesel",
        region="Europe",
        effective_date="2014-09-01",
        properties=[
            ProductSpec("Cetane Number", min_value=51.0, unit=""),
            ProductSpec("Sulfur", max_value=10.0, unit="ppm", critical=True),
            ProductSpec("Density_15C", min_value=820.0, max_value=845.0, unit="kg/m³"),
            ProductSpec("Viscosity_40C", min_value=2.0, max_value=4.5, unit="cSt"),
            ProductSpec("Flash_Point", min_value=55.0, unit="°C"),
            ProductSpec("CFPP_class_dependent", max_value=-20.0, unit="°C"),
            ProductSpec("PAH", max_value=8.0, unit="wt%"),
            ProductSpec("FAME", max_value=7.0, unit="vol%"),
        ]
    )
    
    # Jet A-1 Specifications (ASTM D1655)
    JET_A1 = ProductStandard(
        name="Jet A-1",
        region="International",
        effective_date="Current",
        properties=[
            ProductSpec("Freeze_Point", max_value=-47.0, unit="°C", critical=True),
            ProductSpec("Flash_Point", min_value=38.0, unit="°C", critical=True),
            ProductSpec("Density_15C", min_value=775.0, max_value=840.0, unit="kg/m³"),
            ProductSpec("Viscosity_-20C", max_value=8.0, unit="cSt"),
            ProductSpec("Sulfur", max_value=3000.0, unit="ppm"),
            ProductSpec("Mercaptan_S", max_value=0.003, unit="wt%"),
            ProductSpec("Smoke_Point", min_value=25.0, unit="mm"),
            ProductSpec("Naphthalenes", max_value=3.0, unit="vol%"),
            ProductSpec("Aromatics", max_value=25.0, unit="vol%"),
            ProductSpec("JFTOT_260C", min_value=2.5, unit="rating"),
            ProductSpec("Water_Reaction", max_value=2.0, unit="interface"),
            ProductSpec("Acidity", max_value=0.15, unit="mg KOH/g"),
        ]
    )
    
    # LPG Specifications (India IS 4576)
    LPG_INDIA = ProductStandard(
        name="LPG (Propane/Butane)",
        region="India",
        effective_date="Current",
        properties=[
            ProductSpec("Propane_Content", min_value=95.0, unit="vol%"),
            ProductSpec("H2S", max_value=0.0, unit="detected"),
            ProductSpec("Vapor_Pressure_65C", max_value=1380.0, unit="kPa"),
            ProductSpec("C5_plus", max_value=2.0, unit="vol%"),
            ProductSpec("Moisture", max_value=0.0, unit="free_water"),
            ProductSpec("Copper_Corrosion", max_value=1.0, unit="rating"),
            ProductSpec("Odor", min_value=1.0, unit="present"),
        ]
    )
    
    STANDARDS = {
        'bs_vi_petrol': BS_VI_PETROL,
        'bs_vi_diesel': BS_VI_DIESEL,
        'euro6_petrol': EURO6_PETROL,
        'euro6_diesel': EURO6_DIESEL,
        'jet_a1': JET_A1,
        'lpg_india': LPG_INDIA,
    }
    
    def check_product(
        self,
        product_type: str,
        properties: dict[str, float],
        standard_name: Optional[str] = None
    ) -> tuple[bool, list[dict]]:
        """
        Check if product meets specification.
        
        Args:
            product_type: Type of product ('petrol', 'diesel', 'jet', 'lpg')
            properties: Dictionary of measured properties
            standard_name: Optional specific standard (default based on product_type)
            
        Returns:
            (meets_all_specs, list_of_issues)
        """
        # Select standard
        if standard_name is None:
            standard_name = f"bs_vi_{product_type}"
        
        standard = self.STANDARDS.get(standard_name.lower())
        if not standard:
            return False, [{"error": f"Unknown standard: {standard_name}"}]
        
        issues = []
        all_pass = True
        
        for spec in standard.properties:
            measured = properties.get(spec.property_name)
            if measured is None:
                continue  # Property not provided
            
            passed = True
            issue_msg = ""
            
            # Check minimum
            if spec.min_value is not None:
                if measured < spec.min_value:
                    passed = False
                    issue_msg = f"{spec.property_name}: {measured} < {spec.min_value} {spec.unit} (min)"
            
            # Check maximum
            if spec.max_value is not None:
                if measured > spec.max_value:
                    passed = False
                    if issue_msg:
                        issue_msg += "; "
                    issue_msg += f"{spec.property_name}: {measured} > {spec.max_value} {spec.unit} (max)"
            
            if not passed:
                all_pass = False
                issues.append({
                    "property": spec.property_name,
                    "measured": measured,
                    "spec_min": spec.min_value,
                    "spec_max": spec.max_value,
                    "unit": spec.unit,
                    "critical": spec.critical,
                    "message": issue_msg
                })
        
        return all_pass, issues
    
    def get_compliance_report(
        self,
        product_type: str,
        properties: dict[str, float],
        standard_name: Optional[str] = None
    ) -> dict:
        """
        Generate detailed compliance report.
        
        Returns:
            Dictionary with full compliance analysis
        """
        meets_spec, issues = self.check_product(product_type, properties, standard_name)
        
        standard = self.STANDARDS.get(
            standard_name or f"bs_vi_{product_type}",
            ProductStandard(name="Unknown", region="", effective_date="", properties=[])
        )
        
        critical_issues = [i for i in issues if i.get('critical', False)]
        non_critical_issues = [i for i in issues if not i.get('critical', False)]
        
        return {
            "product_type": product_type,
            "standard": standard.name,
            "region": standard.region,
            "effective_date": standard.effective_date,
            "meets_specification": meets_spec,
            "total_properties_checked": len(standard.properties),
            "total_issues": len(issues),
            "critical_issues": len(critical_issues),
            "non_critical_issues": len(non_critical_issues),
            "critical_failures": critical_issues,
            "non_critical_failures": non_critical_issues,
            "recommendation": self._get_recommendation(meets_spec, critical_issues)
        }
    
    def _get_recommendation(self, meets_spec: bool, critical_issues: list) -> str:
        """Generate recommendation based on compliance status."""
        if meets_spec:
            return "Product meets all specifications. Approved for release."
        elif critical_issues:
            return "CRITICAL: Product fails critical specifications. DO NOT BLEND OR RELEASE. Requires reprocessing."
        else:
            return "Product fails non-critical specs. Consider blending with compliant streams or downgrading to lower grade."
    
    @classmethod
    def list_standards(cls) -> list[str]:
        """List all available standards."""
        return list(cls.STANDARDS.keys())

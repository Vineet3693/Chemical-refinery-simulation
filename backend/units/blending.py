"""
ChemRAG Refinery Simulator - Product Blending Unit Model
Blends multiple streams to meet product specifications
"""
from typing import Dict, List
from backend.core.base_unit import UnitModel, UnitConfig
from backend.core.stream import Stream


class BlendingConfig(UnitConfig):
    """Configuration for Product Blending"""
    gasoline_target_ron: float = 91.0  # BS-VI requirement
    diesel_target_cetane: float = 51.0  # BS-VI requirement
    jet_freeze_max: float = -47.0  # °C Jet A-1 spec
    sulfur_limit_gasoline: float = 10.0  # ppm (BS-VI)
    sulfur_limit_diesel: float = 10.0  # ppm (BS-VI)


class BlendingUnit(UnitModel):
    """
    Product Blending Unit
    
    Blends multiple component streams to create final products
    meeting specification requirements. Uses linear blending indices
    for octane, cetane, and other properties.
    
    Products: Gasoline, Diesel, Jet Fuel, Fuel Oil
    """
    
    def __init__(self, config: BlendingConfig):
        super().__init__("Blending", config)
        self.config: BlendingConfig = config
        
    def _blend_ron(self, components: List[Dict]) -> float:
        """Calculate blended RON using linear blending index"""
        if not components:
            return 0.0
        
        total_flow = sum(c['flow'] for c in components)
        if total_flow == 0:
            return 0.0
            
        # Linear blending approximation (simplified)
        ron_sum = sum(c['flow'] * c.get('ron', 85) for c in components)
        return ron_sum / total_flow
    
    def _blend_cetane(self, components: List[Dict]) -> float:
        """Calculate blended cetane number"""
        if not components:
            return 0.0
            
        total_flow = sum(c['flow'] for c in components)
        if total_flow == 0:
            return 0.0
            
        cetane_sum = sum(c['flow'] * c.get('cetane', 45) for c in components)
        return cetane_sum / total_flow
    
    def _blend_sulfur(self, components: List[Dict]) -> float:
        """Calculate blended sulfur (weight average)"""
        if not components:
            return 0.0
            
        total_flow = sum(c['flow'] for c in components)
        if total_flow == 0:
            return 0.0
            
        sulfur_sum = sum(c['flow'] * c.get('sulfur_ppm', 100) for c in components)
        return sulfur_sum / total_flow
    
    def simulate(self, feeds: Dict[str, Stream]) -> Dict[str, Stream]:
        """Run blending simulation"""
        
        products = {}
        
        # Gasoline blending
        gasoline_components = []
        for name, stream in feeds.items():
            if 'gasoline' in name.lower() or 'reformate' in name.lower() or 'isomerate' in name.lower():
                gasoline_components.append({
                    'flow': stream.mass_flow,
                    'ron': stream.extra.get('ron', 85),
                    'sulfur_ppm': stream.extra.get('sulfur_wt_ppm', 50),
                    'stream': stream
                })
        
        if gasoline_components:
            total_gasoline = sum(c['flow'] for c in gasoline_components)
            blended_ron = self._blend_ron(gasoline_components)
            blended_sulfur = self._blend_sulfur(gasoline_components)
            
            products['gasoline'] = Stream.from_feed(
                gasoline_components[0]['stream'],
                f"{self.name}_gasoline",
                mass_flow=total_gasoline,
                extra={
                    'phase': 'liquid',
                    'ron': blended_ron,
                    'sulfur_wt_ppm': blended_sulfur,
                    'meets_bs_vi': blended_sulfur <= self.config.sulfur_limit_gasoline and blended_ron >= self.config.gasoline_target_ron
                }
            )
        
        # Diesel blending
        diesel_components = []
        for name, stream in feeds.items():
            if 'diesel' in name.lower() or 'lco' in name.lower():
                diesel_components.append({
                    'flow': stream.mass_flow,
                    'cetane': stream.extra.get('cetane', 45),
                    'sulfur_ppm': stream.extra.get('sulfur_wt_ppm', 50),
                    'density': stream.extra.get('density_kg_m3', 840),
                    'stream': stream
                })
        
        if diesel_components:
            total_diesel = sum(c['flow'] for c in diesel_components)
            blended_cetane = self._blend_cetane(diesel_components)
            blended_sulfur = self._blend_sulfur(diesel_components)
            
            products['diesel'] = Stream.from_feed(
                diesel_components[0]['stream'],
                f"{self.name}_diesel",
                mass_flow=total_diesel,
                extra={
                    'phase': 'liquid',
                    'cetane': blended_cetane,
                    'sulfur_wt_ppm': blended_sulfur,
                    'meets_bs_vi': blended_sulfur <= self.config.sulfur_limit_diesel and blended_cetane >= self.config.diesel_target_cetane
                }
            )
        
        # Jet fuel (from kerosene)
        for name, stream in feeds.items():
            if 'kerosene' in name.lower() or 'jet' in name.lower():
                products['jet_fuel'] = Stream.from_feed(
                    stream,
                    f"{self.name}_jet",
                    mass_flow=stream.mass_flow,
                    extra={
                        'phase': 'liquid',
                        'freeze_point_c': -52,
                        'flash_point_c': 42,
                        'sulfur_wt_ppm': stream.extra.get('sulfur_wt_ppm', 500)
                    }
                )
                break
        
        # LPG
        for name, stream in feeds.items():
            if 'lpg' in name.lower():
                products['lpg'] = Stream.from_feed(
                    stream,
                    f"{self.name}_lpg",
                    mass_flow=stream.mass_flow,
                    extra={'phase': 'liquid', 'c3_content_pct': 60}
                )
                break
        
        # Fuel oil (from residue streams)
        residue_components = []
        for name, stream in feeds.items():
            if 'residue' in name.lower() or 'vvr' in name.lower() or 'hco' in name.lower():
                residue_components.append({
                    'flow': stream.mass_flow,
                    'stream': stream
                })
        
        if residue_components:
            total_fuel_oil = sum(c['flow'] for c in residue_components)
            products['fuel_oil'] = Stream.from_feed(
                residue_components[0]['stream'],
                f"{self.name}_fuel_oil",
                mass_flow=total_fuel_oil,
                extra={'phase': 'liquid', 'viscosity_cst': 180}
            )
        
        # Update KPIs
        self.kpis = {
            'gasoline_ron': round(products.get('gasoline', {}).extra.get('ron', 0), 1) if products.get('gasoline') else 0,
            'diesel_cetane': round(products.get('diesel', {}).extra.get('cetane', 0), 1) if products.get('diesel') else 0,
            'total_products_t_h': sum(p.mass_flow for p in products.values())
        }
        
        return products
    
    def get_alarm_limits(self) -> Dict[str, Dict[str, float]]:
        return {
            'gasoline_ron': {'soft_low': 90, 'hard_low': 89},
            'diesel_cetane': {'soft_low': 50, 'hard_low': 48}
        }

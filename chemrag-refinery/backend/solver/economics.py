"""
ChemRAG Refinery Simulator - Economics Engine
Calculates revenue, costs, and margins.
"""
from typing import Dict, List, Any
from backend.core.stream import Stream


class EconomicsCalculator:
    """
    Calculates refinery economics including:
    - Revenue from products
    - Crude costs
    - Energy costs
    - H2 import costs
    - Variable OPEX
    - Gross and net margins
    """
    
    def __init__(self):
        # Default price ratios (vs crude benchmark)
        self.product_prices = {
            'gasoline': 1.18,
            'diesel': 1.14,
            'jet': 1.15,
            'lpg': 0.72,
            'naphtha': 0.85,
            'fuel_oil': 0.60,
            'sulfur': 40.0,  # $/t
            'coke': 35.0,    # $/t
            'reformate': 1.22,
            'isomerate': 0.98,
            'h2_import': 800.0,  # $/t
            'fuel_gas': 0.55,
        }
        
        # Cost factors
        self.fuel_price_per_GJ = 8.0  # $/GJ
        self.electricity_price = 0.08  # $/kWh
        self.variable_opex_per_t = 3.5  # $/t feed
        
    def calculate_revenue(self, product_streams: List[Stream], 
                         crude_benchmark_price: float) -> Dict[str, float]:
        """
        Calculate total revenue from all product streams.
        
        Args:
            product_streams: List of final product streams
            crude_benchmark_price: Benchmark crude price ($/bbl)
            
        Returns:
            Dictionary with revenue breakdown
        """
        revenue = {
            'gasoline': 0.0,
            'diesel': 0.0,
            'jet': 0.0,
            'lpg': 0.0,
            'naphtha': 0.0,
            'fuel_oil': 0.0,
            'other': 0.0,
            'total': 0.0,
        }
        
        for stream in product_streams:
            if not stream.active:
                continue
                
            # Convert mass flow (t/h) to bbl/day (approximate)
            bbl_per_day = stream.mass_flow * 7.0  # Rough conversion
            
            # Determine product type from composition
            if stream.gas_wt > 0.5 or stream.lpg_wt > 0.5:
                if stream.lpg_wt > stream.gas_wt:
                    price = self.product_prices['lpg'] * crude_benchmark_price
                    revenue['lpg'] += stream.mass_flow * price
                else:
                    price = self.product_prices['fuel_gas'] * crude_benchmark_price
                    revenue['other'] += stream.mass_flow * price
                    
            elif stream.lt_naphtha_wt > 0.5:
                price = self.product_prices['naphtha'] * crude_benchmark_price
                revenue['naphtha'] += stream.mass_flow * price
                
            elif stream.hv_naphtha_wt > 0.5:
                price = self.product_prices['reformate'] * crude_benchmark_price
                revenue['gasoline'] += stream.mass_flow * price
                
            elif stream.kero_wt > 0.5:
                price = self.product_prices['jet'] * crude_benchmark_price
                revenue['jet'] += stream.mass_flow * price
                
            elif stream.diesel_wt > 0.5:
                price = self.product_prices['diesel'] * crude_benchmark_price
                revenue['diesel'] += stream.mass_flow * price
                
            elif stream.vgo_wt > 0.5:
                price = self.product_prices['fuel_oil'] * crude_benchmark_price * 0.8
                revenue['fuel_oil'] += stream.mass_flow * price
                
            elif stream.residue_wt > 0.5:
                price = self.product_prices['fuel_oil'] * crude_benchmark_price
                revenue['fuel_oil'] += stream.mass_flow * price
        
        revenue['total'] = sum(v for k, v in revenue.items() if k != 'total')
        return revenue
    
    def calculate_crude_cost(self, feed_rate_t_h: float, 
                            benchmark_price: float,
                            differential: float) -> float:
        """Calculate hourly crude cost"""
        # Convert t/h to bbl/day then to $/h
        bbl_per_day = feed_rate_t_h * 7.0
        crude_price = benchmark_price + differential
        cost_per_hour = (bbl_per_day * crude_price) / 24.0
        return cost_per_hour
    
    def calculate_energy_cost(self, furnace_duty_MW: float,
                             electricity_MW: float = 0.0) -> float:
        """Calculate hourly energy cost"""
        # Furnace duty (MW) to GJ/h
        furnace_GJ_h = furnace_duty_MW * 3.6
        fuel_cost = furnace_GJ_h * self.fuel_price_per_GJ
        
        # Electricity cost
        elec_cost = electricity_MW * 1000 * self.electricity_price
        
        return fuel_cost + elec_cost
    
    def calculate_h2_cost(self, h2_deficit_t_h: float) -> float:
        """Calculate hydrogen import cost"""
        if h2_deficit_t_h <= 0:
            return 0.0
        return h2_deficit_t_h * self.product_prices['h2_import']
    
    def calculate_margins(self, revenue: Dict[str, float],
                         crude_cost: float,
                         energy_cost: float,
                         h2_cost: float,
                         feed_rate_t_h: float) -> Dict[str, float]:
        """
        Calculate gross and net margins.
        
        Returns:
            Dictionary with margin metrics
        """
        variable_opex = feed_rate_t_h * self.variable_opex_per_t
        
        gross_margin = revenue['total'] - crude_cost
        net_margin = gross_margin - energy_cost - h2_cost - variable_opex
        
        # Per barrel metrics (assuming 7 t/bbl conversion)
        feed_bbl_h = feed_rate_t_h / 7.0
        
        return {
            'revenue_total': revenue['total'],
            'revenue_breakdown': revenue,
            'crude_cost': crude_cost,
            'energy_cost': energy_cost,
            'h2_import_cost': h2_cost,
            'variable_opex': variable_opex,
            'gross_margin': gross_margin,
            'net_margin': net_margin,
            'gross_margin_per_bbl': gross_margin / feed_bbl_h if feed_bbl_h > 0 else 0,
            'net_margin_per_bbl': net_margin / feed_bbl_h if feed_bbl_h > 0 else 0,
        }
    
    def full_economic_analysis(self, 
                              product_streams: List[Stream],
                              feed_stream: Stream,
                              crude_benchmark_price: float,
                              crude_differential: float,
                              furnace_duty_MW: float,
                              h2_deficit_t_h: float = 0.0,
                              electricity_MW: float = 5.0) -> Dict[str, Any]:
        """Run complete economic analysis"""
        revenue = self.calculate_revenue(product_streams, crude_benchmark_price)
        crude_cost = self.calculate_crude_cost(
            feed_stream.mass_flow, crude_benchmark_price, crude_differential
        )
        energy_cost = self.calculate_energy_cost(furnace_duty_MW, electricity_MW)
        h2_cost = self.calculate_h2_cost(h2_deficit_t_h)
        
        margins = self.calculate_margins(
            revenue, crude_cost, energy_cost, h2_cost, feed_stream.mass_flow
        )
        
        return margins

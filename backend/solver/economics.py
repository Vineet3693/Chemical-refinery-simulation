"""
Economics Engine - Revenue, Cost, and Margin Calculations
"""
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class EconomicsResult:
    """Complete economics calculation result"""
    revenue: float  # $/h
    crude_cost: float  # $/h
    energy_cost: float  # $/h
    h2_import_cost: float  # $/h
    variable_opex: float  # $/h
    gross_margin: float  # $/bbl
    net_margin: float  # $/bbl
    total_margin: float  # $/h
    
    # Breakdown
    product_revenues: Dict[str, float]  # product -> $/h
    energy_breakdown: Dict[str, float]  # fuel_gas, electricity -> $/h


@dataclass
class ProductPrice:
    """Product price specification"""
    name: str
    price_per_bbl: float  # $/bbl
    density: float  # kg/m³ for conversion


class EconomicsEngine:
    """
    Refinery economics calculator
    
    Revenue = Σ product_flow × product_price
    Crude_cost = feed × (benchmark + differential)
    Energy_cost = fuel_gas × fuel_price + electricity × e_price
    H2_import_cost = deficit × $800/t
    Variable_opex = feed × $3.5/t
    
    Gross_margin = (Revenue - Crude_cost) / feed_bbl
    Net_margin = (Revenue - Crude_cost - Energy - H2 - Opex) / feed_bbl
    """
    
    def __init__(self):
        # Default prices (would be loaded from data/prices/products.json)
        self.product_prices: Dict[str, float] = {
            'gasoline': 1.18,  # ratio vs crude
            'diesel': 1.14,
            'atf': 1.15,
            'lpg': 0.72,
            'naphtha': 0.85,
            'fuel_oil': 0.60,
            'reformate': 1.22,
            'isomerate': 0.98,
            'coke': 0.035,  # $/kg
            'sulfur': 0.040  # $/kg
        }
        
        self.crude_benchmark = 80.0  # $/bbl Dubai benchmark
        self.fuel_gas_price = 6.0  # $/GJ
        self.electricity_price = 0.08  # $/kWh
        self.h2_import_price = 800.0  # $/t
        self.variable_opex = 3.5  # $/t feed
        
        # Density for t/h → bbl/h conversion (approximate)
        self.bbl_per_t = 7.33  # Average for crude/products
    
    def calculate(self,
                  feed_rate: float,  # t/h
                  crude_price: float,  # $/bbl
                  products: Dict[str, float],  # product_name -> flow t/h
                  fuel_gas_gj_h: float = 0.0,  # GJ/h
                  electricity_kwh_h: float = 0.0,  # kWh/h
                  h2_deficit: float = 0.0) -> EconomicsResult:  # t/h
        """
        Calculate complete refinery economics
        
        Args:
            feed_rate: Crude feed rate t/h
            crude_price: Crude cost $/bbl
            products: Dictionary of product flows (t/h)
            fuel_gas_gj_h: Fuel gas consumption GJ/h
            electricity_kwh_h: Electricity consumption kWh/h
            h2_deficit: Hydrogen import requirement t/h
        """
        
        # Revenue from products
        product_revenues = {}
        total_revenue = 0.0
        
        for product_name, flow_t_h in products.items():
            # Get price ratio or default to 1.0
            price_ratio = self.product_prices.get(product_name.lower(), 1.0)
            
            # If price is a ratio, multiply by crude price
            if price_ratio < 2.0:
                price_bbl = price_ratio * crude_price
            else:
                price_bbl = price_ratio  # Already in $/bbl
            
            # Convert t/h to bbl/h
            flow_bbl_h = flow_t_h * self.bbl_per_t
            
            revenue = flow_bbl_h * price_bbl
            product_revenues[product_name] = revenue
            total_revenue += revenue
        
        # Crude cost
        feed_bbl_h = feed_rate * self.bbl_per_t
        crude_cost = feed_bbl_h * crude_price
        
        # Energy costs
        fuel_cost = fuel_gas_gj_h * self.fuel_gas_price
        electricity_cost = electricity_kwh_h * self.electricity_price / 1000  # kWh→MWh
        energy_cost = fuel_cost + electricity_cost
        
        energy_breakdown = {
            'fuel_gas': fuel_cost,
            'electricity': electricity_cost
        }
        
        # H2 import cost
        h2_import_cost = h2_deficit * self.h2_import_price
        
        # Variable OPEX
        var_opex = feed_rate * self.variable_opex
        
        # Margins
        gross_margin_total = total_revenue - crude_cost
        net_margin_total = gross_margin_total - energy_cost - h2_import_cost - var_opex
        
        gross_margin_bbl = gross_margin_total / max(feed_bbl_h, 0.01)
        net_margin_bbl = net_margin_total / max(feed_bbl_h, 0.01)
        
        return EconomicsResult(
            revenue=total_revenue,
            crude_cost=crude_cost,
            energy_cost=energy_cost,
            h2_import_cost=h2_import_cost,
            variable_opex=var_opex,
            gross_margin=gross_margin_bbl,
            net_margin=net_margin_bbl,
            total_margin=net_margin_total,
            product_revenues=product_revenues,
            energy_breakdown=energy_breakdown
        )
    
    def breakeven_crude_price(self,
                             feed_rate: float,
                             products: Dict[str, float],
                             other_costs: float = 0.0) -> float:
        """
        Calculate breakeven crude price (where net margin = 0)
        
        Returns crude price $/bbl that makes net_margin = 0
        """
        feed_bbl_h = feed_rate * self.bbl_per_t
        
        # Total product revenue at current prices
        total_revenue = 0.0
        for product_name, flow_t_h in products.items():
            price_ratio = self.product_prices.get(product_name.lower(), 1.0)
            # Assume price ratios stay constant
            flow_bbl_h = flow_t_h * self.bbl_per_t
            total_revenue += flow_bbl_h * price_ratio  # Simplified
        
        # Breakeven: Revenue = Crude_cost + Other_costs
        # crude_price × feed_bbl_h = Revenue - Other_costs
        # crude_price = (Revenue - Other_costs) / feed_bbl_h
        
        breakeven = (total_revenue - other_costs) / max(feed_bbl_h, 0.01)
        return breakeven

"""Tests for economics calculator."""

import pytest
from backend.solver.economics import EconomicsCalculator


def test_economics_creation():
    """Test economics calculator initialization."""
    calc = EconomicsCalculator()
    assert calc is not None


def test_revenue_calculation():
    """Test revenue calculation from product flows."""
    calc = EconomicsCalculator()
    
    products = {
        "gasoline": {"flow_tph": 50.0, "price_ratio": 1.18},
        "diesel": {"flow_tph": 40.0, "price_ratio": 1.14},
        "jet": {"flow_tph": 20.0, "price_ratio": 1.15},
        "lpg": {"flow_tph": 5.0, "price_ratio": 0.72}
    }
    
    crude_price = 80.0  # $/bbl
    
    revenue = calc.calculate_revenue(products, crude_price)
    
    assert revenue > 0
    # Gasoline should be largest contributor
    assert revenue > 100.0  # At least $100/h


def test_margin_calculation():
    """Test gross and net margin calculation."""
    calc = EconomicsCalculator()
    
    # Simple scenario
    revenue_per_h = 50000.0  # $/h
    crude_cost_per_h = 35000.0  # $/h
    feed_tph = 100.0
    
    margins = calc.calculate_margins(
        revenue_per_h=revenue_per_h,
        crude_cost_per_h=crude_cost_per_h,
        feed_tph=feed_tph
    )
    
    assert margins["gross_margin_per_bbl"] > 0
    assert margins["net_margin_per_bbl"] <= margins["gross_margin_per_bbl"]


def test_energy_cost():
    """Test energy cost calculation."""
    calc = EconomicsCalculator()
    
    fuel_gas_GJ_h = 100.0
    electricity_kWh_h = 500.0
    
    costs = calc.calculate_energy_costs(
        fuel_gas_GJ_h=fuel_gas_GJ_h,
        electricity_kWh_h=electricity_kWh_h
    )
    
    assert costs["fuel_cost_per_h"] > 0
    assert costs["electricity_cost_per_h"] > 0
    assert costs["total_energy_cost_per_h"] > 0


def test_h2_import_cost():
    """Test hydrogen import cost calculation."""
    calc = EconomicsCalculator()
    
    # Deficit scenario
    h2_deficit = 5.0  # t/h
    
    cost = calc.calculate_h2_import_cost(h2_deficit)
    
    assert cost > 0
    # At ~$800/t, 5 t/h should be ~$4000/h
    assert cost >= 3500.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

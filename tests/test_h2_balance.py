"""Tests for H2 balance solver."""

import pytest
from backend.solver.h2_balance import H2BalanceSolver


def test_h2_balance_creation():
    """Test H2 balance solver initialization."""
    solver = H2BalanceSolver()
    assert solver is not None


def test_h2_balance_surplus():
    """Test H2 balance with surplus production."""
    solver = H2BalanceSolver()
    
    producers = {
        "reformer": 5.0,  # t/h H2 production
        "fcc_offgas": 1.0
    }
    
    consumers = {
        "nht": {"rate": 2.0, "flow": 50.0},  # t/h H2 per t feed, feed rate
        "dht": {"rate": 3.0, "flow": 40.0}
    }
    
    balance = solver.calculate_balance(producers, consumers)
    
    total_production = sum(producers.values())
    total_consumption = sum(c["rate"] * c["flow"] for c in consumers.values())
    
    assert balance["total_production"] == total_production
    assert balance["total_consumption"] == total_consumption


def test_h2_balance_deficit():
    """Test H2 balance with deficit requiring import."""
    solver = H2BalanceSolver()
    
    # Low production
    producers = {
        "reformer": 2.0
    }
    
    # High consumption
    consumers = {
        "nht": {"rate": 2.5, "flow": 60.0},
        "dht": {"rate": 3.5, "flow": 50.0},
        "hcu": {"rate": 4.0, "flow": 80.0}
    }
    
    balance = solver.calculate_balance(producers, consumers)
    
    assert balance["net_balance"] < 0  # Deficit
    assert balance["requires_import"] == True
    assert balance["import_required_tph"] > 0


def test_h2_purity_calculation():
    """Test H2 purity calculation in network."""
    solver = H2BalanceSolver()
    
    streams = [
        {"flow": 5.0, "purity": 0.95},  # Reformer H2
        {"flow": 2.0, "purity": 0.70},  # FCC offgas
    ]
    
    avg_purity = solver.calculate_average_purity(streams)
    
    # Weighted average should be between 0.70 and 0.95
    assert 0.70 <= avg_purity <= 0.95
    
    # Should be closer to 0.95 (higher flow)
    expected = (5.0 * 0.95 + 2.0 * 0.70) / (5.0 + 2.0)
    assert abs(avg_purity - expected) < 0.01


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

"""Tests for CDU unit model."""

import pytest
from backend.core.stream import Stream
from backend.units.cdu import CDU, CDUConfig


def test_cdu_creation():
    """Test CDU initialization."""
    config = CDUConfig(
        furnace_outlet_T=360.0,
        overhead_pressure=1.8,
        reflux_ratio=2.5
    )
    cdu = CDU(config)
    
    assert cdu.config.furnace_outlet_T == 360.0
    assert cdu.config.reflux_ratio == 2.5


def test_cdu_yield_calculation():
    """Test CDU product yield calculation."""
    config = CDUConfig()
    cdu = CDU(config)
    
    # Create Arab Light feed
    feed = Stream.from_feed(
        crude_name="Arab Light",
        mass_flow_tph=100.0
    )
    
    products, byproducts = cdu.execute([feed])
    
    # Check we get products
    assert len(products) > 0
    
    # Check mass balance (should be close to feed)
    total_product_flow = sum(p.mass_flow for p in products)
    mass_balance_error = abs(total_product_flow - feed.mass_flow) / feed.mass_flow
    assert mass_balance_error < 0.05  # Within 5%


def test_cdu_config_validation():
    """Test CDU configuration validation."""
    # Invalid temperature
    config_bad_T = CDUConfig(furnace_outlet_T=450.0)
    errors = config_bad_T.validate()
    assert len(errors) > 0
    assert any("temperature" in e.lower() or "furnace" in e.lower() for e in errors)
    
    # Valid configuration
    config_good = CDUConfig(furnace_outlet_T=360.0)
    errors = config_good.validate()
    assert len(errors) == 0


def test_cdu_cut_points():
    """Test that CDU produces expected product cuts."""
    config = CDUConfig(
        naphtha_cut_T=180.0,
        kero_cut_T=240.0,
        diesel_cut_T=340.0
    )
    cdu = CDU(config)
    
    feed = Stream.from_feed("Arab Light", mass_flow_tph=100.0)
    products, _ = cdu.execute([feed])
    
    # Should have naphtha, kerosene, diesel, VGO, residue
    product_names = [p.name.lower() for p in products]
    assert any("naphtha" in name for name in product_names)
    assert any("kero" in name or "jet" in name for name in product_names)
    assert any("diesel" in name for name in product_names)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

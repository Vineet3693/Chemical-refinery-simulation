"""Tests for FCC unit model."""

import pytest
from backend.core.stream import Stream
from backend.units.fcc import FCC, FCCConfig


def test_fcc_creation():
    """Test FCC initialization."""
    config = FCCConfig(
        riser_T=520.0,
        regen_T=700.0,
        cat_oil_ratio=6.0
    )
    fcc = FCC(config)
    
    assert config.riser_T == 520.0
    assert config.regen_T == 700.0


def test_fcc_conversion():
    """Test FCC conversion calculation."""
    config = FCCConfig(riser_T=520.0)
    fcc = FCC(config)
    
    # Create VGO feed
    feed = Stream(
        id="vgo_feed",
        name="VGO to FCC",
        mass_flow=100.0,
        api_gravity=22.0,
        sulfur_wt=0.025,
        vgo_wt=0.95
    )
    
    products, byproducts = fcc.execute([feed])
    
    # Check products exist
    assert len(products) > 0
    
    # FCC should produce gasoline, LCO, slurry
    product_names = [p.name.lower() for p in products]
    assert any("gasoline" in name or "fcc" in name for name in product_names)


def test_fcc_catalyst_deactivation():
    """Test catalyst deactivation model."""
    config = FCCConfig(riser_T=530.0)
    fcc = FCC(config)
    
    feed = Stream(
        id="vgo",
        name="VGO",
        mass_flow=100.0,
        api_gravity=20.0,
        vgo_wt=1.0
    )
    
    products, _ = fcc.execute([feed])
    
    # Check coke make is reasonable (typically 5-8% of feed)
    coke_make = fcc.kpi.calculated_properties.get("coke_make_tph", 0)
    assert 3.0 <= coke_make <= 15.0  # Within reasonable range


def test_fcc_config_validation():
    """Test FCC configuration validation."""
    # Temperature too high
    config_bad = FCCConfig(riser_T=580.0)
    errors = config_bad.validate()
    assert len(errors) > 0
    
    # Valid temperature
    config_good = FCCConfig(riser_T=520.0)
    errors = config_good.validate()
    assert len(errors) == 0 or all("riser" not in e.lower() for e in errors)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

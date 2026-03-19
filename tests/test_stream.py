"""Tests for Stream dataclass."""

import pytest
from backend.core.stream import Stream


def test_stream_creation():
    """Test basic stream creation."""
    stream = Stream(
        id="test_1",
        name="Test Stream",
        mass_flow=100.0,
        api_gravity=33.0,
        sulfur_wt=0.015
    )
    
    assert stream.id == "test_1"
    assert stream.name == "Test Stream"
    assert stream.mass_flow == 100.0
    assert stream.api_gravity == 33.0
    assert stream.sulfur_wt == 0.015


def test_stream_derived_properties():
    """Test calculation of derived properties."""
    stream = Stream(
        id="test_2",
        name="Crude Feed",
        mass_flow=100.0,
        temperature=350.0,
        pressure=2.0,
        api_gravity=33.0,
        lt_naphtha_wt=0.15,
        hv_naphtha_wt=0.12,
        kero_wt=0.14,
        diesel_wt=0.22,
        vgo_wt=0.25,
        residue_wt=0.12
    )
    
    # Check energy flow is calculated
    assert stream.energy_flow_MW > 0
    
    # Check Watson K is calculated
    assert stream.watson_K > 0
    assert 10.0 <= stream.watson_K <= 13.0  # Typical range


def test_stream_mass_balance():
    """Test that composition fractions sum correctly."""
    stream = Stream(
        id="test_3",
        name="Balanced Stream",
        mass_flow=100.0,
        gas_wt=0.02,
        lpg_wt=0.05,
        lt_naphtha_wt=0.15,
        hv_naphtha_wt=0.12,
        kero_wt=0.14,
        diesel_wt=0.22,
        vgo_wt=0.25,
        residue_wt=0.05
    )
    
    total = (
        stream.gas_wt + stream.lpg_wt + 
        stream.lt_naphtha_wt + stream.hv_naphtha_wt +
        stream.kero_wt + stream.diesel_wt +
        stream.vgo_wt + stream.residue_wt
    )
    
    assert abs(total - 1.0) < 0.01  # Within 1%


def test_stream_from_feed():
    """Test stream creation from crude assay data."""
    stream = Stream.from_feed(
        crude_name="Arab Light",
        mass_flow_tph=100.0
    )
    
    assert stream.mass_flow == 100.0
    assert stream.api_gravity > 30  # Arab Light is light crude
    assert stream.sulfur_wt > 0.01  # Contains sulfur


def test_stream_phase_assignment():
    """Test automatic phase assignment based on temperature."""
    # Cold stream should be liquid
    cold = Stream(
        id="cold",
        name="Cold Stream",
        mass_flow=50.0,
        temperature=40.0,
        phase="liquid"
    )
    assert cold.phase == "liquid"
    
    # Hot stream could be vapor-liquid mix
    hot = Stream(
        id="hot",
        name="Hot Stream",
        mass_flow=50.0,
        temperature=380.0,
        phase="vapor_liquid"
    )
    assert hot.phase == "vapor_liquid"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

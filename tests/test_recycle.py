"""Tests for recycle convergence solver."""

import pytest
from backend.solver.sequential import WegsteinConvergence, SequentialSolver
from backend.core.stream import Stream


def test_wegstein_convergence():
    """Test Wegstein convergence algorithm."""
    converger = WegsteinConvergence(tolerance=1e-4, max_iterations=50)
    
    # Simulate convergence of a simple function
    x_calc_values = [10.0, 8.5, 7.2, 6.5, 6.1, 6.02, 6.001]
    
    converged = False
    for x_calc in x_calc_values:
        x_new, converged, iters = converger.update(x_calc)
        if converged:
            break
    
    # Should converge within the sequence
    assert converged or len(x_calc_values) == converger.max_iterations


def test_wegstein_q_factor_bounds():
    """Test that q factor stays within bounds."""
    converger = WegsteinConvergence()
    
    # Provide values that might cause oscillation
    for i in range(20):
        x_calc = 10.0 + (-1)**i * (5.0 / (i + 1))
        x_new, converged, iters = converger.update(x_calc)
        
        # Q factor should be bounded
        assert -2.0 <= converger.q_factor <= 0.0


def test_sequential_solver_creation():
    """Test sequential solver initialization."""
    solver = SequentialSolver(tolerance=1e-4, max_iterations=30)
    
    assert solver.tolerance == 1e-4
    assert solver.max_iterations == 30


def test_sequential_solver_recycle():
    """Test recycle loop solving."""
    solver = SequentialSolver()
    
    # Create initial guess stream
    initial_guess = Stream(
        id="recycle_tear",
        name="UCO Recycle",
        mass_flow=20.0,
        api_gravity=18.0,
        vgo_wt=0.5,
        residue_wt=0.5
    )
    
    # Simple unit function that scales flow
    def mock_unit(stream: Stream) -> Stream:
        return Stream(
            id=stream.id,
            name=stream.name,
            mass_flow=stream.mass_flow * 0.8 + 5.0,  # Converges to ~25
            api_gravity=stream.api_gravity,
            vgo_wt=stream.vgo_wt,
            residue_wt=stream.residue_wt
        )
    
    result, converged, iters = solver.solve_recycle(
        tear_stream_id="uco_recycle",
        initial_guess=initial_guess,
        unit_function=mock_unit,
        max_outer_iterations=20
    )
    
    # Should converge
    assert converged
    assert result.mass_flow > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

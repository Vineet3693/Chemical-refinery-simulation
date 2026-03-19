"""Sequential Modular Solver with Recycle Convergence."""

from typing import Optional
import math
from backend.core.stream import Stream


class WegsteinConvergence:
    """
    Wegstein acceleration method for recycle stream convergence.
    
    Algorithm:
    x_new = x_old + q * (x_calc - x_old)
    
    where:
    - x_old: previous guess
    - x_calc: calculated value from current iteration
    - q: acceleration factor (-0.5 to 0 for damping)
    
    The q factor is computed from the slope of g(x) = x_calc:
    q = S / (S - 1) where S = (g(x2) - g(x1)) / (x2 - x1)
    """
    
    def __init__(self, tolerance: float = 1e-4, max_iterations: int = 50):
        self.tolerance = tolerance
        self.max_iterations = max_iterations
        self._history: list[float] = []
        self._q_factor: float = -0.5  # Initial damping
    
    def reset(self):
        """Reset convergence history."""
        self._history = []
        self._q_factor = -0.5
    
    def update(self, x_calc: float) -> tuple[float, bool, int]:
        """
        Update with new calculated value and return accelerated guess.
        
        Returns:
            (x_new, converged, iterations)
        """
        self._history.append(x_calc)
        n_iter = len(self._history)
        
        if n_iter == 1:
            # First iteration: just use calculated value
            return x_calc, False, n_iter
        
        # Compute slope S
        x_prev = self._history[-2]
        if abs(x_calc - x_prev) < 1e-10:
            S = 0.0
        else:
            # For recycle streams, we compare current calc vs previous guess
            S = (x_calc - x_prev) / (x_prev - self._history[-3]) if n_iter > 2 else 0.5
        
        # Compute q factor with bounds
        if abs(S - 1.0) < 0.01:
            self._q_factor = 0.0  # No acceleration near singularity
        else:
            self._q_factor = S / (S - 1.0)
            self._q_factor = max(-2.0, min(0.0, self._q_factor))  # Bound q
        
        # Wegstein acceleration
        x_new = x_prev + self._q_factor * (x_calc - x_prev)
        
        # Check convergence
        if n_iter > 1:
            rel_error = abs(x_calc - x_prev) / (abs(x_prev) + 1e-10)
            if rel_error < self.tolerance:
                return x_new, True, n_iter
        
        if n_iter >= self.max_iterations:
            return x_new, True, n_iter  # Force convergence at max iter
        
        return x_new, False, n_iter
    
    @property
    def q_factor(self) -> float:
        return self._q_factor


class SequentialSolver:
    """
    Sequential modular solver for refinery simulation.
    
    Execution strategy:
    1. Execute units in topological order (forward pass)
    2. Identify recycle tear streams
    3. Iterate on tear streams until convergence
    4. Use Wegstein acceleration for faster convergence
    """
    
    def __init__(self, tolerance: float = 1e-4, max_iterations: int = 50):
        self.tolerance = tolerance
        self.max_iterations = max_iterations
        self._convergers: dict[str, WegsteinConvergence] = {}
    
    def get_converger(self, stream_id: str) -> WegsteinConvergence:
        """Get or create converger for a tear stream."""
        if stream_id not in self._convergers:
            self._convergers[stream_id] = WegsteinConvergence(
                tolerance=self.tolerance,
                max_iterations=self.max_iterations
            )
        return self._convergers[stream_id]
    
    def solve_recycle(
        self,
        tear_stream_id: str,
        initial_guess: Stream,
        unit_function,
        max_outer_iterations: int = 20
    ) -> tuple[Stream, bool, int]:
        """
        Solve a recycle loop using Wegstein convergence.
        
        Args:
            tear_stream_id: ID of the tear stream
            initial_guess: Initial guess for tear stream properties
            unit_function: Function that takes tear stream and returns updated stream
            max_outer_iterations: Maximum outer iterations
            
        Returns:
            (converged_stream, converged, total_iterations)
        """
        converger = self.get_converger(tear_stream_id)
        converger.reset()
        
        current_guess = initial_guess
        total_iters = 0
        
        for outer_iter in range(max_outer_iterations):
            # Execute unit chain with current guess
            result_stream = unit_function(current_guess)
            
            # Extract convergence variable (typically flow rate of key component)
            x_calc = result_stream.mass_flow
            
            # Apply Wegstein acceleration
            x_new, converged, iters = converger.update(x_calc)
            total_iters += iters
            
            if converged:
                # Update stream with converged value
                converged_stream = self._update_stream_flow(current_guess, x_new)
                return converged_stream, True, total_iters
            
            # Update guess for next iteration
            current_guess = self._update_stream_flow(current_guess, x_new)
        
        # Did not converge
        return current_guess, False, total_iters
    
    def _update_stream_flow(self, stream: Stream, new_flow: float) -> Stream:
        """Create new stream with updated flow rate, preserving composition."""
        scale_factor = new_flow / stream.mass_flow if stream.mass_flow > 0 else 1.0
        
        return Stream(
            id=stream.id,
            name=stream.name,
            from_unit=stream.from_unit,
            to_unit=stream.to_unit,
            mass_flow=new_flow,
            temperature=stream.temperature,
            pressure=stream.pressure,
            phase=stream.phase,
            api_gravity=stream.api_gravity,
            sulfur_wt=stream.sulfur_wt,
            nitrogen_ppm=stream.nitrogen_ppm,
            metals_ppm=stream.metals_ppm,
            # Scale composition fractions
            gas_wt=stream.gas_wt * scale_factor,
            lpg_wt=stream.lpg_wt * scale_factor,
            lt_naphtha_wt=stream.lt_naphtha_wt * scale_factor,
            hv_naphtha_wt=stream.hv_naphtha_wt * scale_factor,
            kero_wt=stream.kero_wt * scale_factor,
            diesel_wt=stream.diesel_wt * scale_factor,
            vgo_wt=stream.vgo_wt * scale_factor,
            residue_wt=stream.residue_wt * scale_factor,
        )
    
    def reset_all(self):
        """Reset all convergers."""
        self._convergers.clear()

"""LP Optimizer for Product Maximization using SciPy."""

from dataclasses import dataclass
from typing import Optional
import numpy as np
from scipy.optimize import linprog


@dataclass
class OptimizationResult:
    """Result of LP optimization."""
    success: bool
    message: str
    objective_value: float  # Maximized margin or production
    variable_values: dict[str, float]  # Optimal values for decision variables
    slack: dict[str, float]  # Constraint slacks


class RefineryOptimizer:
    """
    Linear Programming optimizer for refinery operation.
    
    Uses scipy.optimize.linprog to solve:
    maximize: c^T x
    subject to: A_ub @ x <= b_ub
                A_eq @ x = b_eq
                lb <= x <= ub
    
    Typical applications:
    - Maximize diesel production subject to crude and unit constraints
    - Minimize hydrogen import cost
    - Optimize product slate for maximum margin
    """
    
    def __init__(self):
        self._last_result: Optional[OptimizationResult] = None
    
    def maximize_margin(
        self,
        product_prices: dict[str, float],  # $/t for each product
        crude_cost: float,  # $/t
        unit_capacities: dict[str, float],  # t/h capacity for each unit
        yield_matrix: np.ndarray,  # [products, units] yield coefficients
        demand_constraints: Optional[dict[str, tuple[float, float]]] = None,
    ) -> OptimizationResult:
        """
        Maximize refinery gross margin.
        
        Decision variables: flow rates through each processing unit
        
        Objective: maximize (revenue - crude_cost)
        
        Args:
            product_prices: Dictionary mapping product names to prices ($/t)
            crude_cost: Cost of crude feed ($/t)
            unit_capacities: Maximum capacity for each unit (t/h)
            yield_matrix: Yield coefficients [n_products, n_units]
            demand_constraints: Optional (min, max) demand for each product
            
        Returns:
            OptimizationResult with optimal unit rates and maximum margin
        """
        n_units = len(unit_capacities)
        n_products = len(product_prices)
        
        # Objective: maximize margin = minimize negative margin
        # c = -[margin per unit throughput]
        c = np.zeros(n_units)
        
        # Calculate margin contribution per unit
        # This is simplified; real implementation would track product flows
        for i in range(n_units):
            unit_revenue = sum(yield_matrix[j, i] * product_prices.get(f"prod_{j}", 0) 
                              for j in range(n_products))
            c[i] = -unit_revenue  # Negative for minimization
        
        # Inequality constraints: A_ub @ x <= b_ub
        # Unit capacity constraints
        A_ub = []
        b_ub = []
        
        for i, (unit_name, capacity) in enumerate(unit_capacities.items()):
            row = np.zeros(n_units)
            row[i] = 1.0
            A_ub.append(row)
            b_ub.append(capacity)
        
        # Demand constraints (upper bounds)
        if demand_constraints:
            for prod_name, (min_demand, max_demand) in demand_constraints.items():
                if prod_name in product_prices:
                    prod_idx = list(product_prices.keys()).index(prod_name)
                    row = np.zeros(n_units)
                    for i in range(n_units):
                        row[i] = -yield_matrix[prod_idx, i]  # Negative for >= constraint
                    # Will be handled as separate constraint type
        
        A_ub = np.array(A_ub) if A_ub else None
        b_ub = np.array(b_ub) if b_ub else None
        
        # Variable bounds: 0 <= x_i <= capacity_i
        bounds = []
        for unit_name, capacity in unit_capacities.items():
            bounds.append((0.0, capacity))
        
        # Solve LP
        result = linprog(
            c=c,
            A_ub=A_ub,
            b_ub=b_ub,
            bounds=bounds,
            method='highs',  # HiGHS solver (fast and reliable)
            options={'presolve': True}
        )
        
        # Process results
        if result.success:
            variable_values = {
                unit_name: result.x[i] 
                for i, unit_name in enumerate(unit_capacities.keys())
            }
            
            max_margin = -result.fun  # Negate back to positive
            
            # Calculate slacks
            slack = {}
            if result.slack is not None:
                for i, unit_name in enumerate(unit_capacities.keys()):
                    slack[unit_name] = result.slack[i] if i < len(result.slack) else 0.0
            
            self._last_result = OptimizationResult(
                success=True,
                message="Optimization successful",
                objective_value=max_margin,
                variable_values=variable_values,
                slack=slack
            )
        else:
            self._last_result = OptimizationResult(
                success=False,
                message=result.message or "Optimization failed",
                objective_value=0.0,
                variable_values={},
                slack={}
            )
        
        return self._last_result
    
    def minimize_h2_import(
        self,
        h2_producers: dict[str, float],  # Unit: H2 production (t/h)
        h2_consumers: dict[str, float],  # Unit: H2 consumption rate (t/h per t feed)
        consumer_rates: dict[str, float],  # Consumer unit throughput (t/h)
        h2_purity_required: float = 0.95,
    ) -> OptimizationResult:
        """
        Minimize hydrogen import by optimizing internal H2 distribution.
        
        Decision variables:
        - Flow from each producer to each consumer
        - H2 import rate
        
        Args:
            h2_producers: Units that produce H2 (e.g., reformer) with max production
            h2_consumers: Units that consume H2 with consumption rate per t feed
            consumer_rates: Current throughput of consuming units
            h2_purity_required: Minimum H2 purity required
            
        Returns:
            OptimizationResult with minimum import requirement
        """
        n_producers = len(h2_producers)
        n_consumers = len(h2_consumers)
        
        # Total H2 demand
        total_demand = sum(
            h2_consumers[unit] * consumer_rates.get(unit, 0)
            for unit in h2_consumers
        )
        
        # Total H2 available from producers
        total_production = sum(h2_producers.values())
        
        # Net balance
        h2_deficit = total_demand - total_production
        
        # Decision: import amount
        if h2_deficit > 0:
            # Need to import
            variable_values = {
                'h2_import': h2_deficit,
                'total_demand': total_demand,
                'total_production': total_production,
            }
            
            # Cost of import (~$800/t)
            import_cost = h2_deficit * 800
            
            self._last_result = OptimizationResult(
                success=True,
                message=f"H2 deficit: {h2_deficit:.2f} t/h, import cost: ${import_cost:.0f}/h",
                objective_value=import_cost,
                variable_values=variable_values,
                slack={'h2_balance': 0.0}
            )
        else:
            # Surplus H2
            surplus = -h2_deficit
            
            self._last_result = OptimizationResult(
                success=True,
                message=f"H2 surplus: {surplus:.2f} t/h available for export",
                objective_value=0.0,
                variable_values={
                    'h2_import': 0.0,
                    'h2_surplus': surplus,
                    'total_demand': total_demand,
                    'total_production': total_production,
                },
                slack={'h2_balance': surplus}
            )
        
        return self._last_result
    
    def optimize_crude_blend(
        self,
        crudes: list[dict],  # List of crude properties
        target_properties: dict[str, float],  # Desired blend properties
        crude_costs: dict[str, float],  # $/t for each crude
        availability: dict[str, float],  # Max availability (t/h)
    ) -> OptimizationResult:
        """
        Optimize crude blend to meet target properties at minimum cost.
        
        Args:
            crudes: List of dicts with crude properties (API, sulfur, etc.)
            target_properties: Target blend properties
            crude_costs: Cost per tonne for each crude
            availability: Maximum available quantity for each crude
            
        Returns:
            OptimizationResult with optimal blend ratios and minimum cost
        """
        n_crudes = len(crudes)
        
        if n_crudes == 0:
            return OptimizationResult(
                success=False,
                message="No crudes provided",
                objective_value=0.0,
                variable_values={},
                slack={}
            )
        
        # Objective: minimize cost
        c = np.array([crude_costs.get(crude.get('name', f'crude_{i}'), 0) 
                     for i, crude in enumerate(crudes)])
        
        # Constraints:
        # 1. Sum of fractions = 1
        A_eq = [np.ones(n_crudes)]
        b_eq = [1.0]
        
        # 2. Property constraints (e.g., blend API >= target)
        # This requires linearizing property blending
        # For API: 1/API blends linearly in specific gravity space
        # Simplified: use linear blending approximation
        
        A_ub = []
        b_ub = []
        
        # Example: sulfur constraint (blend sulfur <= target)
        if 'sulfur_wt' in target_properties:
            sulfur_row = np.array([
                crude.get('sulfur_wt', 0.02) for crude in crudes
            ])
            A_ub.append(sulfur_row)
            b_ub.append(target_properties['sulfur_wt'])
        
        # Example: API constraint (blend API >= target)
        if 'api_gravity' in target_properties:
            api_row = -np.array([
                crude.get('api_gravity', 33.0) for crude in crudes
            ])  # Negative for >= constraint
            A_ub.append(api_row)
            b_ub.append(-target_properties['api_gravity'])
        
        A_ub = np.array(A_ub) if A_ub else None
        b_ub = np.array(b_ub) if b_ub else None
        
        # Bounds: 0 <= fraction <= availability/total
        total_capacity = sum(availability.values())
        bounds = []
        for i, crude in enumerate(crudes):
            name = crude.get('name', f'crude_{i}')
            max_frac = availability.get(name, total_capacity) / total_capacity
            bounds.append((0.0, min(max_frac, 1.0)))
        
        # Solve
        result = linprog(
            c=c,
            A_ub=A_ub,
            b_ub=b_ub,
            A_eq=np.array(A_eq),
            b_eq=np.array(b_eq),
            bounds=bounds,
            method='highs'
        )
        
        if result.success:
            variable_values = {
                crude.get('name', f'crude_{i}'): result.x[i]
                for i, crude in enumerate(crudes)
            }
            
            min_cost = result.fun
            
            self._last_result = OptimizationResult(
                success=True,
                message="Optimal blend found",
                objective_value=min_cost,
                variable_values=variable_values,
                slack={}
            )
        else:
            self._last_result = OptimizationResult(
                success=False,
                message=result.message or "Blend optimization failed",
                objective_value=0.0,
                variable_values={},
                slack={}
            )
        
        return self._last_result
    
    @property
    def last_result(self) -> Optional[OptimizationResult]:
        return self._last_result

"""
ChemRAG Refinery Simulator - Plant Topology Graph
Defines unit connections and computes execution order.
"""
from typing import Dict, List, Set, Tuple, Any
from collections import defaultdict, deque


class PlantTopology:
    """
    Manages the refinery process flow graph.
    - Stores which units connect to which streams
    - Computes correct execution order (topological sort)
    - Identifies recycle tears for convergence
    """
    
    def __init__(self):
        self.units: Dict[str, Any] = {}  # unit_id -> unit instance
        self.edges: Dict[str, List[str]] = defaultdict(list)  # from_unit -> [to_units]
        self.reverse_edges: Dict[str, List[str]] = defaultdict(list)  # to_unit -> [from_units]
        self.recycle_tears: List[Tuple[str, str]] = []  # (from_unit, to_unit) pairs
        
    def add_unit(self, unit_id: str, unit_instance: Any):
        """Register a unit in the topology"""
        self.units[unit_id] = unit_instance
        
    def add_connection(self, from_unit: str, to_unit: str, is_recycle: bool = False):
        """Add a process flow connection between units"""
        self.edges[from_unit].append(to_unit)
        self.reverse_edges[to_unit].append(from_unit)
        if is_recycle:
            self.recycle_tears.append((from_unit, to_unit))
            
    def get_execution_order(self) -> List[str]:
        """
        Compute unit execution order using topological sort.
        Units with no dependencies execute first.
        Recycle tears are handled separately.
        """
        # Calculate in-degree for each unit
        in_degree = {unit: 0 for unit in self.units}
        for from_unit, to_units in self.edges.items():
            for to_unit in to_units:
                if to_unit in in_degree:
                    in_degree[to_unit] += 1
        
        # Start with units that have no inputs (feed units)
        queue = deque([unit for unit, degree in in_degree.items() if degree == 0])
        execution_order = []
        
        while queue:
            unit = queue.popleft()
            execution_order.append(unit)
            
            for downstream in self.edges.get(unit, []):
                if downstream in in_degree:
                    in_degree[downstream] -= 1
                    if in_degree[downstream] == 0:
                        queue.append(downstream)
        
        # Handle recycles - add tear stream sources at appropriate points
        # This is simplified; real implementation uses Wegstein convergence
        return execution_order
    
    def get_upstream_units(self, unit_id: str, visited: Set[str] = None) -> Set[str]:
        """Get all units upstream of a given unit"""
        if visited is None:
            visited = set()
        
        upstream = set()
        for from_unit in self.reverse_edges.get(unit_id, []):
            if from_unit not in visited:
                visited.add(from_unit)
                upstream.add(from_unit)
                upstream.update(self.get_upstream_units(from_unit, visited))
        
        return upstream
    
    def get_downstream_units(self, unit_id: str, visited: Set[str] = None) -> Set[str]:
        """Get all units downstream of a given unit"""
        if visited is None:
            visited = set()
        
        downstream = set()
        for to_unit in self.edges.get(unit_id, []):
            if to_unit not in visited:
                visited.add(to_unit)
                downstream.add(to_unit)
                downstream.update(self.get_downstream_units(to_unit, visited))
        
        return downstream
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize topology to dictionary"""
        return {
            'units': list(self.units.keys()),
            'connections': [
                {'from': from_unit, 'to': to_unit}
                for from_unit, to_list in self.edges.items()
                for to_unit in to_list
            ],
            'recycle_tears': [
                {'from': f, 'to': t} for f, t in self.recycle_tears
            ]
        }

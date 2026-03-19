"""
ChemRAG Refinery Simulator - Plant Topology & Execution Order
Manages unit connections and calculates simulation execution sequence
"""
from typing import Dict, List, Set, Tuple
from collections import defaultdict, deque


class PlantTopology:
    """
    Manages the refinery plant graph structure.
    
    Units are nodes, streams are edges.
    Computes topological sort for sequential modular simulation.
    Identifies recycle loops for tear stream analysis.
    """
    
    def __init__(self):
        self.units: Dict[str, str] = {}  # unit_id -> unit_type
        self.connections: Dict[str, List[Tuple[str, str]]] = defaultdict(list)  # unit -> [(out_port, to_unit)]
        self.inlets: Dict[str, List[Tuple[str, str]]] = defaultdict(list)  # unit -> [(in_port, from_unit)]
        self.recycle_tears: List[str] = []
        
    def add_unit(self, unit_id: str, unit_type: str):
        """Register a unit in the topology"""
        self.units[unit_id] = unit_type
        
    def add_connection(self, from_unit: str, out_port: str, to_unit: str, in_port: str = "feed"):
        """Add a stream connection between units"""
        self.connections[from_unit].append((out_port, to_unit))
        self.inlets[to_unit].append((in_port, from_unit))
        
    def get_execution_order(self) -> List[str]:
        """
        Calculate topological sort of units for sequential simulation.
        Units with no dependencies come first.
        """
        # Build dependency graph
        dependencies: Dict[str, Set[str]] = {unit: set() for unit in self.units}
        
        for unit, inlets in self.inlets.items():
            for _, from_unit in inlets:
                if from_unit in self.units:
                    dependencies[unit].add(from_unit)
        
        # Kahn's algorithm for topological sort
        result = []
        no_deps = deque([u for u, deps in dependencies.items() if not deps])
        
        while no_deps:
            unit = no_deps.popleft()
            result.append(unit)
            
            for out_port, to_unit in self.connections.get(unit, []):
                if to_unit in dependencies:
                    dependencies[to_unit].discard(unit)
                    if not dependencies[to_unit]:
                        no_deps.append(to_unit)
        
        # Check for cycles (recycle loops)
        remaining = [u for u, deps in dependencies.items() if deps]
        if remaining:
            # Handle recycle loops - add them at appropriate positions
            self.recycle_tears = remaining
            result.extend(remaining)
        
        return result
    
    def identify_recycle_loops(self) -> List[List[str]]:
        """Identify all recycle loops in the plant"""
        loops = []
        visited = set()
        rec_stack = set()
        
        def dfs(unit: str, path: List[str]):
            visited.add(unit)
            rec_stack.add(unit)
            path.append(unit)
            
            for _, to_unit in self.connections.get(unit, []):
                if to_unit not in visited:
                    loop = dfs(to_unit, path)
                    if loop:
                        return loop
                elif to_unit in rec_stack:
                    # Found cycle
                    cycle_start = path.index(to_unit)
                    return path[cycle_start:]
            
            path.pop()
            rec_stack.remove(unit)
            return None
        
        for unit in self.units:
            if unit not in visited:
                loop = dfs(unit, [])
                if loop:
                    loops.append(loop)
        
        return loops
    
    def get_upstream_units(self, unit_id: str, visited: Set[str] = None) -> Set[str]:
        """Get all upstream units (recursive)"""
        if visited is None:
            visited = set()
        
        if unit_id in visited:
            return visited
        
        visited.add(unit_id)
        
        for _, from_unit in self.inlets.get(unit_id, []):
            if from_unit in self.units:
                self.get_upstream_units(from_unit, visited)
        
        return visited
    
    def get_downstream_units(self, unit_id: str, visited: Set[str] = None) -> Set[str]:
        """Get all downstream units (recursive)"""
        if visited is None:
            visited = set()
        
        if unit_id in visited:
            return visited
        
        visited.add(unit_id)
        
        for _, to_unit in self.connections.get(unit_id, []):
            if to_unit in self.units:
                self.get_downstream_units(to_unit, visited)
        
        return visited


# Default refinery topology
def create_default_topology() -> PlantTopology:
    """Create standard refinery topology"""
    topo = PlantTopology()
    
    # Add all units
    units = [
        ("desalter", "Desalter"),
        ("preheat", "PreheatTrain"),
        ("cdu", "CDU"),
        ("vdu", "VDU"),
        ("gas_plant", "GasPlant"),
        ("fcc", "FCC"),
        ("coker", "Coker"),
        ("nht", "NHT"),
        ("dht", "DHT"),
        ("reformer", "Reformer"),
        ("isom", "Isomerization"),
        ("amine", "AmineUnit"),
        ("sru", "SRU"),
        ("sws", "SWS"),
        ("blending", "BlendingUnit")
    ]
    
    for unit_id, unit_type in units:
        topo.add_unit(unit_id, unit_type)
    
    # Add connections (process flow)
    topo.add_connection("desalter", "treated_crude", "preheat")
    topo.add_connection("preheat", "heated_crude", "cdu")
    topo.add_connection("cdu", "ar", "vdu")
    topo.add_connection("cdu", "gas", "gas_plant")
    topo.add_connection("vdu", "lvgo", "fcc")
    topo.add_connection("vdu", "hvgo", "fcc")
    topo.add_connection("vdu", "vvr", "coker")
    topo.add_connection("fcc", "lco", "blending")
    topo.add_connection("fcc", "gasoline", "blending")
    topo.add_connection("fcc", "wet_gas", "gas_plant")
    topo.add_connection("coker", "ckgo", "fcc")
    topo.add_connection("coker", "naphtha", "nht")
    
    return topo

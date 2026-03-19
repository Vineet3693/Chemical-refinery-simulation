"""
Hydrogen Balance Solver - Pre-solver for H2 network
Calculates H2 production, consumption, and deficit/surplus
"""
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class H2Producer:
    """Hydrogen producing unit"""
    unit_id: str
    name: str
    h2_production_rate: float  # t/h per unit feed
    max_capacity: float  # t/h feed


@dataclass
class H2Consumer:
    """Hydrogen consuming unit"""
    unit_id: str
    name: str
    h2_consumption_rate: float  # t/h per unit feed
    min_purity_required: float  # mol%
    feed_rate: float = 0.0  # Current feed rate t/h


@dataclass
class H2BalanceResult:
    """Result of H2 balance calculation"""
    total_production: float  # t/h
    total_consumption: float  # t/h
    net_balance: float  # t/h (positive = surplus, negative = deficit)
    deficit_cost: float  # $/h if importing H2
    producers: Dict[str, float]  # unit_id -> production
    consumers: Dict[str, float]  # unit_id -> consumption


class H2BalanceSolver:
    """
    Hydrogen network pre-solver
    
    Runs before main simulation pass to:
    1. Estimate H2 production from reformer
    2. Calculate H2 requirements from all consumers
    3. Determine net balance (deficit or surplus)
    4. Flag if H2 import needed ($800/t)
    """
    
    def __init__(self, h2_import_price: float = 800.0):
        self.h2_import_price = h2_import_price  # $/t
        self.producers: List[H2Producer] = []
        self.consumers: List[H2Consumer] = []
    
    def add_producer(self, producer: H2Producer):
        """Add an H2 producing unit (reformer, etc.)"""
        self.producers.append(producer)
    
    def add_consumer(self, consumer: H2Consumer):
        """Add an H2 consuming unit (hydrotreaters, HCU, etc.)"""
        self.consumers.append(consumer)
    
    def calculate_balance(self, 
                         reformer_severity: float = 0.7,
                         reformer_feed: float = 0.0) -> H2BalanceResult:
        """
        Calculate hydrogen balance
        
        Args:
            reformer_severity: 0-1 scale for reformer H2 yield
            reformer_feed: Reformer feed rate t/h
        """
        
        # Calculate H2 production
        producers_dict = {}
        total_production = 0.0
        
        for producer in self.producers:
            if 'reformer' in producer.name.lower():
                # Reformer H2 production depends on severity
                h2_yield = 0.024 + 0.010 * reformer_severity
                production = reformer_feed * h2_yield
            else:
                # Other producers at fixed rate
                production = producer.h2_production_rate * min(
                    reformer_feed, producer.max_capacity
                )
            
            producers_dict[producer.unit_id] = production
            total_production += production
        
        # Calculate H2 consumption
        consumers_dict = {}
        total_consumption = 0.0
        
        for consumer in self.consumers:
            consumption = consumer.h2_consumption_rate * consumer.feed_rate
            consumers_dict[consumer.unit_id] = consumption
            total_consumption += consumption
        
        # Net balance
        net_balance = total_production - total_consumption
        
        # Deficit cost (if need to import)
        deficit = max(0, -net_balance)
        deficit_cost = deficit * self.h2_import_price
        
        return H2BalanceResult(
            total_production=total_production,
            total_consumption=total_consumption,
            net_balance=net_balance,
            deficit_cost=deficit_cost,
            producers=producers_dict,
            consumers=consumers_dict
        )
    
    def get_h2_deficit_tpd(self, result: H2BalanceResult) -> float:
        """Get H2 deficit in tonnes per day"""
        if result.net_balance >= 0:
            return 0.0
        return abs(result.net_balance) * 24  # t/h → t/d

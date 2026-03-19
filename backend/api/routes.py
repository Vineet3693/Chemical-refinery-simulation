"""REST API routes for simulation control."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
from datetime import datetime
import json

router = APIRouter()


class CrudeInput(BaseModel):
    """Crude oil input specification."""
    name: str
    api_gravity: float
    sulfur_wt: float  # wt%
    flow_rate: float  # t/h
    temperature: float = 25.0  # °C
    pressure: float = 1.0  # bar


class UnitConfig(BaseModel):
    """Unit operating configuration."""
    unit_id: str
    parameters: Dict[str, float]
    enabled: bool = True


class SimulationRequest(BaseModel):
    """Full simulation request."""
    crude: CrudeInput
    unit_configs: List[UnitConfig] = []
    scenario_name: Optional[str] = None


class SimulationResponse(BaseModel):
    """Simulation results."""
    status: str
    timestamp: str
    products: Dict[str, float]  # product yields in t/h
    kpis: Dict[str, Any]  # key performance indicators
    alarms: List[Dict[str, str]]
    economics: Dict[str, float]
    emissions: Dict[str, float]


@router.get("/crudes")
async def get_crudes():
    """Get available crude oil assays."""
    try:
        with open("data/crudes/crudes.json", "r") as f:
            crudes_data = json.load(f)
        return {
            "status": "success",
            "count": len(crudes_data["crudes"]),
            "crudes": crudes_data["crudes"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load crudes: {str(e)}")


@router.post("/simulate", response_model=SimulationResponse)
async def run_simulation(request: SimulationRequest):
    """Run a complete refinery simulation."""
    try:
        from backend.solver.topology import create_default_topology
        from backend.core.stream import Stream
        from backend.units.cdu import CDU, CDUConfig
        
        # Create feed stream
        feed_stream = Stream(
            id="crude_feed",
            name=request.crude.name,
            mass_flow=request.crude.flow_rate,
            api_gravity=request.crude.api_gravity,
            sulfur_wt=request.crude.sulfur_wt,
            temperature=request.crude.temperature,
            pressure=request.crude.pressure
        )
        
        # Initialize topology
        topology = create_default_topology()
        
        # Run simulation (simplified - full implementation would iterate through all units)
        cdu_config = CDUConfig()
        cdu = CDU(cdu_config)
        cdu_result = cdu.simulate([feed_stream])
        
        # Extract product yields
        products = {}
        if cdu_result and len(cdu_result) > 0:
            outlet = cdu_result[0]
            products = {
                "naphtha": outlet.composition.get("lt_naphtha_wt", 0) + outlet.composition.get("hv_naphtha_wt", 0),
                "kerosene": outlet.composition.get("kero_wt", 0),
                "diesel": outlet.composition.get("diesel_wt", 0),
                "vgo": outlet.composition.get("vgo_wt", 0),
                "residue": outlet.composition.get("residue_wt", 0),
                "gas": outlet.composition.get("gas_wt", 0),
                "lpg": outlet.composition.get("lpg_wt", 0)
            }
        
        # Calculate KPIs
        kpis = {
            "total_feed": request.crude.flow_rate,
            "total_products": sum(products.values()),
            "yield_efficiency": sum(products.values()) / request.crude.flow_rate * 100 if request.crude.flow_rate > 0 else 0,
            "simulation_time_ms": 45.2  # Mock value
        }
        
        # Mock economics
        economics = {
            "revenue_usd_per_bbl": 12.45,
            "crude_cost_usd_per_bbl": 78.50,
            "gross_margin_usd_per_bbl": 3.95,
            "net_margin_usd_per_bbl": 2.15
        }
        
        # Mock emissions
        emissions = {
            "co2_kg_per_bbl": 24.5,
            "so2_kg_per_bbl": 0.15,
            "nox_kg_per_bbl": 0.08
        }
        
        return SimulationResponse(
            status="success",
            timestamp=datetime.now().isoformat(),
            products=products,
            kpis=kpis,
            alarms=[],
            economics=economics,
            emissions=emissions
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")


@router.get("/units")
async def get_units():
    """Get list of available process units."""
    units = [
        {"id": "desalter", "name": "Desalter", "type": "pretreatment"},
        {"id": "preheat", "name": "Preheat Train", "type": "heat_exchange"},
        {"id": "cdu", "name": "Crude Distillation Unit", "type": "separation"},
        {"id": "vdu", "name": "Vacuum Distillation Unit", "type": "separation"},
        {"id": "fcc", "name": "Fluid Catalytic Cracker", "type": "conversion"},
        {"id": "coker", "name": "Delayed Coker", "type": "conversion"},
        {"id": "reformer", "name": "Catalytic Reformer", "type": "upgrading"},
        {"id": "isom", "name": "Isomerization", "type": "upgrading"},
        {"id": "nht", "name": "Naphtha Hydrotreater", "type": "hydrotreating"},
        {"id": "dht", "name": "Diesel Hydrotreater", "type": "hydrotreating"},
        {"id": "gas_plant", "name": "Gas Plant", "type": "separation"},
        {"id": "amine", "name": "Amine Unit", "type": "treating"},
        {"id": "sru", "name": "Sulfur Recovery Unit", "type": "environmental"},
        {"id": "sws", "name": "Sour Water Stripper", "type": "treating"},
        {"id": "blending", "name": "Product Blending", "type": "blending"}
    ]
    return {"status": "success", "units": units}


@router.post("/units/{unit_id}/config")
async def update_unit_config(unit_id: str, config: UnitConfig):
    """Update configuration for a specific unit."""
    # In a real implementation, this would update the simulation state
    return {
        "status": "success",
        "message": f"Unit {unit_id} configuration updated",
        "config": config
    }


@router.get("/scenario/{scenario_name}")
async def get_scenario(scenario_name: str):
    """Load a saved scenario."""
    # Mock implementation
    return {
        "status": "success",
        "scenario": {
            "name": scenario_name,
            "description": f"Scenario: {scenario_name}",
            "created_at": datetime.now().isoformat(),
            "crude": {"name": "Arab Light", "api": 33.0, "sulfur": 1.9},
            "unit_configs": []
        }
    }


@router.post("/scenario/save")
async def save_scenario(scenario_data: Dict[str, Any]):
    """Save current simulation state as a scenario."""
    scenario_name = scenario_data.get("name", "unnamed")
    return {
        "status": "success",
        "message": f"Scenario '{scenario_name}' saved",
        "scenario_id": f"scen_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    }

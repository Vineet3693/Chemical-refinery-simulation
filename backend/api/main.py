"""
ChemRAG Refinery Simulator - FastAPI Backend
REST API and WebSocket endpoints for simulation control
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Optional, List
import json
import asyncio

app = FastAPI(title="ChemRAG Refinery Simulator", version="2.0")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response models
class SimulationRequest(BaseModel):
    crude_id: str
    feed_rate: float  # t/h
    operating_conditions: Optional[Dict[str, float]] = None


class SimulationResponse(BaseModel):
    success: bool
    products: Dict[str, float]
    kpis: Dict[str, float]
    economics: Dict[str, float]
    emissions: Dict[str, float]
    alarms: List[Dict]


# Global simulation state
sim_state = {
    "running": False,
    "feed_rate": 100.0,
    "crude": "Arab Light",
    "products": {},
    "kpis": {},
    "alarms": []
}


@app.get("/")
async def root():
    return {"message": "ChemRAG Refinery Simulator API v2.0", "status": "running"}


@app.get("/api/status")
async def get_status():
    """Get current simulation status"""
    return sim_state


@app.post("/api/simulate", response_model=SimulationResponse)
async def run_simulation(request: SimulationRequest):
    """Run a complete refinery simulation"""
    
    # TODO: Import and run actual simulation
    # For now, return mock data
    
    sim_state["running"] = True
    sim_state["feed_rate"] = request.feed_rate
    sim_state["crude"] = request.crude_id
    
    # Mock simulation results
    products = {
        "gasoline": request.feed_rate * 0.25,
        "diesel": request.feed_rate * 0.30,
        "atf": request.feed_rate * 0.12,
        "lpg": request.feed_rate * 0.05,
        "fuel_oil": request.feed_rate * 0.08
    }
    
    kpis = {
        "total_yield": sum(products.values()) / request.feed_rate * 100,
        "energy_intensity": 45.2,  # kWh/t
        "h2_balance": 2.5  # t/h surplus
    }
    
    economics = {
        "revenue": 52000,  # $/h
        "margin_bbl": 8.5  # $/bbl
    }
    
    emissions = {
        "co2_per_bbl": 25.3,  # kg/bbl
        "so2_total": 0.15  # t/h
    }
    
    sim_state["products"] = products
    sim_state["kpis"] = kpis
    sim_state["running"] = False
    
    return SimulationResponse(
        success=True,
        products=products,
        kpis=kpis,
        economics=economics,
        emissions=emissions,
        alarms=[]
    )


@app.get("/api/crudes")
async def list_crudes():
    """List available crudes in database"""
    crudes = [
        {"id": "arab_light", "name": "Arab Light", "api": 33.0, "sulfur": 2.0},
        {"id": "arab_heavy", "name": "Arab Heavy", "api": 27.5, "sulfur": 2.8},
        {"id": "bombay_high", "name": "Bombay High", "api": 38.5, "sulfur": 0.2},
        {"id": "urals", "name": "Urals", "api": 31.5, "sulfur": 1.3},
        {"id": "bonny_light", "name": "Bonny Light", "api": 33.9, "sulfur": 0.2}
    ]
    return {"crudes": crudes}


# WebSocket for live updates
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass


manager = ConnectionManager()


@app.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for live simulation updates"""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive
            data = await websocket.receive_text()
            
            # Echo back current state
            await websocket.send_json(sim_state)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

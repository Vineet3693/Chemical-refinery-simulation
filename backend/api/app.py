"""FastAPI application entry point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
from typing import Dict, Any
from backend.api.routes import router as sim_router
from backend.api.websocket import websocket_endpoint
from backend.solver.topology import create_default_topology
from backend.core.stream import Stream

# Global simulation state
sim_state: Dict[str, Any] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize simulation on startup."""
    global sim_state
    # Initialize default topology
    topology = create_default_topology()
    sim_state = {
        "topology": topology,
        "streams": {},
        "unit_results": {},
        "alarms": [],
        "running": False
    }
    print("✓ ChemRAG Refinery Simulator initialized")
    yield
    # Cleanup on shutdown
    sim_state.clear()
    print("✓ Simulation shutdown complete")


app = FastAPI(
    title="ChemRAG Refinery Simulator",
    description="AI-powered digital twin of a crude oil refinery",
    version="2.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(sim_router, prefix="/api")

# WebSocket endpoint
@app.websocket("/ws/live")
async def websocket_route(websocket):
    await websocket_endpoint(websocket, sim_state)


@app.get("/")
async def root():
    return {
        "name": "ChemRAG Refinery Simulator",
        "version": "2.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}

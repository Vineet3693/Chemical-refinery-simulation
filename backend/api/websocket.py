"""WebSocket handler for real-time simulation streaming."""
from fastapi import WebSocket, WebSocketDisconnect
import asyncio
import json
from typing import Dict, Any


async def websocket_endpoint(websocket: WebSocket, sim_state: Dict[str, Any]):
    """Handle WebSocket connection for live simulation data."""
    await websocket.accept()
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message = json.loads(data)
            
            msg_type = message.get("type")
            
            if msg_type == "start_simulation":
                # Start live simulation mode
                sim_state["running"] = True
                await websocket.send_json({
                    "type": "simulation_started",
                    "status": "running"
                })
                
                # Stream simulation updates
                update_count = 0
                while sim_state.get("running", False) and update_count < 10:
                    # Mock simulation tick
                    update = {
                        "type": "simulation_tick",
                        "tick": update_count,
                        "timestamp": asyncio.get_event_loop().time(),
                        "units": {
                            "cdu": {"temperature": 365.0 + update_count * 0.5, "pressure": 2.1},
                            "fcc": {"riser_temp": 520.0, "regen_temp": 705.0},
                            "reformer": {"severity": 85.0, "ron": 95.5}
                        },
                        "kpis": {
                            "margin": 3.95 - update_count * 0.05,
                            "yield": 87.5 + update_count * 0.1
                        }
                    }
                    await websocket.send_json(update)
                    await asyncio.sleep(0.5)  # Simulate calculation time
                    update_count += 1
                    
            elif msg_type == "stop_simulation":
                sim_state["running"] = False
                await websocket.send_json({
                    "type": "simulation_stopped",
                    "status": "stopped"
                })
                
            elif msg_type == "update_unit":
                # Update unit configuration
                unit_id = message.get("unit_id")
                params = message.get("parameters", {})
                await websocket.send_json({
                    "type": "unit_updated",
                    "unit_id": unit_id,
                    "parameters": params,
                    "status": "success"
                })
                
            elif msg_type == "get_status":
                await websocket.send_json({
                    "type": "status",
                    "running": sim_state.get("running", False),
                    "alarms": sim_state.get("alarms", []),
                    "timestamp": asyncio.get_event_loop().time()
                })
                
    except WebSocketDisconnect:
        sim_state["running"] = False
        print("WebSocket client disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
        sim_state["running"] = False

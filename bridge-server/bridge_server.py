#!/usr/bin/env python3
"""
AI Grading Bridge Server

WebSocket server that bridges between Claude Desktop (via MCP) and DaVinci Resolve OFX plugins.
Handles bidirectional communication for real-time color grading control.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Optional, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Data models
class GradingParameters(BaseModel):
    """Color grading parameters"""
    lift_red: Optional[float] = None
    lift_green: Optional[float] = None
    lift_blue: Optional[float] = None
    gamma_red: Optional[float] = None
    gamma_green: Optional[float] = None
    gamma_blue: Optional[float] = None
    gain_red: Optional[float] = None
    gain_green: Optional[float] = None
    gain_blue: Optional[float] = None
    saturation: Optional[float] = None
    contrast: Optional[float] = None
    pivot: Optional[float] = None
    temperature: Optional[float] = None
    tint: Optional[float] = None


class GradingInstance:
    """Represents a connected OFX plugin instance"""

    def __init__(self, instance_id: str, websocket: WebSocket):
        self.instance_id = instance_id
        self.websocket = websocket
        self.node_name: Optional[str] = None
        self.clip_name: Optional[str] = None
        self.connected_at = datetime.now()
        self.last_analysis: Optional[Dict[str, Any]] = None
        self.current_parameters: Dict[str, float] = {}

    def to_dict(self) -> Dict[str, Any]:
        """Convert instance to dictionary for API responses"""
        return {
            "instance_id": self.instance_id,
            "node_name": self.node_name,
            "clip_name": self.clip_name,
            "connected_at": self.connected_at.isoformat(),
            "has_analysis": self.last_analysis is not None,
            "current_parameters": self.current_parameters
        }


class BridgeServer:
    """Main bridge server managing plugin connections and command routing"""

    def __init__(self):
        self.instances: Dict[str, GradingInstance] = {}
        self.app = FastAPI(title="AI Grading Bridge Server")

        # Enable CORS
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        self._setup_routes()

    def _setup_routes(self):
        """Setup API routes"""

        @self.app.get("/")
        async def root():
            return {
                "name": "AI Grading Bridge Server",
                "version": "1.0.0",
                "status": "running",
                "active_instances": len(self.instances)
            }

        @self.app.get("/instances")
        async def list_instances():
            """List all connected plugin instances"""
            return {
                "instances": [inst.to_dict() for inst in self.instances.values()]
            }

        @self.app.get("/instances/{instance_id}")
        async def get_instance(instance_id: str):
            """Get details of a specific instance"""
            if instance_id not in self.instances:
                raise HTTPException(status_code=404, detail="Instance not found")
            return self.instances[instance_id].to_dict()

        @self.app.get("/instances/{instance_id}/analysis")
        async def get_analysis(instance_id: str):
            """Get the latest frame analysis for an instance"""
            if instance_id not in self.instances:
                raise HTTPException(status_code=404, detail="Instance not found")

            instance = self.instances[instance_id]
            if not instance.last_analysis:
                raise HTTPException(status_code=404, detail="No analysis available")

            return instance.last_analysis

        @self.app.post("/instances/{instance_id}/parameters")
        async def set_parameters(instance_id: str, params: GradingParameters):
            """Send parameter updates to a plugin instance"""
            if instance_id not in self.instances:
                raise HTTPException(status_code=404, detail="Instance not found")

            instance = self.instances[instance_id]

            # Filter out None values
            param_dict = {k: v for k, v in params.dict().items() if v is not None}

            if not param_dict:
                raise HTTPException(status_code=400, detail="No parameters provided")

            # Send to plugin
            message = {
                "command": "set_parameters",
                "parameters": param_dict
            }

            try:
                await instance.websocket.send_json(message)
                logger.info(f"Sent parameters to {instance_id}: {param_dict}")
                return {"status": "sent", "parameters": param_dict}
            except Exception as e:
                logger.error(f"Failed to send parameters to {instance_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/instances/{instance_id}/reset")
        async def reset_parameters(instance_id: str):
            """Reset all parameters to defaults"""
            if instance_id not in self.instances:
                raise HTTPException(status_code=404, detail="Instance not found")

            instance = self.instances[instance_id]
            message = {"command": "reset"}

            try:
                await instance.websocket.send_json(message)
                logger.info(f"Sent reset command to {instance_id}")
                return {"status": "sent"}
            except Exception as e:
                logger.error(f"Failed to send reset to {instance_id}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.websocket("/plugin")
        async def plugin_websocket(websocket: WebSocket):
            """WebSocket endpoint for OFX plugins"""
            await websocket.accept()
            instance_id: Optional[str] = None

            try:
                # Wait for registration message
                data = await websocket.receive_json()

                if data.get("event") != "register":
                    await websocket.close(code=1003, reason="Expected registration")
                    return

                instance_id = data.get("instance_id")
                if not instance_id:
                    await websocket.close(code=1003, reason="Missing instance_id")
                    return

                # Create instance
                instance = GradingInstance(instance_id, websocket)
                instance.node_name = data.get("node_name")
                instance.clip_name = data.get("clip_name")

                self.instances[instance_id] = instance
                logger.info(f"Plugin registered: {instance_id} ({instance.node_name} - {instance.clip_name})")

                # Send acknowledgment
                await websocket.send_json({
                    "event": "registered",
                    "instance_id": instance_id
                })

                # Handle incoming messages
                while True:
                    data = await websocket.receive_json()
                    await self._handle_plugin_message(instance, data)

            except WebSocketDisconnect:
                logger.info(f"Plugin disconnected: {instance_id}")
            except Exception as e:
                logger.error(f"WebSocket error for {instance_id}: {e}")
            finally:
                if instance_id and instance_id in self.instances:
                    del self.instances[instance_id]
                    logger.info(f"Removed instance: {instance_id}")

    async def _handle_plugin_message(self, instance: GradingInstance, data: Dict[str, Any]):
        """Handle messages from plugin"""
        event = data.get("event")

        if event == "analysis":
            # Store frame analysis data
            instance.last_analysis = {
                "timestamp": datetime.now().isoformat(),
                "avg_luminance": data.get("avg_luminance"),
                "min_luminance": data.get("min_luminance"),
                "max_luminance": data.get("max_luminance"),
                "clipped_blacks_pct": data.get("clipped_blacks_pct"),
                "clipped_whites_pct": data.get("clipped_whites_pct"),
                "histogram_r": data.get("histogram_r"),
                "histogram_g": data.get("histogram_g"),
                "histogram_b": data.get("histogram_b"),
                "histogram_luma": data.get("histogram_luma")
            }
            logger.debug(f"Received analysis from {instance.instance_id}")

        elif event == "parameters_updated":
            # Plugin confirms parameter update
            instance.current_parameters.update(data.get("parameters", {}))
            logger.debug(f"Parameters updated on {instance.instance_id}")

        else:
            logger.warning(f"Unknown event from plugin: {event}")

    def run(self, host: str = "127.0.0.1", port: int = 9876):
        """Start the bridge server"""
        logger.info("AI Grading Bridge Server starting...")
        logger.info(f"Listening on http://{host}:{port}")
        logger.info(f"WebSocket endpoint: ws://{host}:{port}/plugin")

        uvicorn.run(self.app, host=host, port=port, log_level="info")


def main():
    """Main entry point"""
    server = BridgeServer()
    server.run()


if __name__ == "__main__":
    main()

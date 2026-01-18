#!/usr/bin/env python3
"""
MCP Server for DaVinci Resolve Grading Control

Provides tools for Claude Desktop to control color grading in DaVinci Resolve
via the AI Grading Bridge.
"""

import asyncio
import json
import logging
import sys
from typing import Any, Dict, List, Optional
import httpx
from mcp.server import Server
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource
from mcp.server.stdio import stdio_server

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.FileHandler('/tmp/mcp_grading_tools.log'), logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# Bridge server configuration
BRIDGE_SERVER_URL = "http://127.0.0.1:9876"


class GradingMCPServer:
    """MCP Server for grading control"""

    def __init__(self):
        self.server = Server("resolve-grading")
        self.http_client: Optional[httpx.AsyncClient] = None
        self._setup_handlers()

    def _setup_handlers(self):
        """Setup MCP request handlers"""

        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            """List available tools"""
            return [
                Tool(
                    name="list_grading_instances",
                    description="List all active grading plugin instances connected to the bridge. Shows instance IDs, node names, and clip names.",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                ),
                Tool(
                    name="get_instance_details",
                    description="Get detailed information about a specific grading instance, including current parameters and connection status.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "instance_id": {
                                "type": "string",
                                "description": "The instance ID of the grading plugin"
                            }
                        },
                        "required": ["instance_id"]
                    }
                ),
                Tool(
                    name="analyze_shot",
                    description="Get the latest frame analysis for a shot, including luminance statistics, clipping information, and histogram data.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "instance_id": {
                                "type": "string",
                                "description": "The instance ID of the grading plugin"
                            }
                        },
                        "required": ["instance_id"]
                    }
                ),
                Tool(
                    name="set_grading_parameters",
                    description="Set color grading parameters for a specific instance. All parameters are optional. Values typically range from -1.0 to 1.0, with 0.0 as neutral.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "instance_id": {
                                "type": "string",
                                "description": "The instance ID of the grading plugin"
                            },
                            "lift_red": {"type": "number", "description": "Red lift/shadows (typically -0.5 to 0.5)"},
                            "lift_green": {"type": "number", "description": "Green lift/shadows (typically -0.5 to 0.5)"},
                            "lift_blue": {"type": "number", "description": "Blue lift/shadows (typically -0.5 to 0.5)"},
                            "gamma_red": {"type": "number", "description": "Red gamma/midtones (typically -0.5 to 0.5)"},
                            "gamma_green": {"type": "number", "description": "Green gamma/midtones (typically -0.5 to 0.5)"},
                            "gamma_blue": {"type": "number", "description": "Blue gamma/midtones (typically -0.5 to 0.5)"},
                            "gain_red": {"type": "number", "description": "Red gain/highlights (typically -0.5 to 0.5)"},
                            "gain_green": {"type": "number", "description": "Green gain/highlights (typically -0.5 to 0.5)"},
                            "gain_blue": {"type": "number", "description": "Blue gain/highlights (typically -0.5 to 0.5)"},
                            "saturation": {"type": "number", "description": "Overall saturation (0.0 = B&W, 1.0 = normal, >1.0 = oversaturated)"},
                            "contrast": {"type": "number", "description": "Overall contrast (typically -0.5 to 0.5)"},
                            "pivot": {"type": "number", "description": "Contrast pivot point (0.0 to 1.0)"},
                            "temperature": {"type": "number", "description": "Color temperature (negative = cooler, positive = warmer)"},
                            "tint": {"type": "number", "description": "Green/magenta tint (negative = green, positive = magenta)"}
                        },
                        "required": ["instance_id"]
                    }
                ),
                Tool(
                    name="reset_grading",
                    description="Reset all grading parameters to their default neutral values for a specific instance.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "instance_id": {
                                "type": "string",
                                "description": "The instance ID of the grading plugin"
                            }
                        },
                        "required": ["instance_id"]
                    }
                ),
                Tool(
                    name="analyze_and_suggest",
                    description="Analyze the current shot and provide suggested adjustments based on the analysis. This tool combines analysis with AI suggestions.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "instance_id": {
                                "type": "string",
                                "description": "The instance ID of the grading plugin"
                            },
                            "creative_intent": {
                                "type": "string",
                                "description": "Optional creative direction (e.g., 'cinematic', 'warm sunset', 'cool and desaturated')"
                            }
                        },
                        "required": ["instance_id"]
                    }
                )
            ]

        @self.server.call_tool()
        async def call_tool(name: str, arguments: Any) -> list[TextContent]:
            """Handle tool calls"""
            logger.info(f"Tool called: {name} with args: {arguments}")

            try:
                if name == "list_grading_instances":
                    return await self._list_instances()
                elif name == "get_instance_details":
                    return await self._get_instance_details(arguments["instance_id"])
                elif name == "analyze_shot":
                    return await self._analyze_shot(arguments["instance_id"])
                elif name == "set_grading_parameters":
                    return await self._set_parameters(arguments)
                elif name == "reset_grading":
                    return await self._reset_grading(arguments["instance_id"])
                elif name == "analyze_and_suggest":
                    return await self._analyze_and_suggest(
                        arguments["instance_id"],
                        arguments.get("creative_intent")
                    )
                else:
                    return [TextContent(type="text", text=f"Unknown tool: {name}")]

            except httpx.ConnectError:
                error_msg = (
                    "❌ Cannot connect to bridge server.\n\n"
                    "Please make sure the bridge server is running:\n"
                    "  cd bridge-server\n"
                    "  python bridge_server.py\n\n"
                    f"Expected bridge server at: {BRIDGE_SERVER_URL}"
                )
                return [TextContent(type="text", text=error_msg)]
            except Exception as e:
                logger.error(f"Error in {name}: {e}", exc_info=True)
                return [TextContent(type="text", text=f"Error: {str(e)}")]

    async def _ensure_client(self):
        """Ensure HTTP client is initialized"""
        if self.http_client is None:
            self.http_client = httpx.AsyncClient(timeout=10.0)

    async def _list_instances(self) -> list[TextContent]:
        """List all active instances"""
        await self._ensure_client()
        response = await self.http_client.get(f"{BRIDGE_SERVER_URL}/instances")
        response.raise_for_status()
        data = response.json()

        instances = data.get("instances", [])

        if not instances:
            return [TextContent(
                type="text",
                text="No active grading instances connected.\n\n"
                     "To connect:\n"
                     "1. Open DaVinci Resolve\n"
                     "2. Add 'AI Grading Bridge' effect to a color node\n"
                     "3. Click 'Connect' in the plugin inspector"
            )]

        # Format instance list
        lines = ["Active Grading Instances:\n"]
        for inst in instances:
            status = "🟢" if inst else "🔴"
            lines.append(f"- {inst['instance_id']} {status}")
            if inst.get('node_name'):
                lines.append(f"  - Node: {inst['node_name']}")
            if inst.get('clip_name'):
                lines.append(f"  - Clip: {inst['clip_name']}")
            if inst.get('has_analysis'):
                lines.append(f"  - ✓ Analysis available")
            lines.append("")

        return [TextContent(type="text", text="\n".join(lines))]

    async def _get_instance_details(self, instance_id: str) -> list[TextContent]:
        """Get instance details"""
        await self._ensure_client()
        response = await self.http_client.get(f"{BRIDGE_SERVER_URL}/instances/{instance_id}")
        response.raise_for_status()
        data = response.json()

        lines = [
            f"Instance: {data['instance_id']}",
            f"Node: {data.get('node_name', 'Unknown')}",
            f"Clip: {data.get('clip_name', 'Unknown')}",
            f"Connected: {data.get('connected_at', 'Unknown')}",
            f"Analysis Available: {'Yes' if data.get('has_analysis') else 'No'}",
            ""
        ]

        if data.get('current_parameters'):
            lines.append("Current Parameters:")
            for key, value in data['current_parameters'].items():
                lines.append(f"  {key}: {value}")

        return [TextContent(type="text", text="\n".join(lines))]

    async def _analyze_shot(self, instance_id: str) -> list[TextContent]:
        """Get shot analysis"""
        await self._ensure_client()
        response = await self.http_client.get(f"{BRIDGE_SERVER_URL}/instances/{instance_id}/analysis")
        response.raise_for_status()
        data = response.json()

        lines = [
            f"Frame Analysis for {instance_id}:",
            f"",
            f"Luminance:",
            f"  Average: {data.get('avg_luminance', 0):.2%}",
            f"  Min: {data.get('min_luminance', 0):.2%}",
            f"  Max: {data.get('max_luminance', 0):.2%}",
            f"",
            f"Clipping:",
            f"  Blacks: {data.get('clipped_blacks_pct', 0):.1f}%",
            f"  Whites: {data.get('clipped_whites_pct', 0):.1f}%",
            f"",
            f"Timestamp: {data.get('timestamp', 'Unknown')}"
        ]

        # Add warnings
        warnings = []
        if data.get('clipped_blacks_pct', 0) > 5:
            warnings.append("⚠️  Significant shadow clipping detected")
        if data.get('clipped_whites_pct', 0) > 5:
            warnings.append("⚠️  Significant highlight clipping detected")
        if data.get('avg_luminance', 0.5) < 0.3:
            warnings.append("💡 Image appears underexposed")
        elif data.get('avg_luminance', 0.5) > 0.7:
            warnings.append("💡 Image appears overexposed")

        if warnings:
            lines.append("")
            lines.extend(warnings)

        return [TextContent(type="text", text="\n".join(lines))]

    async def _set_parameters(self, args: Dict[str, Any]) -> list[TextContent]:
        """Set grading parameters"""
        await self._ensure_client()
        instance_id = args.pop("instance_id")

        # Filter out None values
        params = {k: v for k, v in args.items() if v is not None}

        if not params:
            return [TextContent(type="text", text="No parameters provided to set.")]

        response = await self.http_client.post(
            f"{BRIDGE_SERVER_URL}/instances/{instance_id}/parameters",
            json=params
        )
        response.raise_for_status()

        lines = [f"✓ Parameters sent to {instance_id}:", ""]
        for key, value in params.items():
            lines.append(f"  {key}: {value}")

        return [TextContent(type="text", text="\n".join(lines))]

    async def _reset_grading(self, instance_id: str) -> list[TextContent]:
        """Reset grading to defaults"""
        await self._ensure_client()
        response = await self.http_client.post(f"{BRIDGE_SERVER_URL}/instances/{instance_id}/reset")
        response.raise_for_status()

        return [TextContent(type="text", text=f"✓ Reset command sent to {instance_id}")]

    async def _analyze_and_suggest(self, instance_id: str, creative_intent: Optional[str]) -> list[TextContent]:
        """Analyze shot and provide suggestions"""
        await self._ensure_client()

        # Get analysis
        response = await self.http_client.get(f"{BRIDGE_SERVER_URL}/instances/{instance_id}/analysis")
        response.raise_for_status()
        analysis = response.json()

        # Generate suggestions based on analysis
        suggestions = []
        params_to_set = {}

        avg_lum = analysis.get('avg_luminance', 0.5)
        clipped_blacks = analysis.get('clipped_blacks_pct', 0)
        clipped_whites = analysis.get('clipped_whites_pct', 0)

        # Basic exposure corrections
        if avg_lum < 0.35:
            suggestions.append("Image is underexposed - suggesting lift increase")
            params_to_set['gamma_red'] = 0.1
            params_to_set['gamma_green'] = 0.1
            params_to_set['gamma_blue'] = 0.1
        elif avg_lum > 0.65:
            suggestions.append("Image is overexposed - suggesting gamma reduction")
            params_to_set['gamma_red'] = -0.1
            params_to_set['gamma_green'] = -0.1
            params_to_set['gamma_blue'] = -0.1

        # Handle clipping
        if clipped_blacks > 5:
            suggestions.append("Shadow clipping detected - lifting blacks")
            params_to_set['lift_red'] = 0.05
            params_to_set['lift_green'] = 0.05
            params_to_set['lift_blue'] = 0.05

        if clipped_whites > 5:
            suggestions.append("Highlight clipping detected - reducing gain")
            params_to_set['gain_red'] = -0.05
            params_to_set['gain_green'] = -0.05
            params_to_set['gain_blue'] = -0.05

        # Apply creative intent
        if creative_intent:
            intent_lower = creative_intent.lower()

            if "cinematic" in intent_lower:
                suggestions.append("Applying cinematic look: lifted blacks, slight desaturation")
                params_to_set['lift_red'] = params_to_set.get('lift_red', 0) + 0.05
                params_to_set['lift_green'] = params_to_set.get('lift_green', 0) + 0.05
                params_to_set['lift_blue'] = params_to_set.get('lift_blue', 0) + 0.05
                params_to_set['saturation'] = 0.85

            if "warm" in intent_lower or "sunset" in intent_lower:
                suggestions.append("Adding warm tones")
                params_to_set['temperature'] = 0.15
                params_to_set['lift_red'] = params_to_set.get('lift_red', 0) + 0.02
                params_to_set['gain_blue'] = params_to_set.get('gain_blue', 0) - 0.03

            if "cool" in intent_lower or "cold" in intent_lower:
                suggestions.append("Adding cool tones")
                params_to_set['temperature'] = -0.15
                params_to_set['lift_blue'] = params_to_set.get('lift_blue', 0) + 0.02
                params_to_set['gain_red'] = params_to_set.get('gain_red', 0) - 0.03

            if "desaturated" in intent_lower or "muted" in intent_lower:
                suggestions.append("Reducing saturation")
                params_to_set['saturation'] = 0.7

        lines = [
            f"Analysis & Suggestions for {instance_id}:",
            "",
            "Analysis:",
            f"  Average Luminance: {avg_lum:.2%}",
            f"  Clipped Blacks: {clipped_blacks:.1f}%",
            f"  Clipped Whites: {clipped_whites:.1f}%",
            ""
        ]

        if creative_intent:
            lines.append(f"Creative Intent: {creative_intent}")
            lines.append("")

        if suggestions:
            lines.append("Suggestions:")
            for sug in suggestions:
                lines.append(f"  • {sug}")
            lines.append("")

        if params_to_set:
            lines.append("Recommended Parameters:")
            for key, value in params_to_set.items():
                lines.append(f"  {key}: {value:.3f}")
            lines.append("")
            lines.append("Use set_grading_parameters to apply these suggestions.")
        else:
            lines.append("No adjustments needed - image looks well balanced!")

        return [TextContent(type="text", text="\n".join(lines))]

    async def run(self):
        """Run the MCP server"""
        async with stdio_server() as (read_stream, write_stream):
            logger.info("MCP Grading Tools server starting...")
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )


async def main():
    """Main entry point"""
    server = GradingMCPServer()
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())

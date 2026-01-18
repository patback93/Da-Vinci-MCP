#!/usr/bin/env python3
"""
Plugin Simulator for Testing

Simulates an OFX plugin connection to test the bridge server and MCP server
without needing DaVinci Resolve.
"""

import asyncio
import json
import random
import websockets
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BRIDGE_URL = "ws://localhost:9876/plugin"


async def simulate_plugin():
    """Simulate an OFX plugin connecting to the bridge"""

    instance_id = "test-clip-001"
    logger.info(f"Starting plugin simulator: {instance_id}")

    try:
        async with websockets.connect(BRIDGE_URL) as ws:
            # Register with bridge
            registration = {
                "event": "register",
                "instance_id": instance_id,
                "node_name": "Corrector 1",
                "clip_name": "Interview_A.mov"
            }
            await ws.send(json.dumps(registration))
            logger.info("Sent registration")

            # Wait for acknowledgment
            response = await ws.recv()
            data = json.loads(response)
            logger.info(f"Received: {data}")

            if data.get("event") == "registered":
                logger.info("✓ Successfully registered with bridge")

            # Send initial fake analysis
            analysis = {
                "event": "analysis",
                "avg_luminance": 0.42 + random.uniform(-0.05, 0.05),
                "min_luminance": 0.05,
                "max_luminance": 0.95,
                "clipped_blacks_pct": 2.1,
                "clipped_whites_pct": 0.5,
                "histogram_r": [random.randint(0, 1000) for _ in range(256)],
                "histogram_g": [random.randint(0, 1000) for _ in range(256)],
                "histogram_b": [random.randint(0, 1000) for _ in range(256)],
                "histogram_luma": [random.randint(0, 1000) for _ in range(256)]
            }
            await ws.send(json.dumps(analysis))
            logger.info("Sent initial frame analysis")

            # Listen for commands and periodically send analysis updates
            logger.info("\n✓ Plugin simulator ready!")
            logger.info("Now try using Claude Desktop to control this simulated clip:\n")
            logger.info("  - 'List the grading instances'")
            logger.info("  - 'Analyze the shot'")
            logger.info("  - 'Set saturation to 0.8'")
            logger.info("  - 'Give it a warm cinematic look'\n")

            analysis_task = asyncio.create_task(send_periodic_analysis(ws, analysis))
            command_task = asyncio.create_task(receive_commands(ws))

            await asyncio.gather(analysis_task, command_task)

    except ConnectionRefusedError:
        logger.error("❌ Could not connect to bridge server!")
        logger.error("Make sure the bridge server is running:")
        logger.error("  python bridge_server.py")
    except Exception as e:
        logger.error(f"Error: {e}")


async def send_periodic_analysis(ws, base_analysis):
    """Send frame analysis every few seconds"""
    while True:
        await asyncio.sleep(5)

        # Add slight variations to simulate changing frames
        analysis = base_analysis.copy()
        analysis["avg_luminance"] += random.uniform(-0.02, 0.02)
        analysis["avg_luminance"] = max(0, min(1, analysis["avg_luminance"]))

        await ws.send(json.dumps(analysis))
        logger.debug("Sent periodic analysis update")


async def receive_commands(ws):
    """Receive and log commands from bridge"""
    while True:
        try:
            message = await ws.recv()
            data = json.loads(message)

            command = data.get("command")

            if command == "set_parameters":
                params = data.get("parameters", {})
                logger.info(f"\n📥 Received grading command:")
                logger.info(f"   Command: {command}")
                logger.info(f"   Parameters:")
                for key, value in params.items():
                    logger.info(f"      {key}: {value}")

                # Send confirmation
                confirmation = {
                    "event": "parameters_updated",
                    "parameters": params
                }
                await ws.send(json.dumps(confirmation))
                logger.info("   ✓ Confirmed parameter update\n")

            elif command == "reset":
                logger.info(f"\n📥 Received reset command")
                logger.info("   ✓ Reset to defaults\n")

                confirmation = {
                    "event": "parameters_updated",
                    "parameters": {}
                }
                await ws.send(json.dumps(confirmation))

            else:
                logger.warning(f"Unknown command: {command}")

        except Exception as e:
            logger.error(f"Error receiving command: {e}")
            break


def main():
    """Main entry point"""
    print("=" * 60)
    print("AI Grading Bridge - Plugin Simulator")
    print("=" * 60)
    print()
    print("This simulates an OFX plugin for testing without DaVinci Resolve.")
    print()
    print("Make sure the bridge server is running first:")
    print("  python bridge_server.py")
    print()
    print("=" * 60)
    print()

    try:
        asyncio.run(simulate_plugin())
    except KeyboardInterrupt:
        print("\n\nSimulator stopped by user")


if __name__ == "__main__":
    main()

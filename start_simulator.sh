#!/bin/bash
# Start the Plugin Simulator for Testing

echo "========================================"
echo "AI Grading Bridge - Plugin Simulator"
echo "========================================"
echo ""
echo "This simulates an OFX plugin for testing."
echo "Make sure the bridge server is running first!"
echo ""
echo "Press Ctrl+C to stop"
echo ""

cd "$(dirname "$0")/bridge-server"
python test_plugin_simulator.py

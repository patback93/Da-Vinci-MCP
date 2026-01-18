#!/bin/bash
# Start the AI Grading Bridge Server

echo "========================================"
echo "AI Grading Bridge Server"
echo "========================================"
echo ""
echo "Starting bridge server on port 9876..."
echo "Press Ctrl+C to stop"
echo ""

cd "$(dirname "$0")/bridge-server"
python bridge_server.py

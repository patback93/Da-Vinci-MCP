# Project Structure

```
Da-Vinci-MCP/
├── README.md                    # Main project documentation
├── LICENSE                      # MIT License
├── STRUCTURE.md                 # This file - project structure
├── .gitignore                   # Git ignore rules
│
├── start_bridge.sh              # Quick start script for bridge server
├── start_simulator.sh           # Quick start script for plugin simulator
│
├── docs/                        # Documentation
│   └── SETUP.md                 # Detailed setup instructions
│
├── bridge-server/               # WebSocket bridge server
│   ├── bridge_server.py         # Main bridge server (FastAPI + WebSocket)
│   ├── test_plugin_simulator.py # Plugin simulator for testing
│   └── requirements.txt         # Python dependencies
│
├── mcp-server/                  # MCP server for Claude Desktop
│   ├── mcp_grading_tools.py     # MCP server implementation
│   └── requirements.txt         # Python dependencies
│
└── ofx-plugin/                  # DaVinci Resolve OFX plugin (in development)
    └── README.md                # OFX plugin documentation and roadmap
```

## Component Descriptions

### Bridge Server (`bridge-server/`)
The WebSocket relay server that connects the MCP server to OFX plugins.

**Key files:**
- `bridge_server.py` - Main server with WebSocket and HTTP endpoints
- `test_plugin_simulator.py` - Simulates an OFX plugin for testing
- `requirements.txt` - fastapi, uvicorn, websockets, pydantic

**Endpoints:**
- `GET /` - Server status
- `GET /instances` - List connected plugins
- `GET /instances/{id}` - Get instance details
- `GET /instances/{id}/analysis` - Get frame analysis
- `POST /instances/{id}/parameters` - Set grading parameters
- `POST /instances/{id}/reset` - Reset to defaults
- `WS /plugin` - WebSocket for OFX plugins

### MCP Server (`mcp-server/`)
Provides grading tools to Claude Desktop via the MCP protocol.

**Key files:**
- `mcp_grading_tools.py` - MCP server with 6 grading tools
- `requirements.txt` - mcp, httpx

**Available Tools:**
1. `list_grading_instances` - List all connected clips
2. `get_instance_details` - Get clip details and parameters
3. `analyze_shot` - Get frame analysis (luminance, clipping)
4. `set_grading_parameters` - Adjust grading (lift/gamma/gain/etc)
5. `reset_grading` - Reset to neutral
6. `analyze_and_suggest` - AI-powered grading suggestions

### OFX Plugin (`ofx-plugin/`)
DaVinci Resolve plugin (C++, currently in development).

**Status:** 🚧 In Development

**Planned features:**
- WebSocket client to connect to bridge server
- Color grading parameter controls
- Frame analysis (luminance, histograms, clipping)
- Inspector panel UI

### Documentation (`docs/`)
- `SETUP.md` - Complete setup guide for Claude Desktop integration

## Data Flow

```
User Input → Claude Desktop → MCP Server → Bridge Server → OFX Plugin → DaVinci Resolve
                                ↓              ↓              ↓
                             HTTP API      WebSocket       OFX API
```

## Quick Start

```bash
# 1. Install dependencies
cd bridge-server && pip install -r requirements.txt
cd ../mcp-server && pip install -r requirements.txt

# 2. Configure Claude Desktop (see docs/SETUP.md)

# 3. Start bridge server
./start_bridge.sh

# 4. (Optional) Test with simulator
./start_simulator.sh

# 5. Use Claude Desktop to control grading!
```

## Development Status

| Component | Status | Progress |
|-----------|--------|----------|
| Bridge Server | ✅ Complete | 100% |
| MCP Server | ✅ Complete | 100% |
| Documentation | ✅ Complete | 100% |
| Plugin Simulator | ✅ Complete | 100% |
| OFX Plugin | 🚧 In Development | 0% |

## File Counts

- Python files: 3
- Documentation: 4 (README.md, SETUP.md, STRUCTURE.md, ofx-plugin/README.md)
- Configuration: 2 (requirements.txt files)
- Scripts: 2 (start scripts)
- Total lines of code: ~1,200+

## Technologies Used

- **Backend**: Python 3.10+
- **Web Framework**: FastAPI
- **WebSocket**: websockets library
- **MCP**: Model Context Protocol SDK
- **HTTP Client**: httpx
- **Future OFX Plugin**: C++17, OpenFX SDK

# Da-Vinci-MCP: AI Grading Bridge

Control DaVinci Resolve color grading with natural language through Claude Desktop.

## Overview

The AI Grading Bridge connects Claude Desktop to DaVinci Resolve, enabling conversational control of color grading operations. Simply describe what you want ("make this shot warmer", "fix the crushed shadows", "give it a cinematic look") and Claude will analyze and adjust the grade accordingly.

## Architecture

```
┌─────────────────┐     ┌──────────────┐     ┌───────────────┐     ┌──────────────────┐
│                 │     │              │     │               │     │                  │
│ Claude Desktop  │◄───►│  MCP Server  │◄───►│ Bridge Server │◄───►│  OFX Plugin      │
│                 │     │              │     │  (WebSocket)  │     │  (DaVinci)       │
└─────────────────┘     └──────────────┘     └───────────────┘     └──────────────────┘
   Natural Language        Tools API          HTTP/WebSocket         Color Grading
```

### Components

1. **MCP Server** (`mcp-server/`) - Exposes grading tools to Claude Desktop via MCP protocol
2. **Bridge Server** (`bridge-server/`) - WebSocket relay between MCP and OFX plugins
3. **OFX Plugin** (`ofx-plugin/`) - DaVinci Resolve plugin that performs actual grading

## Features

- **Natural Language Control**: Describe grades conversationally
- **Real-time Analysis**: Get frame statistics and clipping warnings
- **AI Suggestions**: Claude analyzes shots and recommends adjustments
- **Multiple Instances**: Control multiple clips/nodes simultaneously
- **Creative Looks**: Apply preset styles (cinematic, warm, cool, desaturated, etc.)

## Quick Start

### Prerequisites

- Claude Desktop installed
- Python 3.10+ with pip
- DaVinci Resolve 17+ (for full functionality)

### Installation

#### 1. Install Bridge Server

```bash
cd bridge-server
pip install -r requirements.txt
```

#### 2. Install MCP Server

```bash
cd mcp-server
pip install -r requirements.txt
```

#### 3. Configure Claude Desktop

Find your Claude Desktop config file:

- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
- **Linux**: `~/.config/Claude/claude_desktop_config.json`

Add the MCP server configuration:

```json
{
  "mcpServers": {
    "resolve-grading": {
      "command": "python",
      "args": ["/absolute/path/to/Da-Vinci-MCP/mcp-server/mcp_grading_tools.py"]
    }
  }
}
```

**Important**: Replace `/absolute/path/to/` with the actual full path to your installation.

#### 4. Restart Claude Desktop

Completely quit and reopen Claude Desktop.

#### 5. Start the Bridge Server

```bash
cd bridge-server
python bridge_server.py
```

Keep this running while using the grading tools.

### Testing Without DaVinci Resolve

You can test the system with a simulated plugin before installing the OFX component:

```bash
cd bridge-server
python test_plugin_simulator.py
```

Then in Claude Desktop, try:
- "List the grading instances"
- "Analyze the shot and suggest improvements"
- "Set saturation to 0.8 and lift the blacks slightly"

## Usage Examples

Once everything is set up, have natural conversations with Claude:

### Basic Control

```
You: List all active grading instances
Claude: [Shows connected clips/nodes]

You: Show me the current parameters for shot-001
Claude: [Displays current grading state]

You: Reset the grade to defaults
Claude: ✓ Reset command sent
```

### Creative Grading

```
You: Give this shot a warm, golden hour look
Claude: I'll adjust the temperature and lift to create a warm sunset feel...
      [Sets temperature: 0.15, lift_red: 0.02, reduces blue gain]

You: Make it more cinematic with lifted blacks
Claude: Applying cinematic look with lifted blacks and reduced saturation...
      [Adjusts lift and saturation accordingly]

You: The highlights are blown out, can you fix that?
Claude: I'll reduce the gain to bring down the highlights...
```

### Analysis-Based Workflow

```
You: Analyze this shot for any issues
Claude: Analysis shows:
        - Average luminance: 62%
        - Clipped blacks: 8.2%
        ⚠️ Significant shadow clipping detected

        Suggestion: Lift the blacks to recover shadow detail

You: Go ahead and fix that
Claude: Adjusting lift to recover shadow detail...
```

### Batch Operations (Future)

```
You: Copy this grade to clips B, C, and D
You: Apply the warm sunset look to all interview shots
You: Save this as a preset called "Corporate Interview"
```

## Available Tools

Claude has access to these grading tools:

- `list_grading_instances` - Show all connected clips
- `get_instance_details` - Get detailed info about a clip
- `analyze_shot` - Get frame analysis (luminance, clipping, histograms)
- `set_grading_parameters` - Adjust color grading parameters
- `reset_grading` - Reset to default neutral grade
- `analyze_and_suggest` - Get AI-powered grading suggestions

## Grading Parameters

All parameters are optional and typically range from -1.0 to 1.0:

### Lift/Gamma/Gain (Shadows/Mids/Highlights)
- `lift_red`, `lift_green`, `lift_blue` - Shadow control
- `gamma_red`, `gamma_green`, `gamma_blue` - Midtone control
- `gain_red`, `gain_green`, `gain_blue` - Highlight control

### Global Adjustments
- `saturation` - 0.0 = B&W, 1.0 = normal, >1.0 = oversaturated
- `contrast` - Overall contrast adjustment
- `pivot` - Contrast pivot point (0.0 to 1.0)
- `temperature` - Negative = cooler, positive = warmer
- `tint` - Negative = green, positive = magenta

## Development Roadmap

### Current Status
- ✅ Bridge server with WebSocket support
- ✅ MCP server with core grading tools
- ✅ Frame analysis and AI suggestions
- ⏳ OFX plugin implementation (in progress)

### Planned Features
- [ ] Preset management (save/load/share looks)
- [ ] Batch operations (copy grades across clips)
- [ ] Advanced curve controls (custom RGB curves)
- [ ] LUT support (apply and generate LUTs)
- [ ] Scopes visualization (waveform, vectorscope)
- [ ] Timeline integration (navigate and grade shots)
- [ ] Collaboration features (share sessions)

## Architecture Details

### Communication Flow

1. **User → Claude Desktop**: Natural language request
2. **Claude → MCP Server**: Structured tool call via MCP protocol
3. **MCP Server → Bridge Server**: HTTP request with parameters
4. **Bridge Server → OFX Plugin**: WebSocket message with command
5. **OFX Plugin → DaVinci Resolve**: Native OFX parameter updates
6. **Responses flow back**: Analysis/confirmation back to Claude

### WebSocket Protocol

The bridge server uses a simple JSON protocol for plugin communication:

```json
// Plugin → Bridge (registration)
{
  "event": "register",
  "instance_id": "clip-001",
  "node_name": "Corrector 1",
  "clip_name": "Interview_A.mov"
}

// Bridge → Plugin (set parameters)
{
  "command": "set_parameters",
  "parameters": {
    "saturation": 0.85,
    "lift_red": 0.05
  }
}

// Plugin → Bridge (analysis data)
{
  "event": "analysis",
  "avg_luminance": 0.45,
  "clipped_blacks_pct": 2.1,
  "histogram_luma": [...]
}
```

## Troubleshooting

### Bridge server connection errors

**Error**: "Cannot connect to bridge server"

**Solution**: Ensure `bridge_server.py` is running:
```bash
cd bridge-server
python bridge_server.py
```

### MCP tools not appearing in Claude Desktop

**Checks**:
1. Verify config file syntax (valid JSON)
2. Use absolute paths in config
3. Restart Claude Desktop completely
4. Check Claude Desktop logs: `~/Library/Logs/Claude/mcp*.log` (macOS)

### Port already in use

**Error**: "Address already in use: 9876"

**Solution**: Find and kill the process using port 9876:
```bash
# macOS/Linux
lsof -ti:9876 | xargs kill -9

# Windows
netstat -ano | findstr :9876
taskkill /PID <PID> /F
```

## Contributing

Contributions welcome! Areas of interest:

- OFX plugin development (C++)
- Additional grading tools and features
- UI improvements for the bridge server
- Documentation and examples
- Testing and bug reports

## License

MIT License - See LICENSE file for details

## Acknowledgments

- Built with [Model Context Protocol (MCP)](https://modelcontextprotocol.io/)
- Uses [FastAPI](https://fastapi.tiangolo.com/) for the bridge server
- Integrates with [DaVinci Resolve](https://www.blackmagicdesign.com/products/davinciresolve) via OFX

## Support

- Issues: [GitHub Issues](https://github.com/patback93/Da-Vinci-MCP/issues)
- Documentation: See `docs/` folder
- Examples: See `docs/SETUP.md` for detailed setup guide

---

**Note**: This project is in active development. The OFX plugin component is currently being developed. You can test the MCP and bridge server components with the included simulator.

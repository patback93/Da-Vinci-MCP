# OFX Plugin for DaVinci Resolve

This directory will contain the OpenFX (OFX) plugin that integrates with DaVinci Resolve.

## Status

🚧 **In Development** - The OFX plugin is currently being developed.

## Overview

The OFX plugin will:
- Register as a color grading effect in DaVinci Resolve
- Connect to the bridge server via WebSocket
- Apply color grading parameters from Claude Desktop
- Send frame analysis data back to Claude
- Provide a UI in the Inspector panel for connection management

## Planned Architecture

```cpp
AIGradingBridge.ofx
├── Plugin Registration (OFX API)
├── WebSocket Client (connects to bridge server)
├── Parameter Handling (lift/gamma/gain/saturation/etc.)
├── Frame Analysis (luminance, histograms, clipping detection)
└── UI Components (connection status, settings)
```

## Development Requirements

- **OpenFX SDK**: https://github.com/ofxa/openfx
- **CMake**: For building the plugin
- **C++17 Compiler**: GCC, Clang, or MSVC
- **WebSocket Library**: Such as websocketpp or libwebsockets
- **JSON Library**: nlohmann/json for message parsing

## Building (Future)

```bash
mkdir build
cd build
cmake ..
make
```

## Installation (Future)

The compiled plugin will need to be placed in the OFX plugin directory:

- **macOS**: `/Library/OFX/Plugins/`
- **Windows**: `C:\Program Files\Common Files\OFX\Plugins\`
- **Linux**: `/usr/OFX/Plugins/`

## Testing

Until the plugin is complete, you can test the MCP and bridge server components using the simulator:

```bash
cd ../bridge-server
python test_plugin_simulator.py
```

## Key Features to Implement

### Phase 1: Basic Connectivity
- [x] Bridge server WebSocket protocol design
- [ ] OFX plugin skeleton
- [ ] WebSocket client integration
- [ ] Basic parameter passing (lift/gamma/gain)

### Phase 2: Frame Analysis
- [ ] Luminance calculation
- [ ] Histogram generation (RGB + Luma)
- [ ] Clipping detection
- [ ] Send analysis to bridge server

### Phase 3: Advanced Grading
- [ ] Temperature and tint controls
- [ ] Saturation and contrast
- [ ] Custom curves support
- [ ] LUT application

### Phase 4: UI and UX
- [ ] Inspector panel UI (connection button, status)
- [ ] Parameter visualization
- [ ] Preset management
- [ ] Real-time preview

## Contributing

If you'd like to help develop the OFX plugin:

1. Familiarize yourself with the [OFX Specification](http://openeffects.org/documentation/)
2. Review the bridge server WebSocket protocol in `../bridge-server/bridge_server.py`
3. Check the message format in the protocol documentation
4. Submit a PR with your contributions

## Resources

- [OpenFX Official Site](http://openeffects.org/)
- [OFX Programming Guide](http://openeffects.org/documentation/guide/)
- [DaVinci Resolve OFX Examples](https://github.com/blackmagicdesign/resolve-ofx-examples)
- [WebSocket Protocol RFC](https://datatracker.ietf.org/doc/html/rfc6455)

## License

MIT License - See LICENSE file for details

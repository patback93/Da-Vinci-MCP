# Setting Up AI Grading Bridge with Claude Desktop

This guide walks you through connecting the AI Grading Bridge to Claude Desktop so you can control DaVinci Resolve color grading via natural language.

## Prerequisites

- Claude Desktop installed
- Python 3.10+ installed
- DaVinci Resolve 17+ (for the OFX plugin - can test without it first)

## Step 1: Install the Bridge Server

```bash
# Navigate to the bridge-server directory
cd bridge-server

# Install dependencies
pip install -r requirements.txt

# Test that it runs (Ctrl+C to stop)
python bridge_server.py
```

You should see:
```
INFO:     AI Grading Bridge Server starting...
INFO:     Listening on http://127.0.0.1:9876
INFO:     WebSocket endpoint: ws://127.0.0.1:9876/plugin
```

## Step 2: Install the MCP Server Dependencies

```bash
# Navigate to the mcp-server directory
cd mcp-server

# Install dependencies
pip install -r requirements.txt
```

## Step 3: Configure Claude Desktop

### Find Your Config File

**macOS:**
```bash
# The config file is at:
~/Library/Application Support/Claude/claude_desktop_config.json

# Create it if it doesn't exist:
mkdir -p ~/Library/Application\ Support/Claude
touch ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

**Windows:**
```
%APPDATA%\Claude\claude_desktop_config.json
```

**Linux:**
```
~/.config/Claude/claude_desktop_config.json
```

### Edit the Config File

Open the config file in a text editor and add the MCP server configuration.

**If the file is empty or doesn't exist**, use this:

```json
{
  "mcpServers": {
    "resolve-grading": {
      "command": "python",
      "args": ["/FULL/PATH/TO/Da-Vinci-MCP/mcp-server/mcp_grading_tools.py"]
    }
  }
}
```

**If you already have other MCP servers**, add to the existing `mcpServers` object:

```json
{
  "mcpServers": {
    "existing-server": {
      "...": "..."
    },
    "resolve-grading": {
      "command": "python",
      "args": ["/FULL/PATH/TO/Da-Vinci-MCP/mcp-server/mcp_grading_tools.py"]
    }
  }
}
```

### Important: Use the Full Absolute Path!

Replace `/FULL/PATH/TO/` with the actual path. Examples:

**macOS:**
```json
"args": ["/Users/yourname/projects/Da-Vinci-MCP/mcp-server/mcp_grading_tools.py"]
```

**Windows:**
```json
"args": ["C:\\Users\\yourname\\projects\\Da-Vinci-MCP\\mcp-server\\mcp_grading_tools.py"]
```

**Linux:**
```json
"args": ["/home/yourname/Da-Vinci-MCP/mcp-server/mcp_grading_tools.py"]
```

### Alternative: Use Python Path Explicitly

If `python` isn't in your PATH, specify the full Python path:

**macOS (with Homebrew Python):**
```json
{
  "mcpServers": {
    "resolve-grading": {
      "command": "/opt/homebrew/bin/python3",
      "args": ["/Users/yourname/projects/Da-Vinci-MCP/mcp-server/mcp_grading_tools.py"]
    }
  }
}
```

**macOS (with pyenv):**
```json
{
  "mcpServers": {
    "resolve-grading": {
      "command": "/Users/yourname/.pyenv/shims/python",
      "args": ["/Users/yourname/projects/Da-Vinci-MCP/mcp-server/mcp_grading_tools.py"]
    }
  }
}
```

**Windows:**
```json
{
  "mcpServers": {
    "resolve-grading": {
      "command": "C:\\Python311\\python.exe",
      "args": ["C:\\Users\\yourname\\projects\\Da-Vinci-MCP\\mcp-server\\mcp_grading_tools.py"]
    }
  }
}
```

## Step 4: Restart Claude Desktop

**Completely quit Claude Desktop** (not just close the window):

- **macOS:** Cmd+Q or right-click dock icon → Quit
- **Windows:** Right-click system tray icon → Exit
- **Linux:** Quit from system tray

Then reopen Claude Desktop.

## Step 5: Verify the MCP Server is Connected

In Claude Desktop, you should see a hammer/tools icon (🔨) in the input area. Click it to see available tools - you should see the grading tools like:

- `list_grading_instances`
- `set_grading_parameters`
- `analyze_and_suggest`
- etc.

If you don't see them, check the Claude Desktop logs:

**macOS:**
```bash
tail -f ~/Library/Logs/Claude/mcp*.log
```

**Windows:**
```
%APPDATA%\Claude\logs\
```

## Step 6: Start the Bridge Server

Before using the grading tools, the bridge server must be running:

```bash
cd bridge-server
python bridge_server.py
```

**Keep this terminal open** while using Claude Desktop.

## Step 7: Test Without Resolve (Optional)

You can test the system without DaVinci Resolve by simulating a plugin connection.

### Terminal 1: Bridge Server
```bash
cd bridge-server
python bridge_server.py
```

### Terminal 2: Simulate Plugin
```bash
cd bridge-server
python test_plugin_simulator.py
```

### Terminal 3: Claude Desktop

Now in Claude Desktop, try:

> "List the grading instances"

Claude should use the `list_grading_instances` tool and show:
```
Active Grading Instances:
- test-clip-001 🟢
  - Node: Corrector 1
  - Clip: Interview_A.mov
```

Then try:

> "Analyze the shot and suggest a cinematic look"

> "Set lift_blue to 0.03 and saturation to 0.9"

You'll see the commands arrive in the simulator terminal!

## Step 8: Use with DaVinci Resolve (Full Setup)

Once you've built and installed the OFX plugin (see `ofx-plugin/README.md`):

1. Start the bridge server
2. Open DaVinci Resolve
3. Go to Color page
4. Add "AI Grading Bridge" effect to a node
5. Click "Connect" in the plugin's Inspector panel
6. Use Claude Desktop to control the grade!

## Troubleshooting

### "Bridge server not running" error
Make sure `python bridge_server.py` is running in a terminal.

### MCP tools not appearing
1. Check config file syntax (valid JSON?)
2. Verify the Python path is correct
3. Verify the script path is correct
4. Check Claude Desktop logs for errors
5. Try restarting Claude Desktop again

### Connection refused
The bridge server must be running on port 9876. Check if something else is using that port:
```bash
lsof -i :9876  # macOS/Linux
netstat -an | findstr 9876  # Windows
```

### Python module errors
Make sure you installed the requirements:
```bash
cd mcp-server
pip install -r requirements.txt
```

## Example Conversations

Once everything is set up, try these prompts in Claude Desktop:

**Basic control:**
> "List all grading instances"
> "Show me the current parameters for test-clip-001"
> "Reset the grade to defaults"

**Creative grading:**
> "Give this shot a warm, golden hour look"
> "Make it more cinematic with lifted blacks and desaturated colors"
> "The highlights are too hot, bring them down"

**Analysis-based:**
> "Analyze this shot and tell me if there are any issues"
> "The shadows seem crushed, can you fix that?"

**Batch operations (future):**
> "Copy the grade from shot A to shots B, C, and D"
> "Save this look as a preset called 'Interview Look'"
> "Apply the 'Interview Look' preset to all clips"

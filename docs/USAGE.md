# XLMCP Usage Guide

## Installation

### Requirements

- Python 3.10+
- Jupyter Server or JupyterHub
- Claude Code (for MCP integration)

### Install XLMCP

**From PyPI (Recommended):**

```bash
# - Install with pip
pip install xlmcp

# - Or with uv
uv pip install xlmcp
```

**From Source (Development):**

```bash
cd ~/devs/aix

# - Install in editable mode with uv (recommended)
uv pip install -e .

# - Or with pip
pip install -e .
```

This installs:
- `xlmcp` - CLI for server management
- `xlmcp-server` - MCP server executable
- All 17 Jupyter MCP tools

### Verify Installation

```bash
# - Check CLI is available
xlmcp --help

# - List all tools
xlmcp ls

# - Should show: Total Tools: 17
```

## Configuration

### Environment Variables (.env)

Create or edit `/home/quant0/devs/aix/.env`:

```bash
# - Jupyter Configuration
JUPYTER_SERVER_URL=http://127.0.0.1:51421/user/quant0
JUPYTER_API_TOKEN=your-token-here
JUPYTER_NOTEBOOK_DIR=~/
JUPYTER_ALLOWED_DIRS=~/projects,~/devs,~/research,~/
JUPYTER_WS_TIMEOUT=30
JUPYTER_EXEC_TIMEOUT=300

# - MCP Configuration
MCP_TRANSPORT=stdio
MCP_HTTP_PORT=8765
MCP_MAX_OUTPUT_TOKENS=25000
```

### Get Jupyter API Token

**For Jupyter Server:**
```bash
jupyter server list
# - Output shows: http://127.0.0.1:51421/?token=111b2065965b40ffaf21914c52a98735
```

**For JupyterHub:**
1. Go to JupyterHub admin panel
2. Navigate to User → API Tokens
3. Create new token

## Register with Claude Code

### Method 1: Using claude mcp command (Recommended)

```bash
# - Basic registration (uses .env configuration)
claude mcp add --transport stdio xlmcp -- python -m xlmcp.server

# - Or with explicit environment variables
claude mcp add \
  -e JUPYTER_SERVER_URL=http://127.0.0.1:51421/user/quant0 \
  -e JUPYTER_API_TOKEN=your-token-here \
  --transport stdio \
  xlmcp \
  -- python -m xlmcp.server
```

**Note:** The `--` is important - it separates the MCP server name from the command.

### Method 2: Using justfile helper

```bash
just mcp-register
```

### Verify Registration

```bash
# - List registered MCP servers
claude mcp list

# - Should show:
# xlmcp: python -m xlmcp.server

# - Check server status
xlmcp status

# - List tools
xlmcp ls
```

## CLI Commands

### Start Server

```bash
# - Start in background (default)
xlmcp start

# - Start in foreground (see logs)
xlmcp start -f
```

### Check Status

```bash
xlmcp status
```

**Output:**
```
============================================================
XLMCP Server Status
============================================================

Status:  ✓ Running
PID:     12345
Uptime:  01:23:45
Command: python -m xlmcp.server

============================================================
```

### List Tools

```bash
xlmcp ls
```

Shows all 17 tools with descriptions.

### Restart Server

```bash
# - Restart to pick up code changes or new tools
xlmcp restart
```

### Stop Server

```bash
xlmcp stop
```

### List Jupyter Kernels

```bash
xlmcp kernels
```

**Output:**
```
============================================================
Active Jupyter Kernels (2)
============================================================

Kernel ID:    abc123-def456-ghi789
Name:         python3
State:        idle
Connections:  1

Kernel ID:    xyz789-uvw012-rst345
Name:         python3
State:        busy
Connections:  2

============================================================
```

Shows all currently running Jupyter kernels with their status and connection information.

## Using Jupyter Tools

### List Notebooks

```python
# - In Claude Code
await jupyter_list_notebooks(directory="~/projects")

# - Find a notebook by name
await jupyter_find_notebook("analysis.ipynb")

# - Get metadata and cell summary
await jupyter_get_notebook_info("~/projects/analysis.ipynb")
```

### Execute Code

```python
# - Connect to notebook (normalised notebook->kernel matching)
await jupyter_connect_notebook("~/projects/analysis.ipynb")

# - Execute code in kernel
await jupyter_execute_code(kernel_id, "print('Hello')")

# - Execute specific cell
await jupyter_execute_cell("~/projects/analysis.ipynb", cell_index=0)
```

### Manage Notebooks

```python
# - Read notebook content
await jupyter_read_all_cells("~/projects/analysis.ipynb")

# - Read a single cell
await jupyter_read_cell("~/projects/analysis.ipynb", cell_index=2)

# - Add new cell
await jupyter_append_cell(
    "~/projects/analysis.ipynb",
    source="import pandas as pd",
    cell_type="code"
)

# - Insert a cell at a position
await jupyter_insert_cell(
    "~/projects/analysis.ipynb",
    cell_index=1,
    source="# Setup",
    cell_type="markdown"
)

# - Update cell
await jupyter_update_cell(
    "~/projects/analysis.ipynb",
    cell_index=2,
    source="# Updated code"
)

# - Delete a cell
await jupyter_delete_cell("~/projects/analysis.ipynb", cell_index=3)
```

### Manage Kernels

```python
# - List running kernels
await jupyter_list_kernels()

# - Start / stop a kernel
await jupyter_start_kernel(kernel_name="python3")
await jupyter_stop_kernel(kernel_id)

# - Restart / interrupt a kernel
await jupyter_restart_kernel(kernel_id)
await jupyter_interrupt_kernel(kernel_id)
```

## Common Workflows

### Initial Setup

```bash
# - 1. Install xlmcp
cd ~/devs/aix && uv pip install -e .

# - 2. Configure .env
cp env.example .env
vim .env  # Add Jupyter URL and token

# - 3. Register with Claude Code
claude mcp add --transport stdio xlmcp -- python -m xlmcp.server

# - 4. Verify
xlmcp status
xlmcp ls
```

### Daily Usage

```python
# - Connect to a notebook and execute
await jupyter_connect_notebook("~/projects/analysis.ipynb")
await jupyter_execute_cell("~/projects/analysis.ipynb", 0)

# - Read results back
await jupyter_read_all_cells("~/projects/analysis.ipynb")
```

## Troubleshooting

### Tools Not Appearing in Claude Code

**Issue:** Jupyter tools don't appear in Claude Code

**Solution:** Restart the MCP server

```bash
# - Method 1: Use CLI (recommended)
xlmcp restart

# - Method 2: Restart Claude Code
# Close and reopen Claude Code

# - Method 3: Re-register
claude mcp remove xlmcp
claude mcp add --transport stdio xlmcp -- python -m xlmcp.server
```

### Module Not Found Errors

**Issue:** Server can't import modules

**Solution:** Reinstall dependencies

```bash
cd ~/devs/aix
uv pip install -e .
```

### Server Won't Start

**Issue:** Server crashes on startup

**Solution:** Check for errors

```bash
# - Run in foreground to see errors
xlmcp start -f

# - Or check manually
python -m xlmcp.server
```

### Permission Errors

**Issue:** Can't access directories

**Solution:** Check `JUPYTER_ALLOWED_DIRS` in `.env`

```bash
# - Add directories to allowed list
JUPYTER_ALLOWED_DIRS=~/projects,~/devs,~/research,~/
```

### Cannot Connect to Notebook

**Issue:** `jupyter_connect_notebook` can't attach to a kernel

**Possible causes:**
1. No running kernel is associated with the notebook
2. Multiple kernels match the notebook path (ambiguous)
3. Wrong or non-allowed notebook path

**Solutions:**
```python
# - Check which kernels are running
await jupyter_list_kernels()

# - Start a kernel explicitly, then connect
await jupyter_start_kernel(kernel_name="python3")
await jupyter_connect_notebook("~/projects/analysis.ipynb")
```

## Advanced Configuration

### HTTP Transport (Remote Access)

```bash
# - In .env
MCP_TRANSPORT=http
MCP_HTTP_PORT=8765

# - Register with Claude Code
claude mcp add xlmcp --transport http http://your-server:8765
```

## Best Practices

1. **Security**: Only add trusted directories to `JUPYTER_ALLOWED_DIRS`
2. **Restart After Changes**: Run `xlmcp restart` to pick up code or config changes
3. **Foreground Debugging**: Use `xlmcp start -f` to see logs when diagnosing issues
4. **Timeouts**: Tune `JUPYTER_EXEC_TIMEOUT` for long-running cells

## Example Use Cases

### Code Analysis

```python
# - Connect to notebook
await jupyter_connect_notebook("~/projects/analysis.ipynb")

# - Read cells
await jupyter_read_all_cells("~/projects/analysis.ipynb")

# - Execute specific cell
await jupyter_execute_cell("~/projects/analysis.ipynb", cell_index=5)
```

### Notebook Authoring

```python
# - Append a code cell and run it
await jupyter_append_cell(
    "~/projects/analysis.ipynb",
    source="df.describe()",
    cell_type="code"
)
await jupyter_execute_cell("~/projects/analysis.ipynb", cell_index=-1)
```

## Getting Help

- **CLI Help**: `xlmcp --help`
- **Tool Listing**: `xlmcp ls`
- **Server Status**: `xlmcp status`
- **Documentation**: See `docs/IMPLEMENTATION.md` for technical details
- **GitHub Issues**: https://github.com/xlydian/aix/issues

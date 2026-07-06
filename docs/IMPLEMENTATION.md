# XLMCP Implementation Overview

## Architecture

XLMCP is an MCP (Model Context Protocol) server providing Claude Code with 17 tools for **Jupyter integration** - interacting with Jupyter notebooks and kernels over a JupyterHub / Jupyter Server backend.

### Technology Stack

- **FastMCP 2.13+** - MCP server framework
- **Jupyter Client** - Notebook and kernel interaction (REST + WebSocket)
- **Click** - CLI framework
- **Pydantic** - Data validation and configuration

## Module Structure

```
src/xlmcp/
├── cli/
│   └── __init__.py           # Click-based CLI (start/stop/status/ls/restart/kernels)
├── tools/
│   └── jupyter/
│       ├── client.py         # Jupyter API client (REST + WebSocket)
│       ├── kernel.py         # Kernel management
│       └── notebook.py       # Notebook operations
├── config.py                 # Configuration (Jupyter, MCP)
├── server.py                 # MCP server with tool registration
└── utils.py                  # Utility functions

tests/xlmcp/
└── ...                       # Jupyter client and tool tests
```

## Jupyter Client

### REST + WebSocket

The client talks to a Jupyter Server / JupyterHub instance over two channels:

- **REST API** - list notebooks, read/write notebook content, list/start/stop/restart/interrupt kernels
- **WebSocket** - live code execution against a running kernel, streaming stdout/stderr/results

Authentication uses the Jupyter API token (`JUPYTER_API_TOKEN`). All file operations are constrained to the `JUPYTER_ALLOWED_DIRS` whitelist.

### Notebook → Kernel Matching

`jupyter_connect_notebook` attaches a notebook to its running kernel using **normalised path matching**. Because the same notebook can be referenced in different forms, the client normalises before comparing:

- Absolute paths
- Relative paths (resolved against the notebook dir)
- VS Code session paths containing a `-jvsc-` segment (stripped/normalised)

Matching applies a **0 / 1 / many policy**:

- **0 matches** - no running kernel for the notebook; the caller is told to start one
- **1 match** - attach and return an `attach_url` for the kernel's WebSocket channel
- **many matches** - ambiguous; reported as an error so the caller can disambiguate

## MCP Tools

### Jupyter Tools (17)

**Notebook Discovery:**
- `jupyter_list_notebooks` - List notebooks in a directory
- `jupyter_find_notebook` - Find a notebook by name
- `jupyter_get_notebook_info` - Get metadata and cell summary

**Cell Operations:**
- `jupyter_read_cell` / `jupyter_read_all_cells` - Read content
- `jupyter_append_cell` / `jupyter_insert_cell` - Add cells
- `jupyter_update_cell` / `jupyter_delete_cell` - Modify cells

**Kernel Management:**
- `jupyter_list_kernels` - List running kernels
- `jupyter_start_kernel` / `jupyter_stop_kernel` - Start/stop
- `jupyter_restart_kernel` / `jupyter_interrupt_kernel` - Control

**Execution:**
- `jupyter_execute_code` - Execute code in a kernel
- `jupyter_connect_notebook` - Connect a notebook to its kernel (normalised matching, returns `attach_url`)
- `jupyter_execute_cell` - Execute a specific cell

## Configuration System

### Environment Variables

**Jupyter:**
- `JUPYTER_SERVER_URL` - Server URL
- `JUPYTER_API_TOKEN` - Auth token
- `JUPYTER_NOTEBOOK_DIR` - Default notebook directory
- `JUPYTER_ALLOWED_DIRS` - Security whitelist
- `JUPYTER_WS_TIMEOUT` / `JUPYTER_EXEC_TIMEOUT` - Timeouts

**MCP:**
- `MCP_TRANSPORT` - stdio or http
- `MCP_HTTP_PORT` - HTTP port if applicable
- `MCP_MAX_OUTPUT_TOKENS` - Output limit

## CLI Implementation

**Framework:** Click (decorator-based)

**Commands:**
- `xlmcp start [-f]` - Start server (background/foreground)
- `xlmcp stop` - Stop server (SIGTERM → SIGKILL)
- `xlmcp restart` - Restart server
- `xlmcp status` - Show PID, uptime, status
- `xlmcp ls` - List all 17 tools
- `xlmcp kernels` - List running Jupyter kernels

**Process Management:**
- PID detection: `pgrep -f "xlmcp.server"`
- Background launch: `subprocess.Popen(..., start_new_session=True)`
- Graceful shutdown with fallback kill

## Security

- **Path Validation**: All file operations check `JUPYTER_ALLOWED_DIRS`
- **Token Auth**: Jupyter API requires token
- **Timeout Limits**: Prevent runaway executions
- **No Remote Code**: All code execution runs in the user's own Jupyter environment

## Testing

**Test Coverage:**
- Jupyter client: REST calls, WebSocket execution
- Notebook operations: read/append/insert/update/delete cells
- Kernel management: list/start/stop/restart/interrupt
- Notebook → kernel matching: normalised paths, 0/1/many policy
- Error handling: permissions, missing files, malformed data

## Future Enhancements

- Richer output handling for rich MIME types (images, widgets)
- Session reconnection and kernel recovery
- Batch cell execution helpers
- Notebook diff / patch operations

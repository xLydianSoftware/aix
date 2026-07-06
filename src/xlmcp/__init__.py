"""
XLMCP - MCP Server for JupyterHub Integration

Provides Claude Code with tools to interact with Jupyter notebooks
running on JupyterHub or a standalone Jupyter Server.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("xlmcp")
except PackageNotFoundError:  # - not installed (e.g. running from a source checkout)
    __version__ = "0.0.0+dev"

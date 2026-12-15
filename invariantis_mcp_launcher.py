"""Launcher for the INVARIANTIS MCP server. Point your MCP client's command at this file.

Example: python -I C:\\invariantis-v1.0.0-beta.1\\invariantis_mcp_launcher.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from invariantis_mcp.server import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())

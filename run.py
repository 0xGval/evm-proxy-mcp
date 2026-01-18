#!/usr/bin/env python3
"""
Entry point for EVM Proxy MCP Server.

Usage:
    python run.py

Or via pip install:
    evm-proxy-mcp
"""

import asyncio


def main():
    """Run the MCP server."""
    from src.server import main as server_main
    asyncio.run(server_main())


if __name__ == "__main__":
    main()

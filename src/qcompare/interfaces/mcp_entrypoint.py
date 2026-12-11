"""MCP server entrypoint for qcompare."""

import asyncio

from qcompare.interfaces.mcp_server import run_server


def main():
    """Entry point for MCP server."""
    asyncio.run(run_server())


if __name__ == "__main__":
    main()

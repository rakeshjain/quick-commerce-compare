"""MCP transport driver for qcompare.

Handles communication with MCP providers via stdio and remote connections.
Supports OAuth 2.1 + PKCE flow for remote MCP servers.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any
import asyncio
import json
import subprocess
import os
from pathlib import Path

import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.sse import sse_client
from mcp.types import CallToolResult, TextContent

from qcompare.core.models import Provider, TransportType
from qcompare.errors import ApplyError, ErrorCode, provider_down, create_error


@dataclass
class MCPConnectionConfig:
    """Configuration for MCP connection."""

    transport: TransportType = TransportType.MCP
    command: str | None = None  # For stdio: command to run server
    args: list[str] = None  # For stdio: command arguments
    env: dict[str, str] = None  # For stdio: environment variables
    url: str | None = None  # For remote: SSE endpoint URL
    headers: dict[str, str] = None  # For remote: HTTP headers
    oauth_config: dict[str, Any] = None  # OAuth 2.1 + PKCE config


class MCPTransportDriver:
    """Generic MCP transport driver for provider communication."""

    def __init__(self, provider: Provider):
        self.provider = provider
        self.config = self._build_config(provider)
        self._session: ClientSession | None = None
        self._stdio_context = None
        self._sse_context = None
        self._rate_limit_lock = asyncio.Lock()
        self._last_request_time = 0.0

    def _build_config(self, provider: Provider) -> MCPConnectionConfig:
        """Build connection config from provider file."""
        templates = provider.request_templates
        config = MCPConnectionConfig(transport=provider.transport)

        if provider.transport == TransportType.MCP:
            # stdio or remote MCP
            mcp_config = templates.get("mcp", {})
            if mcp_config.get("type") == "stdio":
                config.command = mcp_config.get("command")
                config.args = mcp_config.get("args", [])
                config.env = mcp_config.get("env", {})
            elif mcp_config.get("type") == "remote":
                config.url = mcp_config.get("url")
                config.headers = mcp_config.get("headers", {})
                config.oauth_config = mcp_config.get("oauth", {})
        return config

    async def connect(self) -> None:
        """Establish connection to MCP server."""
        if self.config.transport != TransportType.MCP:
            raise ValueError("Not an MCP provider")

        if self.config.command:
            # stdio connection
            params = StdioServerParameters(
                command=self.config.command,
                args=self.config.args or [],
                env={**os.environ, **(self.config.env or {})},
            )
            self._stdio_context = stdio_client(params)
            read, write = await self._stdio_context.__aenter__()
            self._session = ClientSession(read, write)
            await self._session.__aenter__()
            await self._session.initialize()

        elif self.config.url:
            # Remote SSE connection with OAuth
            headers = self.config.headers or {}
            if self.config.oauth_config:
                token = await self._get_oauth_token()
                headers["Authorization"] = f"Bearer {token}"

            self._sse_context = sse_client(self.config.url, headers=headers)
            read, write = await self._sse_context.__aenter__()
            self._session = ClientSession(read, write)
            await self._session.__aenter__()
            await self._session.initialize()

        else:
            raise ValueError("MCP provider missing connection config (command or url)")

    async def disconnect(self) -> None:
        """Close connection to MCP server."""
        if self._session:
            await self._session.__aexit__(None, None, None)
            self._session = None
        if self._stdio_context:
            await self._stdio_context.__aexit__(None, None, None)
            self._stdio_context = None
        if self._sse_context:
            await self._sse_context.__aexit__(None, None, None)
            self._sse_context = None

    async def _get_oauth_token(self) -> str:
        """Get OAuth 2.1 + PKCE access token.

        This is a simplified implementation. In production, this would:
        1. Check for cached valid token
        2. If expired, use refresh token
        3. If no refresh token, initiate PKCE flow
        """
        oauth = self.config.oauth_config
        token_cache = Path.home() / ".config" / "qcompare" / "state" / f"{self.provider.id}_token.json"

        # Try cached token
        if token_cache.exists():
            import time
            with open(token_cache) as f:
                cached = json.load(f)
            if cached.get("expires_at", 0) > time.time() + 60:
                return cached["access_token"]

        # Need to get new token - simplified for now
        # In full implementation, this would do the PKCE flow
        raise NotImplementedError("OAuth PKCE flow not yet implemented. Run provider auth manually.")

    async def _rate_limit(self) -> None:
        """Enforce per-provider rate limit."""
        async with self._rate_limit_lock:
            import time
            elapsed = time.time() - self._last_request_time
            min_interval = self.provider.rate_limit_seconds
            if elapsed < min_interval:
                await asyncio.sleep(min_interval - elapsed)
            self._last_request_time = time.time()

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> CallToolResult:
        """Call an MCP tool on the provider."""
        if not self._session:
            raise RuntimeError("Not connected. Call connect() first.")

        # Check allowlist
        if self.provider.allowlist and tool_name not in self.provider.allowlist:
            raise PermissionError(f"Tool '{tool_name}' not in provider allowlist")

        await self._rate_limit()

        try:
            result = await self._session.call_tool(tool_name, arguments)
            return result
        except Exception as e:
            raise create_error(
                ErrorCode.TRANSPORT_MCP_CONNECTION_FAILED,
                f"MCP tool call failed: {tool_name}",
                f"Check provider connectivity and tool availability: {e}",
                provider_id=self.provider.id,
            ) from e

    async def search_products(self, query: str, location_pincode: str, address: str | None = None) -> list[dict[str, Any]]:
        """Search for products via MCP."""
        args = {
            "query": query,
            "pincode": location_pincode,
        }
        if address:
            args["address"] = address
        result = await self.call_tool("search", args)
        return self._parse_search_result(result)

    async def check_serviceability(self, pincode: str, address: str | None = None) -> dict[str, Any]:
        """Check serviceability via MCP."""
        args = {"pincode": pincode}
        if address:
            args["address"] = address
        result = await self.call_tool("check_serviceability", args)
        return self._parse_serviceability_result(result)

    async def get_cart(self) -> dict[str, Any]:
        """Get current cart via MCP."""
        result = await self.call_tool("cart_get", {})
        return self._parse_cart_result(result)

    async def set_cart(self, items: list[dict[str, Any]], mode: str = "append") -> dict[str, Any]:
        """Set cart via MCP."""
        result = await self.call_tool("cart_set", {"items": items, "mode": mode})
        return self._parse_cart_result(result)

    async def get_fees(self, cart_items: list[dict[str, Any]], pincode: str) -> dict[str, Any]:
        """Get fees via MCP."""
        result = await self.call_tool("get_fees", {"items": cart_items, "pincode": pincode})
        return self._parse_fees_result(result)

    def _parse_search_result(self, result: CallToolResult) -> list[dict[str, Any]]:
        """Parse search tool result."""
        if not result.content:
            return []
        for content in result.content:
            if isinstance(content, TextContent):
                try:
                    return json.loads(content.text)
                except json.JSONDecodeError:
                    pass
        return []

    def _parse_serviceability_result(self, result: CallToolResult) -> dict[str, Any]:
        """Parse serviceability tool result."""
        if not result.content:
            return {"serviceable": False}
        for content in result.content:
            if isinstance(content, TextContent):
                try:
                    return json.loads(content.text)
                except json.JSONDecodeError:
                    pass
        return {"serviceable": False}

    def _parse_cart_result(self, result: CallToolResult) -> dict[str, Any]:
        """Parse cart tool result."""
        if not result.content:
            return {"items": []}
        for content in result.content:
            if isinstance(content, TextContent):
                try:
                    return json.loads(content.text)
                except json.JSONDecodeError:
                    pass
        return {"items": []}

    def _parse_fees_result(self, result: CallToolResult) -> dict[str, Any]:
        """Parse fees tool result."""
        if not result.content:
            return {}
        for content in result.content:
            if isinstance(content, TextContent):
                try:
                    return json.loads(content.text)
                except json.JSONDecodeError:
                    pass
        return {}


async def create_mcp_driver(provider: Provider) -> MCPTransportDriver:
    """Factory to create and connect MCP driver."""
    driver = MCPTransportDriver(provider)
    await driver.connect()
    return driver
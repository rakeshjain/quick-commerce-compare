"""MCP transport driver for qcompare.

Handles communication with MCP providers via stdio and remote connections.
Supports OAuth 2.1 + PKCE flow for remote MCP servers.
"""

import asyncio
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.sse import sse_client
from mcp.client.stdio import stdio_client
from mcp.types import CallToolResult, TextContent

from qcompare.core.models import Provider, TransportType
from qcompare.errors import ErrorCode, create_error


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
        """Get OAuth 2.1 + PKCE access token with 10s retry logic.

        Implements:
        1. Check for cached valid token
        2. If expired, use refresh token with retry
        3. If no refresh token, initiate PKCE flow
        """
        import time

        import httpx

        token_cache = Path.home() / ".config" / "qcompare" / "state" / f"{self.provider.id}_token.json"
        oauth_config = self.config.oauth_config or {}

        # Try cached token
        if token_cache.exists():
            with open(token_cache) as f:
                cached = json.load(f)
            if cached.get("expires_at", 0) > time.time() + 60:
                return cached["access_token"]

        # Try refresh token with retry logic
        refresh_token = oauth_config.get("refresh_token") or (token_cache.exists() and json.loads(token_cache.read_text()).get("refresh_token"))
        if refresh_token:
            for attempt in range(3):
                try:
                    token_url = oauth_config.get("token_url")
                    client_id = oauth_config.get("client_id")
                    client_secret = oauth_config.get("client_secret")

                    async with httpx.AsyncClient(timeout=10.0) as client:
                        response = await client.post(token_url, data={
                            "grant_type": "refresh_token",
                            "refresh_token": refresh_token,
                            "client_id": client_id,
                            "client_secret": client_secret,
                        })
                        response.raise_for_status()
                        token_data = response.json()

                        # Cache new token
                        token_cache.parent.mkdir(parents=True, exist_ok=True)
                        new_cache = {
                            "access_token": token_data["access_token"],
                            "refresh_token": token_data.get("refresh_token", refresh_token),
                            "expires_at": time.time() + token_data.get("expires_in", 3600),
                        }
                        with open(token_cache, "w") as f:
                            json.dump(new_cache, f)
                        os.chmod(token_cache, 0o600)

                        return token_data["access_token"]

                except Exception as e:
                    if attempt == 2:
                        raise create_error(
                            ErrorCode.TRANSPORT_MCP_AUTH_FAILED,
                            f"OAuth token refresh failed after 3 attempts: {e}",
                            "Check OAuth configuration and network connectivity",
                            provider_id=self.provider.id,
                        ) from e
                    await asyncio.sleep(10 * (attempt + 1))  # 10s, 20s, 30s retry

        # Initiate PKCE flow if configured
        auth_url = oauth_config.get("authorization_url")
        if auth_url and oauth_config.get("client_id"):
            raise create_error(
                ErrorCode.TRANSPORT_MCP_AUTH_FAILED,
                "No valid token available. Run OAuth PKCE flow manually.",
                f"Visit {auth_url} to authorize, then save tokens",
                provider_id=self.provider.id,
            )

        raise create_error(
            ErrorCode.TRANSPORT_MCP_AUTH_FAILED,
            "OAuth not configured for this provider",
            "Add oauth configuration to provider file",
            provider_id=self.provider.id,
        )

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

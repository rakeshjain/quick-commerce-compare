"""HTTP transport driver for qcompare.

Generic HTTP/REST client for providers with HTTP APIs.
"""

import asyncio
from dataclasses import dataclass
from typing import Any

import httpx
from jsonpath_ng import parse as jsonpath_parse

from qcompare.core.models import Provider
from qcompare.errors import ErrorCode, create_error, provider_down, QCompareError


@dataclass
class HTTPRequestTemplate:
    """HTTP request template with variable substitution."""

    method: str = "GET"
    url: str = ""
    headers: dict[str, str] = None
    params: dict[str, str] = None
    json_body: dict[str, Any] = None
    jsonpath: str | None = None  # JSONPath to extract from response


class HTTPTransportDriver:
    """Generic HTTP transport driver for provider communication."""

    def __init__(self, provider: Provider):
        self.provider = provider
        self.templates = self._build_templates(provider)
        self.client: httpx.AsyncClient | None = None
        self._rate_limit_lock = asyncio.Lock()
        self._last_request_time = 0.0

    def _build_templates(self, provider: Provider) -> dict[str, HTTPRequestTemplate]:
        """Build HTTP request templates from provider config."""
        templates = {}
        for name, tmpl in provider.request_templates.items():
            if isinstance(tmpl, dict):
                templates[name] = HTTPRequestTemplate(
                    method=tmpl.get("method", "GET"),
                    url=tmpl.get("url", ""),
                    headers=tmpl.get("headers", {}),
                    params=tmpl.get("params", {}),
                    json_body=tmpl.get("json_body"),
                    jsonpath=tmpl.get("jsonpath"),
                )
            elif isinstance(tmpl, str):
                # Simple string template - assume it's a URL
                templates[name] = HTTPRequestTemplate(url=tmpl)
        return templates

    async def __aenter__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()
            self.client = None

    async def _rate_limit(self) -> None:
        """Enforce per-provider rate limit."""
        async with self._rate_limit_lock:
            import time
            elapsed = time.time() - self._last_request_time
            min_interval = self.provider.rate_limit_seconds
            if elapsed < min_interval:
                await asyncio.sleep(min_interval - elapsed)
            self._last_request_time = time.time()

    def _substitute(self, template: str, variables: dict[str, Any]) -> str:
        """Substitute variables in template string."""
        result = template
        for key, value in variables.items():
            placeholder = f"{{{{{key}}}}}"
            result = result.replace(placeholder, str(value))
        return result

    def _substitute_dict(self, d: dict[str, Any], variables: dict[str, Any]) -> dict[str, Any]:
        """Recursively substitute variables in dictionary."""
        result = {}
        for key, value in d.items():
            if isinstance(value, str):
                result[key] = self._substitute(value, variables)
            elif isinstance(value, dict):
                result[key] = self._substitute_dict(value, variables)
            elif isinstance(value, list):
                result[key] = [
                    self._substitute(item, variables) if isinstance(item, str) else item
                    for item in value
                ]
            else:
                result[key] = value
        return result

    async def _request(
        self,
        template_name: str,
        variables: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute HTTP request from template."""
        if not self.client:
            raise RuntimeError("HTTP client not initialized. Use async context manager.")

        template = self.templates.get(template_name)
        if not template:
            raise ValueError(f"Template '{template_name}' not found in provider config")

        # Check allowlist for HTTP transport
        if self.provider.allowlist and template_name not in self.provider.allowlist:
            raise PermissionError(f"Endpoint '{template_name}' not in provider allowlist")

        await self._rate_limit()

        # Substitute variables
        url = self._substitute(template.url, variables)
        headers = self._substitute_dict(template.headers or {}, variables)
        params = self._substitute_dict(template.params or {}, variables)
        json_body = self._substitute_dict(template.json_body or {}, variables)

        try:
            response = await self.client.request(
                method=template.method,
                url=url,
                headers=headers,
                params=params,
                json=json_body,
            )
            response.raise_for_status()
            data = response.json()

            # Extract using JSONPath if specified
            if template.jsonpath:
                jsonpath_expr = jsonpath_parse(template.jsonpath)
                matches = [match.value for match in jsonpath_expr.find(data)]
                if matches:
                    return matches[0] if len(matches) == 1 else matches
                return {}

            return data

        except httpx.HTTPStatusError as e:
            raise create_error(
                ErrorCode.TRANSPORT_HTTP_ERROR,
                f"HTTP error from provider '{self.provider.id}': {e.response.status_code}",
                f"Check provider API status and request format: {e}",
                provider_id=self.provider.id,
            ) from e
        except httpx.RequestError as e:
            raise QCompareError(provider_down(self.provider.id)) from e

    async def search_products(self, query: str, pincode: str, address: str | None = None) -> list[dict[str, Any]]:
        """Search for products via HTTP."""
        variables = {
            "query": query,
            "pincode": pincode,
            "item.name": query,
            "location.pincode": pincode,
        }
        if address:
            variables["location.address"] = address
        result = await self._request("search", variables)
        if isinstance(result, list):
            return result
        return [result] if result else []

    async def check_serviceability(self, pincode: str, address: str | None = None) -> dict[str, Any]:
        """Check serviceability via HTTP."""
        variables = {"pincode": pincode, "location.pincode": pincode}
        if address:
            variables["location.address"] = address
        result = await self._request("serviceability", variables)
        return result if isinstance(result, dict) else {"serviceable": bool(result)}

    async def get_cart(self) -> dict[str, Any]:
        """Get current cart via HTTP."""
        variables = {}
        result = await self._request("cart_get", variables)
        return result if isinstance(result, dict) else {"items": result if isinstance(result, list) else []}

    async def set_cart(self, items: list[dict[str, Any]], mode: str = "append") -> dict[str, Any]:
        """Set cart via HTTP."""
        variables = {"items": items, "mode": mode}
        result = await self._request("cart_set", variables)
        return result if isinstance(result, dict) else {"items": result if isinstance(result, list) else []}

    async def get_fees(self, cart_items: list[dict[str, Any]], pincode: str) -> dict[str, Any]:
        """Get fees via HTTP."""
        variables = {"items": cart_items, "pincode": pincode, "location.pincode": pincode}
        result = await self._request("fees", variables)
        return result if isinstance(result, dict) else {}


async def create_http_driver(provider: Provider) -> HTTPTransportDriver:
    """Factory to create HTTP driver."""
    return HTTPTransportDriver(provider)

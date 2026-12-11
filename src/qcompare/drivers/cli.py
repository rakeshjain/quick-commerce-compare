"""CLI transport driver for qcompare.

Executes provider commands via subprocess for CLI-based providers.
"""

from dataclasses import dataclass
from typing import Any
import asyncio
import json
import shlex
import subprocess

from qcompare.core.models import Provider, TransportType
from qcompare.errors import ApplyError, ErrorCode, create_error, provider_down


@dataclass
class CLITemplate:
    """CLI command template with variable substitution."""

    command: str  # Command template with {{variables}}
    timeout: int = 30
    env: dict[str, str] = None
    parse_json: bool = True  # Whether to parse stdout as JSON


class CLITransportDriver:
    """Generic CLI transport driver for provider communication."""

    def __init__(self, provider: Provider):
        self.provider = provider
        self.templates = self._build_templates(provider)
        self._rate_limit_lock = asyncio.Lock()
        self._last_request_time = 0.0

    def _build_templates(self, provider: Provider) -> dict[str, CLITemplate]:
        """Build CLI templates from provider config."""
        templates = {}
        for name, tmpl in provider.request_templates.items():
            if isinstance(tmpl, dict):
                templates[name] = CLITemplate(
                    command=tmpl.get("command", ""),
                    timeout=tmpl.get("timeout", 30),
                    env=tmpl.get("env", {}),
                    parse_json=tmpl.get("parse_json", True),
                )
            elif isinstance(tmpl, str):
                templates[name] = CLITemplate(command=tmpl)
        return templates

    def _substitute(self, template: str, variables: dict[str, Any]) -> str:
        """Substitute variables in template string."""
        result = template
        for key, value in variables.items():
            placeholder = f"{{{{{key}}}}}"
            result = result.replace(placeholder, str(value))
        return result

    async def _rate_limit(self) -> None:
        """Enforce per-provider rate limit."""
        async with self._rate_limit_lock:
            import time
            elapsed = time.time() - self._last_request_time
            min_interval = self.provider.rate_limit_seconds
            if elapsed < min_interval:
                await asyncio.sleep(min_interval - elapsed)
            self._last_request_time = time.time()

    async def _execute(self, template_name: str, variables: dict[str, Any]) -> dict[str, Any]:
        """Execute CLI command from template."""
        template = self.templates.get(template_name)
        if not template:
            raise ValueError(f"Template '{template_name}' not found in provider config")

        # Check allowlist for CLI transport
        if self.provider.allowlist and template_name not in self.provider.allowlist:
            raise PermissionError(f"Command '{template_name}' not in provider allowlist")

        await self._rate_limit()

        command = self._substitute(template.command, variables)
        env = {**os.environ, **(template.env or {})}

        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=template.timeout,
            )

            if process.returncode != 0:
                raise create_error(
                    ErrorCode.TRANSPORT_CLI_ERROR,
                    f"CLI command failed with exit code {process.returncode}: {command}",
                    f"Check provider CLI availability and parameters. stderr: {stderr.decode()}",
                    provider_id=self.provider.id,
                )

            output = stdout.decode().strip()
            if template.parse_json and output:
                try:
                    return json.loads(output)
                except json.JSONDecodeError:
                    return {"raw_output": output}
            return {"raw_output": output}

        except asyncio.TimeoutError:
            raise create_error(
                ErrorCode.TRANSPORT_CLI_ERROR,
                f"CLI command timed out after {template.timeout}s: {command}",
                "Increase timeout or check provider CLI responsiveness",
                provider_id=self.provider.id,
            )
        except Exception as e:
            if isinstance(e, ApplyError):
                raise
            raise create_error(
                ErrorCode.TRANSPORT_CLI_ERROR,
                f"CLI execution failed: {command}",
                f"Check provider CLI installation and permissions: {e}",
                provider_id=self.provider.id,
            ) from e

    async def search_products(self, query: str, pincode: str, address: str | None = None) -> list[dict[str, Any]]:
        """Search for products via CLI."""
        variables = {
            "query": query,
            "pincode": pincode,
            "item.name": query,
            "location.pincode": pincode,
        }
        if address:
            variables["location.address"] = address
        result = await self._execute("search", variables)
        if isinstance(result, list):
            return result
        return [result] if result else []

    async def check_serviceability(self, pincode: str, address: str | None = None) -> dict[str, Any]:
        """Check serviceability via CLI."""
        variables = {"pincode": pincode, "location.pincode": pincode}
        if address:
            variables["location.address"] = address
        result = await self._execute("serviceability", variables)
        return result if isinstance(result, dict) else {"serviceable": bool(result)}

    async def get_cart(self) -> dict[str, Any]:
        """Get current cart via CLI."""
        result = await self._execute("cart_get", {})
        return result if isinstance(result, dict) else {"items": result if isinstance(result, list) else []}

    async def set_cart(self, items: list[dict[str, Any]], mode: str = "append") -> dict[str, Any]:
        """Set cart via CLI."""
        variables = {"items": json.dumps(items), "mode": mode}
        result = await self._execute("cart_set", variables)
        return result if isinstance(result, dict) else {"items": result if isinstance(result, list) else []}

    async def get_fees(self, cart_items: list[dict[str, Any]], pincode: str) -> dict[str, Any]:
        """Get fees via CLI."""
        variables = {"items": json.dumps(cart_items), "pincode": pincode, "location.pincode": pincode}
        result = await self._execute("fees", variables)
        return result if isinstance(result, dict) else {}


async def create_cli_driver(provider: Provider) -> CLITransportDriver:
    """Factory to create CLI driver."""
    return CLITransportDriver(provider)


import os  # Moved to top in actual file
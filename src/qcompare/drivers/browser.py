"""Browser transport driver for qcompare.

Uses Playwright with persistent profiles for providers requiring browser automation.
"""

import asyncio
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from qcompare.core.models import Provider
from qcompare.errors import ErrorCode, create_error


@dataclass
class BrowserAction:
    """Browser automation action."""

    action: str  # "goto", "click", "fill", "wait", "evaluate", "screenshot"
    selector: str | None = None
    url: str | None = None
    value: str | None = None
    script: str | None = None
    wait_for: str | None = None  # Selector to wait for
    timeout: int = 30000


class BrowserTransportDriver:
    """Browser automation transport driver using Playwright."""

    def __init__(self, provider: Provider):
        self.provider = provider
        self.profile_dir = self._get_profile_dir()
        self.browser: Browser | None = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None
        self.actions = self._load_actions(provider)
        self._rate_limit_lock = asyncio.Lock()
        self._last_request_time = 0.0

    def _get_profile_dir(self) -> Path:
        """Get persistent profile directory for this provider."""
        base = Path.home() / ".config" / "qcompare" / "browser_profiles"
        base.mkdir(parents=True, exist_ok=True)
        return base / self.provider.id

    def _load_actions(self, provider: Provider) -> dict[str, list[BrowserAction]]:
        """Load browser actions from provider config."""
        actions = {}
        templates = provider.request_templates

        for name, tmpl in templates.items():
            if isinstance(tmpl, dict) and tmpl.get("type") == "browser":
                action_list = []
                for action_data in tmpl.get("actions", []):
                    action_list.append(BrowserAction(**action_data))
                actions[name] = action_list
        return actions

    async def __aenter__(self):
        self.playwright = await async_playwright().start()

        # Determine headless mode: provider config > env var > default True
        headless = True  # Default to headless for production
        if self.provider.request_templates.get("browser", {}).get("headless") is not None:
            headless = self.provider.request_templates["browser"]["headless"]
        else:
            import os
            headless = os.environ.get("QCOMPARE_BROWSER_HEADLESS", "true").lower() != "false"

        self.browser = await self.playwright.chromium.launch_persistent_context(
            user_data_dir=str(self.profile_dir),
            headless=headless,
            args=["--disable-blink-features=AutomationControlled"],
        )
        self.context = self.browser
        self.page = await self.context.new_page()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.context:
            await self.context.close()
        if self.playwright:
            await self.playwright.stop()
        self.browser = None
        self.context = None
        self.page = None

    async def _rate_limit(self) -> None:
        """Enforce per-provider rate limit."""
        async with self._rate_limit_lock:
            import time
            elapsed = time.time() - self._last_request_time
            min_interval = self.provider.rate_limit_seconds
            if elapsed < min_interval:
                await asyncio.sleep(min_interval - elapsed)
            self._last_request_time = time.time()

    async def _execute_actions(self, action_name: str, variables: dict[str, Any]) -> Any:
        """Execute a sequence of browser actions."""
        actions = self.actions.get(action_name)
        if not actions:
            raise ValueError(f"Action '{action_name}' not defined for provider")

        # Check allowlist for browser transport
        if self.provider.allowlist and action_name not in self.provider.allowlist:
            raise PermissionError(f"Action '{action_name}' not in provider allowlist")

        await self._rate_limit()

        for action in actions:
            await self._execute_single_action(action, variables)

        # After actions, extract data if needed
        if action_name == "search":
            return await self._extract_search_results(variables)
        elif action_name == "cart_get":
            return await self._extract_cart()
        elif action_name == "fees":
            return await self._extract_fees(variables)

        return {}

    async def _execute_single_action(self, action: BrowserAction, variables: dict[str, Any]) -> None:
        """Execute a single browser action."""
        if not self.page:
            raise RuntimeError("Browser not initialized")

        # Substitute variables in action
        selector = self._substitute(action.selector, variables) if action.selector else None
        url = self._substitute(action.url, variables) if action.url else None
        value = self._substitute(action.value, variables) if action.value else None
        script = self._substitute(action.script, variables) if action.script else None

        try:
            if action.action == "goto":
                await self.page.goto(url, wait_until="networkidle", timeout=action.timeout)
            elif action.action == "click":
                await self.page.click(selector, timeout=action.timeout)
            elif action.action == "fill":
                await self.page.fill(selector, value, timeout=action.timeout)
            elif action.action == "wait":
                if action.wait_for:
                    await self.page.wait_for_selector(action.wait_for, timeout=action.timeout)
                else:
                    await self.page.wait_for_timeout(action.timeout)
            elif action.action == "evaluate":
                return await self.page.evaluate(script)
            elif action.action == "screenshot":
                await self.page.screenshot(path=value)
            else:
                raise ValueError(f"Unknown action: {action.action}")

            # Wait for network idle after interactions
            if action.action in ("click", "fill", "goto"):
                await self.page.wait_for_load_state("networkidle", timeout=5000)

        except Exception as e:
            raise create_error(
                ErrorCode.TRANSPORT_BROWSER_ERROR,
                f"Browser action failed: {action.action} on {selector or url}",
                f"Check provider site structure and selectors: {e}",
                provider_id=self.provider.id,
            ) from e

    def _substitute(self, template: str, variables: dict[str, Any]) -> str:
        """Substitute variables in template string."""
        result = template
        for key, value in variables.items():
            placeholder = f"{{{{{key}}}}}"
            result = result.replace(placeholder, str(value))
        return result

    async def _extract_search_results(self, variables: dict[str, Any]) -> list[dict[str, Any]]:
        """Extract search results from page."""
        if not self.page:
            return []

        # Default extraction - provider should define custom extraction
        try:
            results = await self.page.evaluate("""
                () => {
                    const items = document.querySelectorAll('[data-testid="product"], .product-item, .item');
                    return Array.from(items).map(item => ({
                        id: item.dataset.id || item.id || '',
                        name: item.querySelector('[data-testid="name"], .name, h3')?.innerText || '',
                        price: item.querySelector('[data-testid="price"], .price')?.innerText || '',
                        brand: item.querySelector('[data-testid="brand"], .brand')?.innerText || '',
                        size: item.querySelector('[data-testid="size"], .size')?.innerText || '',
                    }));
                }
            """)
            return results
        except Exception:
            return []

    async def _extract_cart(self) -> dict[str, Any]:
        """Extract cart contents from page."""
        if not self.page:
            return {"items": []}

        try:
            cart = await self.page.evaluate("""
                () => {
                    const items = document.querySelectorAll('[data-testid="cart-item"], .cart-item');
                    return {
                        items: Array.from(items).map(item => ({
                            id: item.dataset.id || '',
                            name: item.querySelector('[data-testid="name"], .name')?.innerText || '',
                            quantity: parseInt(item.querySelector('[data-testid="qty"], .qty, input')?.value || '1'),
                            price: item.querySelector('[data-testid="price"], .price')?.innerText || '',
                        }))
                    };
                }
            """)
            return cart
        except Exception:
            return {"items": []}

    async def _extract_fees(self, variables: dict[str, Any]) -> dict[str, Any]:
        """Extract fees from page."""
        if not self.page:
            return {}

        try:
            fees = await self.page.evaluate("""
                () => {
                    return {
                        delivery: document.querySelector('[data-testid="delivery-fee"], .delivery-fee')?.innerText || '',
                        handling: document.querySelector('[data-testid="handling-fee"], .handling-fee')?.innerText || '',
                        total: document.querySelector('[data-testid="total"], .total')?.innerText || '',
                    };
                }
            """)
            return fees
        except Exception:
            return {}

    async def search_products(self, query: str, pincode: str, address: str | None = None) -> list[dict[str, Any]]:
        """Search for products via browser automation."""
        variables = {
            "query": query,
            "pincode": pincode,
            "item.name": query,
            "location.pincode": pincode,
        }
        if address:
            variables["location.address"] = address
        return await self._execute_actions("search", variables)

    async def check_serviceability(self, pincode: str, address: str | None = None) -> dict[str, Any]:
        """Check serviceability via browser."""
        variables = {"pincode": pincode, "location.pincode": pincode}
        if address:
            variables["location.address"] = address
        await self._execute_actions("serviceability", variables)
        return {"serviceable": True}  # Simplified

    async def get_cart(self) -> dict[str, Any]:
        """Get current cart via browser."""
        return await self._execute_actions("cart_get", {})

    async def set_cart(self, items: list[dict[str, Any]], mode: str = "append") -> dict[str, Any]:
        """Set cart via browser automation."""
        variables = {"items": json.dumps(items), "mode": mode}
        return await self._execute_actions("cart_set", variables)

    async def get_fees(self, cart_items: list[dict[str, Any]], pincode: str) -> dict[str, Any]:
        """Get fees via browser."""
        variables = {"items": json.dumps(cart_items), "pincode": pincode}
        return await self._execute_actions("fees", variables)


async def create_browser_driver(provider: Provider) -> BrowserTransportDriver:
    """Factory to create browser driver."""
    return BrowserTransportDriver(provider)

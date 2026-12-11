"""Test HTTP driver that returns recorded fixtures instead of making live requests."""

import json
from pathlib import Path
from typing import Any

from jsonpath_ng import parse as jsonpath_parse

from qcompare.core.models import Provider
from qcompare.drivers.http import HTTPTransportDriver


class TestHTTPTransportDriver(HTTPTransportDriver):
    """HTTP driver that uses recorded fixtures for testing."""

    def __init__(self, provider: Provider, fixture_dir: Path | None = None):
        self.provider = provider
        self.templates = self._build_templates(provider)
        self.client = None
        self.fixture_dir = fixture_dir or Path(__file__).parent / "recorded"

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    async def _request(
        self,
        template_name: str,
        variables: dict[str, Any],
    ) -> dict[str, Any]:
        """Return recorded fixture instead of making HTTP request."""
        fixture_file = self.fixture_dir / f"fake-{template_name}.json"

        if fixture_file.exists():
            with open(fixture_file) as f:
                data = json.load(f)

            # Apply JSONPath extraction like the real driver would
            template = self.templates.get(template_name)
            if template and template.jsonpath:
                jsonpath_expr = jsonpath_parse(template.jsonpath)
                matches = [match.value for match in jsonpath_expr.find(data)]
                if matches:
                    return matches[0] if len(matches) == 1 else matches
                return {}

            return data

        # Return empty for missing fixtures
        if template_name == "search":
            return []
        return {}


async def create_test_http_driver(provider: Provider) -> TestHTTPTransportDriver:
    """Factory to create test HTTP driver with fixtures."""
    return TestHTTPTransportDriver(provider)

"""Unit tests for provider scaffold command in qcompare."""

import tempfile
from pathlib import Path

import pytest

from qcompare.core.models import TransportType
from qcompare.registry.templates import (
    BASE_TEMPLATE,
    BROWSER_TEMPLATE,
    CLI_TEMPLATE,
    HTTP_TEMPLATE,
    MCP_TEMPLATE,
    SEARCH_ONLY_TEMPLATE,
    TEMPLATE_MAP,
    get_template,
    render_template,
)
from qcompare.registry.validation import validate_provider_file


class TestTemplateRendering:
    """Tests for template rendering."""

    def test_get_template_http(self):
        """Get HTTP template."""
        template = get_template("http")
        assert template == HTTP_TEMPLATE

    def test_get_template_mcp(self):
        """Get MCP template."""
        template = get_template("mcp")
        assert template == MCP_TEMPLATE

    def test_get_template_browser(self):
        """Get Browser template."""
        template = get_template("browser")
        assert template == BROWSER_TEMPLATE

    def test_get_template_cli(self):
        """Get CLI template."""
        template = get_template("cli")
        assert template == CLI_TEMPLATE

    def test_get_template_search_only(self):
        """Get search-only template."""
        template = get_template("search-only")
        assert template == SEARCH_ONLY_TEMPLATE

    def test_get_template_unknown_fallback(self):
        """Unknown transport falls back to base template."""
        template = get_template("unknown")
        assert template == BASE_TEMPLATE

    def test_render_template_http(self):
        """Render HTTP template with provider values."""
        result = render_template("http", "my-provider", "My Provider")

        assert "id: \"my-provider\"" in result
        assert "display_name: \"My Provider\"" in result
        assert "transport: http" in result
        assert "capabilities:" in result
        assert "search" in result
        assert "serviceability" in result

    def test_render_template_mcp(self):
        """Render MCP template."""
        result = render_template("mcp", "test-provider", "Test Provider")

        assert "id: \"test-provider\"" in result
        assert "display_name: \"Test Provider\"" in result
        assert "transport: mcp" in result

    def test_render_template_browser(self):
        """Render Browser template."""
        result = render_template("browser", "browser-provider", "Browser Provider")

        assert "id: \"browser-provider\"" in result
        assert "transport: browser" in result
        assert "type: browser" in result
        assert "actions:" in result

    def test_render_template_cli(self):
        """Render CLI template."""
        result = render_template("cli", "cli-provider", "CLI Provider")

        assert "id: \"cli-provider\"" in result
        assert "transport: cli" in result
        assert "command:" in result
        assert "parse_json:" in result

    def test_render_template_search_only(self):
        """Render search-only template."""
        result = render_template("search-only", "search-provider", "Search Provider")

        assert "id: \"search-provider\"" in result
        assert "capabilities:" in result
        assert "search" in result
        assert "serviceability" in result
        assert "cart_get" not in result or "# No cart" in result

    def test_render_template_all_required_fields(self):
        """All required fields present in rendered template."""
        for transport in ["http", "mcp", "browser", "cli", "search-only"]:
            result = render_template(transport, "test", "Test")

            assert "id: \"test\"" in result
            assert "display_name: \"Test\"" in result
            assert f"transport: {transport}" in result or (transport == "search-only" and "transport: http" in result)
            assert "capabilities:" in result
            assert "rate_limit_seconds:" in result
            assert "serves_pincodes:" in result
            assert "currency:" in result
            assert "max_file_size:" in result
            assert "request_templates:" in result
            assert "response_mappings:" in result


class TestTemplateContent:
    """Tests for template content completeness."""

    def test_http_template_has_all_capabilities(self):
        """HTTP template includes all 5 capabilities."""
        template = HTTP_TEMPLATE

        # Capabilities section
        assert "search" in template
        assert "serviceability" in template
        assert "cart_get" in template
        assert "cart_set" in template
        assert "fees" in template

        # Request templates for each capability
        assert "search:" in template
        assert "serviceability:" in template
        assert "cart_get:" in template
        assert "cart_set:" in template
        assert "fees:" in template

    def test_mcp_template_has_oauth_support(self):
        """MCP template includes OAuth configuration."""
        template = MCP_TEMPLATE

        assert "oauth:" in template
        assert "client_id" in template
        assert "client_secret" in template
        assert "authorization_url" in template
        assert "token_url" in template

    def test_browser_template_has_playwright_actions(self):
        """Browser template includes Playwright actions."""
        template = BROWSER_TEMPLATE

        assert "type: browser" in template
        assert "actions:" in template
        assert "action: goto" in template
        assert "action: evaluate" in template
        assert "wait_for:" in template

    def test_cli_template_has_commands(self):
        """CLI template includes command templates."""
        template = CLI_TEMPLATE

        assert "command:" in template
        assert "timeout:" in template
        assert "parse_json:" in template

    def test_search_only_template_no_cart(self):
        """Search-only template lacks cart configuration."""
        template = SEARCH_ONLY_TEMPLATE

        assert "search" in template
        assert "serviceability" in template
        # Should NOT have cart operations
        assert "cart_get" not in template or "# No cart" in template
        assert "cart_set" not in template or "# No cart" in template
        assert "fees" not in template or "# No fee" in template

    def test_all_templates_have_response_mappings(self):
        """All templates include response mappings."""
        for _transport, template in TEMPLATE_MAP.items():
            assert "response_mappings:" in template
            assert "product_id:" in template
            assert "product_name:" in template
            assert "price:" in template
            assert "size:" in template
            assert "availability:" in template

    def test_all_templates_have_fee_section(self):
        """All templates include fee configuration section."""
        for transport, template in TEMPLATE_MAP.items():
            if transport == "search-only":
                # Search-only template may not have fees
                continue
            assert "fees:" in template
            assert "delivery:" in template
            assert "handling:" in template
            assert "small_cart_fee:" in template
            assert "free_delivery_threshold:" in template
            assert "minimum_order_value:" in template

    def test_all_templates_have_cart_config(self):
        """All templates include cart configuration."""
        for transport, template in TEMPLATE_MAP.items():
            if transport == "search-only":
                continue
            assert "cart:" in template
            assert "mode:" in template


class TestScaffoldValidation:
    """Tests for scaffold output validation."""

    def test_scaffold_output_validates_http(self):
        """Scaffolded HTTP provider passes validation."""
        content = render_template("http", "test-provider", "Test Provider")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(content)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is True
            assert result.provider is not None
            assert result.provider.id == "test-provider"
            assert result.provider.display_name == "Test Provider"
            assert result.provider.transport == TransportType.HTTP
        finally:
            temp_path.unlink()

    def test_scaffold_output_validates_mcp(self):
        """Scaffolded MCP provider passes validation."""
        content = render_template("mcp", "mcp-provider", "MCP Provider")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(content)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is True
            assert result.provider.transport == TransportType.MCP
        finally:
            temp_path.unlink()

    def test_scaffold_output_validates_browser(self):
        """Scaffolded Browser provider passes validation."""
        content = render_template("browser", "browser-provider", "Browser Provider")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(content)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is True
            assert result.provider.transport == TransportType.BROWSER
        finally:
            temp_path.unlink()

    def test_scaffold_output_validates_cli(self):
        """Scaffolded CLI provider passes validation."""
        content = render_template("cli", "cli-provider", "CLI Provider")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(content)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is True
            assert result.provider.transport == TransportType.CLI
        finally:
            temp_path.unlink()

    def test_scaffold_output_validates_search_only(self):
        """Scaffolded search-only provider passes validation."""
        content = render_template("search-only", "search-provider", "Search Provider")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(content)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is True
            assert result.provider.transport == TransportType.HTTP  # search-only uses http
            # Should have search and serviceability capabilities
            from qcompare.core.models import Capability
            assert Capability.SEARCH in result.provider.capabilities
            assert Capability.SERVICEABILITY in result.provider.capabilities
            # Should NOT have cart capabilities
            assert Capability.CART_GET not in result.provider.capabilities
            assert Capability.CART_SET not in result.provider.capabilities
        finally:
            temp_path.unlink()

    def test_scaffold_output_invalid_id_rejected(self):
        """Invalid provider ID format should be rejected by CLI (not template)."""
        # Template rendering doesn't validate ID format
        # But validation will catch it
        content = render_template("http", "Invalid_ID", "Test")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(content)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            # Pydantic pattern validation should reject
            assert result.valid is False
            assert len(result.errors) > 0
        finally:
            temp_path.unlink()

    def test_scaffold_output_invalid_transport_fallback(self):
        """Unknown transport falls back to base template."""
        content = render_template("unknown", "test", "Test")

        assert "transport: unknown" in content  # Falls back to base with original transport
        assert "capabilities:" in content

    def test_scaffold_output_has_secrets_placeholder(self):
        """Templates include secrets placeholder examples."""
        for transport in ["http", "mcp", "browser", "cli"]:
            content = render_template(transport, "test", "Test")
            if transport in ["http", "mcp"]:
                assert "{{secrets." in content


class TestCLIIntegration:
    """Tests for CLI scaffold command integration."""

    @pytest.mark.asyncio
    async def test_cli_scaffold_command_http(self):
        """CLI scaffold command works for HTTP."""
        from typer.testing import CliRunner

        from qcompare.interfaces.cli import app

        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "test-provider.yaml"
            result = runner.invoke(app, [
                "providers", "scaffold",
                "test-provider", "Test Provider",
                "--transport", "http",
                "--output", str(output_path)
            ])

            assert result.exit_code == 0
            assert output_path.exists()

            content = output_path.read_text()
            assert "id: \"test-provider\"" in content
            assert "transport: http" in content

    @pytest.mark.asyncio
    async def test_cli_scaffold_command_invalid_transport(self):
        """CLI scaffold rejects invalid transport."""
        from typer.testing import CliRunner

        from qcompare.interfaces.cli import app

        runner = CliRunner()
        result = runner.invoke(app, [
            "providers", "scaffold",
            "test", "Test",
            "--transport", "invalid"
        ])

        assert result.exit_code != 0
        assert "Invalid transport" in result.output

    @pytest.mark.asyncio
    async def test_cli_scaffold_command_invalid_id(self):
        """CLI scaffold rejects invalid provider ID."""
        from typer.testing import CliRunner

        from qcompare.interfaces.cli import app

        runner = CliRunner()
        result = runner.invoke(app, [
            "providers", "scaffold",
            "Invalid_ID", "Test",
            "--transport", "http"
        ])

        assert result.exit_code != 0
        assert "Provider ID must be lowercase" in result.output

    @pytest.mark.asyncio
    async def test_cli_scaffold_command_json_output(self):
        """CLI scaffold supports JSON output."""
        import json

        from typer.testing import CliRunner

        from qcompare.interfaces.cli import app

        runner = CliRunner()
        result = runner.invoke(app, [
            "providers", "scaffold",
            "test-provider", "Test Provider",
            "--transport", "http",
            "--json"
        ])

        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "template" in data
        assert "id: \"test-provider\"" in data["template"]


class TestAuthoringGuideExists:
    """Test that authoring guide documentation exists."""

    def test_provider_authoring_guide_exists(self):
        """provider-authoring.md exists and has content."""
        guide_path = Path("docs/provider-authoring.md")
        assert guide_path.exists()

        content = guide_path.read_text()
        assert len(content) > 1000  # Substantial guide

        # Check key sections
        assert "Quick Start" in content
        assert "Provider File Structure" in content
        assert "Transport Types" in content
        assert "HTTP Transport" in content
        assert "MCP Transport" in content
        assert "Browser Transport" in content
        assert "CLI Transport" in content
        assert "Search-Only Providers" in content
        assert "Capabilities" in content
        assert "Secrets Management" in content
        assert "Response Mappings" in content
        assert "Cart Configuration" in content
        assert "Fee Configuration" in content
        assert "File Placement" in content
        assert "Validation" in content
        assert "Testing" in content
        assert "Best Practices" in content
        assert "Example" in content
        assert "Troubleshooting" in content

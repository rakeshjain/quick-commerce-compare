"""Provider file loader for qcompare.

Loads provider files from bundled (repo) and user config directories.
Resolves conflicts: user directory takes precedence over bundled.
"""

from pathlib import Path

from qcompare.core.models import Provider
from qcompare.registry.schema import ProviderFile
from qcompare.registry.validation import validate_and_load_provider, validate_provider_files


def _get_bundled_dir() -> Path:
    """Get bundled providers directory, works both in development and installed."""
    # In development: src/qcompare/registry/loader.py -> repo_root/providers
    dev_path = Path(__file__).parent.parent.parent / "providers"
    if dev_path.exists():
        return dev_path
    # In installed package: try to find providers in site-packages
    import qcompare
    pkg_path = Path(qcompare.__file__).parent
    installed_path = pkg_path.parent.parent / "providers"
    if installed_path.exists():
        return installed_path
    return dev_path  # Return dev path as fallback


DEFAULT_BUNDLED_DIR = _get_bundled_dir()
DEFAULT_USER_DIR = Path.home() / ".config" / "qcompare" / "providers"


class ProviderLoader:
    """Loads and manages provider configurations."""

    def __init__(
        self,
        bundled_dir: Path | None = None,
        user_dir: Path | None = None,
    ):
        self.bundled_dir = bundled_dir or DEFAULT_BUNDLED_DIR
        self.user_dir = user_dir or DEFAULT_USER_DIR

    def load_all(self) -> dict[str, Provider]:
        """Load all valid providers from both directories.

        Returns dict of provider_id -> Provider model.
        User directory takes precedence over bundled for duplicate IDs.
        """
        provider_files, errors = validate_provider_files(self.bundled_dir, self.user_dir)

        # Convert to internal Provider models
        providers = {}
        for provider_id, provider_file in provider_files.items():
            # Re-validate file size at load time
            file_path = getattr(provider_file, 'file_path', None)
            if file_path and Path(file_path).exists():
                file_size = Path(file_path).stat().st_size
                max_size = provider_file.max_file_size if hasattr(provider_file, 'max_file_size') else 512 * 1024
                if file_size > max_size:
                    from qcompare.config import log_warning
                    log_warning("provider_file_size_exceeded", provider_id=provider_id,
                                file_size=file_size, max_size=max_size, path=file_path)
                    continue  # Skip oversized files

            provider = provider_file.to_provider_model(str(provider_file.file_path) if hasattr(provider_file, 'file_path') else "")
            providers[provider_id] = provider

        return providers

    def load_enabled(self) -> dict[str, Provider]:
        """Load only enabled providers."""
        all_providers = self.load_all()
        return {k: v for k, v in all_providers.items() if v.status == "enabled"}

    def get_provider(self, provider_id: str) -> Provider | None:
        """Get a specific provider by ID."""
        all_providers = self.load_all()
        return all_providers.get(provider_id)

    def get_enabled_provider(self, provider_id: str) -> Provider | None:
        """Get an enabled provider by ID."""
        provider = self.get_provider(provider_id)
        if provider and provider.status == "enabled":
            return provider
        return None

    def list_providers(self) -> list[Provider]:
        """List all providers with their status."""
        return list(self.load_all().values())

    def list_enabled_providers(self) -> list[Provider]:
        """List only enabled providers."""
        return list(self.load_enabled().values())

    def validate_provider_file(self, file_path: Path) -> ProviderFile:
        """Validate a single provider file (for CLI validate command)."""
        return validate_and_load_provider(file_path)

    def is_provider_disabled(self, file_path: Path) -> bool:
        """Check if a provider file is disabled by naming convention."""
        return file_path.name.endswith(".disabled.yml") or file_path.name.endswith(".disabled.yaml")

    def get_provider_file_path(self, provider_id: str) -> Path | None:
        """Get the file path for a provider ID."""
        # Check user directory first
        for ext in [".yaml", ".yml"]:
            user_file = self.user_dir / f"{provider_id}{ext}"
            if user_file.exists() and not self.is_provider_disabled(user_file):
                return user_file
            user_disabled = self.user_dir / f"{provider_id}.disabled{ext}"
            if user_disabled.exists():
                return user_disabled

        # Check bundled directory
        for ext in [".yaml", ".yml"]:
            bundled_file = self.bundled_dir / f"{provider_id}{ext}"
            if bundled_file.exists() and not self.is_provider_disabled(bundled_file):
                return bundled_file
            bundled_disabled = self.bundled_dir / f"{provider_id}.disabled{ext}"
            if bundled_disabled.exists():
                return bundled_disabled

        return None


def create_provider_loader() -> ProviderLoader:
    """Factory function to create default provider loader."""
    return ProviderLoader()

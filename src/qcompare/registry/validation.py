"""Provider file validation with actionable error messages."""

from pathlib import Path
from typing import Any
import yaml
from pydantic import ValidationError

from qcompare.registry.schema import ProviderFile
from qcompare.errors import (
    ApplyError,
    ErrorCode,
    ErrorDetail,
    create_error,
    provider_file_invalid,
    provider_file_not_found,
    provider_duplicate_id,
)


class ValidationResult:
    """Result of provider file validation."""

    def __init__(self, valid: bool, provider: ProviderFile | None = None, errors: list[ApplyError] | None = None):
        self.valid = valid
        self.provider = provider
        self.errors = errors or []

    @property
    def error_messages(self) -> list[str]:
        return [e.message for e in self.errors]


def validate_provider_file(file_path: Path) -> ValidationResult:
    """Validate a single provider file.

    Returns ValidationResult with parsed provider or actionable errors.
    """
    # Check file exists
    if not file_path.exists():
        return ValidationResult(valid=False, errors=[provider_file_not_found(str(file_path))])

    # Check file size
    max_size = 512 * 1024  # 512KB default
    file_size = file_path.stat().st_size
    if file_size > max_size:
        return ValidationResult(
            valid=False,
            errors=[create_error(
                ErrorCode.PROVIDER_FILE_TOO_LARGE,
                f"Provider file exceeds maximum size of {max_size} bytes",
                "Reduce file size or split into multiple providers",
                ErrorDetail(file=str(file_path), expected=f"< {max_size} bytes", got=f"{file_size} bytes"),
            )]
        )

    # Parse YAML
    try:
        with open(file_path) as f:
            content = f.read()
        data = yaml.safe_load(content)
    except yaml.YAMLError as e:
        return ValidationResult(
            valid=False,
            errors=[create_error(
                ErrorCode.PROVIDER_FILE_INVALID,
                f"Invalid YAML in provider file: {file_path}",
                "Fix YAML syntax error",
                ErrorDetail(file=str(file_path), field="yaml", expected="valid YAML", got=str(e)),
            )]
        )

    if data is None:
        return ValidationResult(
            valid=False,
            errors=[create_error(
                ErrorCode.PROVIDER_FILE_INVALID,
                f"Provider file is empty: {file_path}",
                "Add provider configuration",
                ErrorDetail(file=str(file_path), expected="non-empty YAML", got="empty"),
            )]
        )

    # Validate with Pydantic schema
    try:
        provider = ProviderFile(**data)
        return ValidationResult(valid=True, provider=provider)
    except ValidationError as e:
        error_details = []
        for err in e.errors():
            loc = " -> ".join(str(x) for x in err["loc"])
            msg = err["msg"]
            error_details.append(f"{loc}: {msg}")

        return ValidationResult(
            valid=False,
            errors=[provider_file_invalid(str(file_path), error_details)],
        )


def validate_provider_files(
    bundled_dir: Path,
    user_dir: Path,
) -> tuple[dict[str, ProviderFile], list[ApplyError]]:
    """Validate all provider files from bundled and user directories.

    Returns (valid_providers, errors).
    Duplicate IDs are resolved: user dir takes precedence over bundled.
    """
    providers = {}
    errors = []
    seen_ids = {}  # provider_id -> (source, file_path)

    # Collect all provider files
    all_files = []

    # Bundled providers (lower priority)
    if bundled_dir.exists():
        for file_path in bundled_dir.glob("*.yaml"):
            if not (file_path.name.endswith(".disabled.yml") or file_path.name.endswith(".disabled.yaml")):
                all_files.append(("bundled", file_path))
        for file_path in bundled_dir.glob("*.yml"):
            if not (file_path.name.endswith(".disabled.yml") or file_path.name.endswith(".disabled.yaml")):
                all_files.append(("bundled", file_path))

    # User providers (higher priority)
    if user_dir.exists():
        for file_path in user_dir.glob("*.yaml"):
            if not (file_path.name.endswith(".disabled.yml") or file_path.name.endswith(".disabled.yaml")):
                all_files.append(("user", file_path))
        for file_path in user_dir.glob("*.yml"):
            if not (file_path.name.endswith(".disabled.yml") or file_path.name.endswith(".disabled.yaml")):
                all_files.append(("user", file_path))

    # Validate each file
    for source, file_path in all_files:
        result = validate_provider_file(file_path)

        if not result.valid:
            errors.extend(result.errors)
            continue

        provider = result.provider
        provider_id = provider.id

        # Check for duplicate IDs
        if provider_id in seen_ids:
            prev_source, prev_path = seen_ids[provider_id]
            # User directory wins over bundled
            if source == "user" and prev_source == "bundled":
                # Replace with user version
                providers[provider_id] = provider
                seen_ids[provider_id] = (source, file_path)
                continue
            else:
                # Report conflict
                errors.append(provider_duplicate_id(provider_id, [str(prev_path), str(file_path)]))
                continue

        providers[provider_id] = provider
        seen_ids[provider_id] = (source, file_path)

    return providers, errors


def validate_and_load_provider(file_path: Path) -> ProviderFile:
    """Validate and load a single provider file, raising on error.

    Used for CLI validate command.
    """
    result = validate_provider_file(file_path)
    if not result.valid:
        # Raise first error as exception for CLI
        error = result.errors[0]
        # Wrap in QCompareError so it can be caught as Exception
        from qcompare.errors import QCompareError
        raise QCompareError(error)
    return result.provider
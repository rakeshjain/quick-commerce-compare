"""Structured error format for qcompare.

All errors output as JSON to stderr with:
- error_code: machine-parseable code
- message: human-readable description
- remediation: actionable suggestion for user
- details: optional structured context (file, line, field, expected, got)
"""

from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class ErrorCode(str, Enum):
    """Error codes for all failure modes in qcompare."""

    # Provider file errors
    PROVIDER_FILE_NOT_FOUND = "provider_file_not_found"
    PROVIDER_FILE_INVALID = "provider_file_invalid"
    PROVIDER_FILE_TOO_LARGE = "provider_file_too_large"
    PROVIDER_DUPLICATE_ID = "provider_duplicate_id"
    PROVIDER_SCHEMA_VALIDATION_FAILED = "provider_schema_validation_failed"

    # Provider capability errors
    PROVIDER_DISABLED = "provider_disabled"
    PROVIDER_NOT_SERVING = "provider_not_serving"
    PROVIDER_MISSING_CAPABILITY = "provider_missing_capability"

    # Authentication/transport errors
    AUTH_LOGIN_EXPIRED = "login_expired"
    AUTH_TOKEN_REFRESH_FAILED = "token_refresh_failed"
    AUTH_PROVIDER_DOWN = "provider_down"
    AUTH_UNAUTHORIZED = "unauthorized"

    # Transport errors
    TRANSPORT_MCP_CONNECTION_FAILED = "mcp_connection_failed"
    TRANSPORT_HTTP_ERROR = "http_error"
    TRANSPORT_BROWSER_ERROR = "browser_error"
    TRANSPORT_CLI_ERROR = "cli_error"
    TRANSPORT_TIMEOUT = "timeout"

    # Data/validation errors
    VALIDATION_EMPTY_GROCERY_LIST = "empty_grocery_list"
    VALIDATION_INVALID_PINCODE = "invalid_pincode"
    VALIDATION_INVALID_LOCATION = "invalid_location"
    VALIDATION_PLAN_NOT_FOUND = "plan_not_found"
    VALIDATION_PLAN_STALE = "plan_stale"
    VALIDATION_PLAN_ALREADY_APPROVED = "plan_already_approved"
    VALIDATION_ITEM_UNAVAILABLE = "item_unavailable"
    VALIDATION_PRODUCT_UNAVAILABLE = "product_unavailable"
    VALIDATION_MAPPING_FAILURE = "mapping_failure"

    # Apply errors
    APPLY_CART_REPLACED = "cart_replaced"
    APPLY_PARTIAL_SUCCESS = "partial_success"
    APPLY_PRICE_DRIFT = "price_drift"
    APPLY_RATE_LIMITED = "rate_limited"

    # Configuration errors
    CONFIG_NOT_FOUND = "config_not_found"
    CONFIG_INVALID = "config_invalid"
    CONFIG_PERMISSION_DENIED = "permission_denied"

    # General errors
    INTERNAL_ERROR = "internal_error"
    NETWORK_ERROR = "network_error"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"


class ErrorDetail(BaseModel):
    """Structured detail for actionable error messages."""

    file: str | None = None
    line: int | None = None
    field: str | None = None
    expected: str | None = None
    got: str | None = None


class ApplyError(BaseModel):
    """Structured error output for all qcompare errors.

    Always emitted as JSON to stderr.
    """

    error_code: ErrorCode
    message: str
    remediation: str
    details: ErrorDetail | None = None
    provider_id: str | None = None
    item_name: str | None = None


class QCompareError(Exception):
    """Base exception for qcompare that wraps ApplyError."""

    def __init__(self, apply_error: ApplyError, cause: Exception | None = None):
        self.apply_error = apply_error
        super().__init__(f"{apply_error.error_code.value}: {apply_error.message}")
        if cause:
            self.__cause__ = cause


def format_error(error: ApplyError) -> str:
    """Format error as JSON string for stderr output."""
    return error.model_dump_json(exclude_none=True)


def create_error(
    error_code: ErrorCode,
    message: str,
    remediation: str,
    details: ErrorDetail | None = None,
    provider_id: str | None = None,
    item_name: str | None = None,
) -> ApplyError:
    """Factory function to create structured errors."""
    return ApplyError(
        error_code=error_code,
        message=message,
        remediation=remediation,
        details=details,
        provider_id=provider_id,
        item_name=item_name,
    )


# Pre-defined error creators for common cases
def provider_file_not_found(file_path: str) -> ApplyError:
    return create_error(
        ErrorCode.PROVIDER_FILE_NOT_FOUND,
        f"Provider file not found: {file_path}",
        "Check the file path exists and is readable",
        ErrorDetail(file=file_path),
    )


def provider_file_invalid(file_path: str, errors: list[str]) -> ApplyError:
    return create_error(
        ErrorCode.PROVIDER_FILE_INVALID,
        f"Provider file validation failed: {file_path}",
        "Fix the validation errors listed in details",
        ErrorDetail(file=file_path, field="validation", expected="valid schema", got="; ".join(errors)),
    )


def provider_duplicate_id(provider_id: str, locations: list[str]) -> ApplyError:
    return create_error(
        ErrorCode.PROVIDER_DUPLICATE_ID,
        f"Duplicate provider ID '{provider_id}' found in: {', '.join(locations)}",
        "Remove or rename one of the conflicting provider files",
        ErrorDetail(field="id", expected="unique provider ID", got=provider_id),
    )


def empty_grocery_list() -> ApplyError:
    return create_error(
        ErrorCode.VALIDATION_EMPTY_GROCERY_LIST,
        "Grocery list is empty or contains only whitespace",
        "Provide at least one item with --item or via stdin",
    )


def invalid_pincode(pincode: str) -> ApplyError:
    return create_error(
        ErrorCode.VALIDATION_INVALID_PINCODE,
        f"Invalid pincode: '{pincode}'. Must be 6 digits starting with 1-9",
        "Provide a valid Indian pincode (e.g., 110001)",
        ErrorDetail(field="pincode", expected="^[1-9][0-9]{5}$", got=pincode),
    )


def plan_not_found(plan_id: str) -> ApplyError:
    return create_error(
        ErrorCode.VALIDATION_PLAN_NOT_FOUND,
        f"Approved plan not found: {plan_id}",
        "Run 'qcompare plan' to generate a plan first, then approve it",
        ErrorDetail(field="plan_id", expected="existing approved plan ID", got=plan_id),
    )


def plan_stale(plan_id: str, stale_after_minutes: int) -> ApplyError:
    return create_error(
        ErrorCode.VALIDATION_PLAN_STALE,
        f"Plan {plan_id} is older than {stale_after_minutes} minutes. Prices may have changed.",
        "Generate a new plan with 'qcompare plan' to get current prices",
        ErrorDetail(field="plan_id", expected=f"plan younger than {stale_after_minutes} minutes", got=plan_id),
    )


def provider_disabled(provider_id: str) -> ApplyError:
    return create_error(
        ErrorCode.PROVIDER_DISABLED,
        f"Provider '{provider_id}' is disabled",
        "Enable the provider by removing .disabled.yml suffix from its file",
        provider_id=provider_id,
    )


def login_expired(provider_id: str) -> ApplyError:
    return create_error(
        ErrorCode.AUTH_LOGIN_EXPIRED,
        f"Login expired for provider '{provider_id}'",
        f"Run 'qcompare providers test {provider_id}' to re-authenticate",
        provider_id=provider_id,
        remediation=f"Run 'qcompare providers test {provider_id}' to re-authenticate",
    )


def price_drift(item_name: str, planned_price: float, current_price: float, drift_percent: float) -> ApplyError:
    return create_error(
        ErrorCode.APPLY_PRICE_DRIFT,
        f"Price drift detected for '{item_name}': planned ₹{planned_price:.2f}, current ₹{current_price:.2f} ({drift_percent:.1f}% change)",
        "Review the price change and re-run plan if needed",
        provider_id=None,
        item_name=item_name,
    )


def provider_down(provider_id: str) -> ApplyError:
    return create_error(
        ErrorCode.AUTH_PROVIDER_DOWN,
        f"Provider '{provider_id}' is unreachable",
        "Check network connectivity and provider status. Try again later.",
        provider_id=provider_id,
    )


def rate_limited(provider_id: str, retry_after_seconds: int) -> ApplyError:
    return create_error(
        ErrorCode.RATE_LIMIT_EXCEEDED,
        f"Rate limited by provider '{provider_id}'",
        f"Wait {retry_after_seconds} seconds before retrying",
        provider_id=provider_id,
    )


def cart_replaced(provider_id: str, displaced_items: list[str]) -> ApplyError:
    return create_error(
        ErrorCode.APPLY_CART_REPLACED,
        f"Cart was in replace mode. Displaced items: {', '.join(displaced_items)}",
        "Review displaced items and re-add manually if needed",
        provider_id=provider_id,
    )


def partial_success(provider_id: str, successful: list[str], failed: list[str]) -> ApplyError:
    return create_error(
        ErrorCode.APPLY_PARTIAL_SUCCESS,
        f"Apply partially succeeded for '{provider_id}'. Added: {', '.join(successful)}. Failed: {', '.join(failed)}",
        "Review failed items and retry or add manually",
        provider_id=provider_id,
    )
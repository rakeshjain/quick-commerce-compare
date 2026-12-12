"""Apply engine for qcompare.

Executes approved plans by adding items to provider carts,
re-verifying prices, and reporting final totals with price drift.
"""

import asyncio
from dataclasses import dataclass
from typing import Any

from qcompare.config import (
    load_plan,
    load_preferences,
    log_error,
    log_operation,
    log_warning,
    save_plan,
)
from qcompare.core.fees import FeeCalculator
from qcompare.core.models import (
    Basket,
    CartMode,
    Location,
    PlanStatus,
    PriceDriftRecord,
    Provider,
)
from qcompare.core.units import UnitNormalizer
from qcompare.drivers.browser import create_browser_driver
from qcompare.drivers.cli import create_cli_driver
from qcompare.drivers.http import create_http_driver
from qcompare.drivers.mcp import create_mcp_driver
from qcompare.errors import (
    ApplyError,
    ErrorCode,
    QCompareError,
    cart_replaced,
    create_error,
    login_expired,
    plan_not_found,
    plan_stale,
    provider_down,
)
from qcompare.registry.capability import can_get_cart, can_set_cart
from qcompare.registry.loader import ProviderLoader


@dataclass
class ApplyResult:
    """Result of applying a plan to a provider."""

    provider_id: str
    success: bool
    items_added: list[str]
    items_failed: list[dict[str, Any]]  # {item, error}
    price_drift_records: list[PriceDriftRecord]
    final_cart: dict[str, Any] | None = None
    error: ApplyError | None = None


class ApplyEngine:
    """Applies approved plans to provider carts."""

    def __init__(
        self,
        provider_loader: ProviderLoader | None = None,
        fee_calculator: FeeCalculator | None = None,
        unit_normalizer: UnitNormalizer | None = None,
    ):
        self.provider_loader = provider_loader or ProviderLoader()
        self.fee_calculator = fee_calculator or FeeCalculator()
        self.unit_normalizer = unit_normalizer or UnitNormalizer()
        self.preferences = load_preferences()

    def _create_driver(self, provider: Provider):
        """Create appropriate driver for provider transport."""
        from qcompare.core.models import TransportType

        if provider.transport == TransportType.MCP:
            return create_mcp_driver(provider)
        elif provider.transport == TransportType.HTTP:
            return create_http_driver(provider)
        elif provider.transport == TransportType.BROWSER:
            return create_browser_driver(provider)
        elif provider.transport == TransportType.CLI:
            return create_cli_driver(provider)
        else:
            raise ValueError(f"Unknown transport type: {provider.transport}")

    async def _apply_to_provider(
        self,
        provider: Provider,
        plan_basket: Basket,
        location: Location,
    ) -> ApplyResult:
        """Apply plan items to a single provider's cart."""
        if not can_set_cart(provider):
            return self._create_failed_result(provider, plan_basket, "Provider does not support cart_set")

        driver = await self._create_driver(provider)
        items_added = []
        items_failed = []
        price_drift_records = []
        drift_threshold = self.preferences.price_drift_threshold

        try:
            async with driver:
                # Load existing cart at start for duplicate detection and displacement tracking
                initial_existing_items = await self._load_existing_cart(driver)
                existing_items = initial_existing_items.copy()  # Working copy for duplicate checks

                for quote in plan_basket.items:
                    if await self._is_duplicate(driver, provider, quote, existing_items):
                        log_operation("apply_skip_duplicate", provider_id=provider.id, item=quote.item_name)
                        items_added.append(f"{quote.item_name} (already in cart)")
                        continue

                    result = await self._apply_single_item(
                        driver, provider, quote, location, existing_items, drift_threshold
                    )

                    if result.success:
                        items_added.append(quote.item_name)
                        log_operation("apply_item_added", provider_id=provider.id, item=quote.item_name)
                        if result.drift_record:
                            price_drift_records.append(result.drift_record)

                        # Update working copy with successfully added item for REPLACE mode
                        # (so subsequent duplicate checks see the new item)
                        if provider.cart_mode == CartMode.REPLACE:
                            existing_items[quote.matched_product_name.lower()] = {
                                "name": quote.matched_product_name,
                                "product_id": quote.matched_product_id,
                                "quantity": quote.quantity,
                            }
                            if quote.matched_product_id:
                                existing_items[quote.matched_product_id] = existing_items[quote.matched_product_name.lower()]
                    else:
                        items_failed.append({"item": quote.item_name, "error": result.error})
                        log_error("apply_item_failed", Exception(result.error), provider_id=provider.id, item=quote.item_name)

                # Get final cart and check for displaced items (compare against INITIAL state)
                final_cart = await self._get_final_cart(driver, provider)
                displaced = self._check_displaced_items(initial_existing_items, final_cart, provider)

                log_operation("apply_provider_complete", provider_id=provider.id,
                              success=len(items_failed) == 0, items_added=len(items_added), items_failed=len(items_failed))
                return ApplyResult(
                    provider_id=provider.id,
                    success=len(items_failed) == 0,
                    items_added=items_added,
                    items_failed=items_failed,
                    price_drift_records=price_drift_records,
                    final_cart=final_cart,
                    error=cart_replaced(provider.id, displaced) if displaced else None,
                )

        except ApplyError:
            raise
        except Exception as e:
            log_error("apply_provider_failed", e, provider_id=provider.id)
            return ApplyResult(
                provider_id=provider.id,
                success=False,
                items_added=items_added,
                items_failed=[{"item": q.item_name, "error": str(e)} for q in plan_basket.items],
                price_drift_records=price_drift_records,
                error=provider_down(provider.id),
            )

    def _create_failed_result(self, provider: Provider, plan_basket: Basket, error_msg: str) -> ApplyResult:
        """Create a failed ApplyResult for providers without cart_set capability."""
        log_operation("apply_skipped_no_cart", provider_id=provider.id)
        return ApplyResult(
            provider_id=provider.id,
            success=False,
            items_added=[],
            items_failed=[{"item": q.item_name, "error": error_msg} for q in plan_basket.items],
            price_drift_records=[],
            error=create_error(
                ErrorCode.PROVIDER_MISSING_CAPABILITY,
                f"Provider '{provider.display_name}' does not support cart operations",
                "Items must be added manually",
                provider_id=provider.id,
            ),
        )

    async def _load_existing_cart(self, driver) -> dict:
        """Load existing cart items for duplicate detection."""
        existing_items = {}
        try:
            cart = await driver.get_cart()
            for item in cart.get("items", []):
                name = item.get("name", "").lower()
                if name:
                    existing_items[name] = item
                product_id = item.get("product_id")
                if product_id:
                    existing_items[product_id] = item
        except Exception:
            pass  # Continue with empty cart
        return existing_items

    async def _get_final_cart(self, driver, provider: Provider) -> dict | None:
        """Get final cart state after apply."""
        if not can_get_cart(provider):
            return None
        try:
            return await driver.get_cart()
        except Exception:
            return None

    def _check_displaced_items(self, existing_items: dict, final_cart: dict | None, provider: Provider) -> list[str]:
        """Check for displaced items in REPLACE mode."""
        if provider.cart_mode != CartMode.REPLACE or not existing_items or not final_cart:
            return []
        final_names = {item.get("name", "").lower() for item in final_cart.get("items", [])}
        return [name for name in existing_items if name not in final_names]

    @dataclass
    class _ApplyItemResult:
        """Result of applying a single item."""
        success: bool
        error: str | None = None
        drift_record: PriceDriftRecord | None = None

    async def _apply_single_item(
        self,
        driver,
        provider: Provider,
        quote,
        location: Location,
        existing_items: dict,
        drift_threshold: float,
    ) -> "_ApplyItemResult":
        """Apply a single item with retry logic and price drift detection."""
        max_retries = 3

        for attempt in range(max_retries):
            try:
                if provider.cart_mode == CartMode.REPLACE:
                    await self._load_existing_cart(driver)

                drift_record = await self._check_price_drift(driver, quote, location, drift_threshold)

                cart_item = {
                    "product_id": quote.matched_product_id,
                    "name": quote.matched_product_name,
                    "quantity": quote.quantity,
                }

                mode = provider.cart_mode.value
                await driver.set_cart([cart_item], mode=mode)

                return self._ApplyItemResult(success=True, drift_record=drift_record)

            except Exception as e:
                error_msg = str(e)
                if attempt == max_retries - 1:
                    return self._handle_apply_error(provider.id, quote.item_name, error_msg)
                elif self._is_retryable_error(error_msg):
                    await asyncio.sleep(2 ** attempt)
                    continue
                else:
                    return self._ApplyItemResult(success=False, error=error_msg)

        return self._ApplyItemResult(success=False, error="Max retries exceeded")

    async def _check_price_drift(
        self,
        driver,
        quote,
        location: Location,
        drift_threshold: float,
    ) -> PriceDriftRecord | None:
        """Check for price drift at apply time."""
        search_results = await driver.search_products(quote.matched_product_name, location.pincode)
        matched_product = next(
            (p for p in search_results if p.get("id") == quote.matched_product_id),
            None,
        )

        if not matched_product:
            return None

        current_price = float(matched_product.get("price", 0))
        normalized = self.unit_normalizer.normalize(matched_product.get("size", ""))

        if not normalized or normalized.amount <= 0:
            return None

        current_unit_price = current_price / normalized.amount
        drift_percent = abs(current_unit_price - quote.unit_price) / quote.unit_price * 100

        drift_record = PriceDriftRecord(
            item_name=quote.item_name,
            provider_id=quote.provider_id,
            planned_unit_price=quote.unit_price,
            actual_unit_price=current_unit_price,
            drift_percent=drift_percent,
            drift_flag=drift_percent > drift_threshold,
        )

        if drift_record.drift_flag:
            log_warning("price_drift_detected", f"Price drift detected for {quote.item_name}",
                        provider_id=quote.provider_id, item=quote.item_name, drift_percent=drift_percent)

        return drift_record

    def _is_retryable_error(self, error_msg: str) -> bool:
        """Check if error is retryable (conflict/concurrent modification)."""
        return "conflict" in error_msg.lower() or "concurrent" in error_msg.lower()

    def _handle_apply_error(self, provider_id: str, item_name: str, error_msg: str) -> "_ApplyItemResult":
        """Handle final attempt error and return appropriate result."""
        if "login" in error_msg.lower() or "auth" in error_msg.lower() or "token" in error_msg.lower():
            raise login_expired(provider_id)
        elif "rate" in error_msg.lower():
            raise create_error(
                ErrorCode.RATE_LIMIT_EXCEEDED,
                f"Rate limited by provider '{provider_id}'",
                "Wait before retrying",
                provider_id=provider_id,
            )
        return self._ApplyItemResult(success=False, error=error_msg)

    async def _is_duplicate(self, driver, provider: Provider, quote, existing_items: dict) -> bool:
        """Check if item already exists in cart using product_id then fuzzy name match."""
        # Check by product_id first
        if quote.matched_product_id and quote.matched_product_id in existing_items:
            return True

        # Fuzzy name match using rapidfuzz
        try:
            from rapidfuzz import fuzz
            for existing_name in existing_items:
                if (isinstance(existing_name, str)
                    and not existing_name.startswith("product_id:")
                    and fuzz.ratio(quote.matched_product_name.lower(), existing_name.lower()) > 85):
                    return True
        except ImportError:
            # Fallback to simple substring match
            for existing_name in existing_items:
                if (isinstance(existing_name, str)
                    and not existing_name.startswith("product_id:")
                    and (quote.matched_product_name.lower() in existing_name.lower()
                         or existing_name.lower() in quote.matched_product_name.lower())):
                    return True
        return False

    async def apply_plan(
        self,
        plan_id: str,
        location: Location | None = None,
        approve: bool = False,
    ) -> dict[str, ApplyResult]:
        """Apply an approved plan to all provider carts.

        Args:
            plan_id: ID of the approved plan
            location: Location for delivery (uses plan's location or default)
            approve: If True, approve the plan before applying

        Returns:
            Dict of provider_id -> ApplyResult
        """
        # Load plan
        plan = load_plan(plan_id)
        if not plan:
            raise QCompareError(plan_not_found(plan_id))

        # Check plan status
        if plan.status == PlanStatus.DRAFT:
            if approve:
                plan.mark_approved()
                save_plan(plan)
            else:
                raise QCompareError(create_error(
                    ErrorCode.VALIDATION_PLAN_NOT_FOUND,
                    f"Plan {plan_id} is not approved",
                    "Run with --approve to approve and apply, or approve separately",
                ))

        if plan.status != PlanStatus.APPROVED and plan.status != PlanStatus.APPLIED:
            raise create_error(
                ErrorCode.VALIDATION_PLAN_NOT_FOUND,
                f"Plan {plan_id} is not in approved state (status: {plan.status.value})",
                "Only approved plans can be applied",
            )

        # Check staleness
        if plan.is_stale():
            raise QCompareError(plan_stale(plan_id, plan.stale_after_minutes))

        # Get location
        if location is None:
            from qcompare.config import get_default_location
            location = get_default_location()

        # Load providers for each basket
        results = {}
        for basket in plan.baskets:
            provider = self.provider_loader.get_enabled_provider(basket.provider_id)
            if not provider:
                results[basket.provider_id] = ApplyResult(
                    provider_id=basket.provider_id,
                    success=False,
                    items_added=[],
                    items_failed=[{"item": q.item_name, "error": "Provider not found or disabled"} for q in basket.items],
                    price_drift_records=[],
                    error=create_error(
                        ErrorCode.PROVIDER_DISABLED,
                        f"Provider '{basket.provider_id}' not found or disabled",
                        "Enable provider or regenerate plan",
                        provider_id=basket.provider_id,
                    ),
                )
                continue

            # Check if provider is disabled
            if provider.status != "enabled":
                results[basket.provider_id] = ApplyResult(
                    provider_id=basket.provider_id,
                    success=False,
                    items_added=[],
                    items_failed=[{"item": q.item_name, "error": "Provider is disabled"} for q in basket.items],
                    price_drift_records=[],
                    error=create_error(
                        ErrorCode.PROVIDER_DISABLED,
                        f"Provider '{provider.display_name}' is disabled",
                        "Enable provider or regenerate plan",
                        provider_id=basket.provider_id,
                    ),
                )
                continue

            # Apply to this provider
            result = await self._apply_to_provider(provider, basket, location)
            results[basket.provider_id] = result

        # Update plan status
        all_success = all(r.success for r in results.values())
        if all_success:
            plan.mark_applied()
            save_plan(plan)

        return results


async def apply_plan(
    plan_id: str,
    location: Location | None = None,
    approve: bool = False,
) -> dict[str, ApplyResult]:
    """Convenience function to apply a plan."""
    engine = ApplyEngine()
    return await engine.apply_plan(plan_id, location, approve)

"""Apply engine for qcompare.

Executes approved plans by adding items to provider carts,
re-verifying prices, and reporting final totals with price drift.
"""

from typing import Any
import asyncio
from datetime import datetime
from dataclasses import dataclass

from qcompare.core.models import (
    Plan,
    PlanStatus,
    Basket,
    PriceQuote,
    PriceDriftRecord,
    Provider,
    Capability,
    CartMode,
    Location,
)
from qcompare.registry.loader import ProviderLoader
from qcompare.registry.capability import can_set_cart, can_get_cart
from qcompare.drivers.mcp import create_mcp_driver
from qcompare.drivers.http import create_http_driver
from qcompare.drivers.browser import create_browser_driver
from qcompare.drivers.cli import create_cli_driver
from qcompare.core.fees import FeeCalculator
from qcompare.core.units import UnitNormalizer
from qcompare.errors import (
    ApplyError,
    ErrorCode,
    create_error,
    login_expired,
    provider_down,
    price_drift,
    cart_replaced,
    partial_success,
    plan_not_found,
    plan_stale,
    QCompareError,
)
from qcompare.config import load_plan, save_plan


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
            return ApplyResult(
                provider_id=provider.id,
                success=False,
                items_added=[],
                items_failed=[{"item": q.item_name, "error": "Provider does not support cart_set"} for q in plan_basket.items],
                price_drift_records=[],
                error=create_error(
                    ErrorCode.PROVIDER_MISSING_CAPABILITY,
                    f"Provider '{provider.display_name}' does not support cart operations",
                    "Items must be added manually",
                    provider_id=provider.id,
                ),
            )

        driver = await self._create_driver(provider)
        items_added = []
        items_failed = []
        price_drift_records = []

        try:
            async with driver:
                # Read existing cart if replace mode
                existing_items = {}
                if provider.cart_mode == CartMode.REPLACE:
                    try:
                        cart = await driver.get_cart()
                        for item in cart.get("items", []):
                            existing_items[item.get("name", "").lower()] = item
                    except Exception:
                        pass  # Continue with empty cart

                # Process each item in plan
                for quote in plan_basket.items:
                    try:
                        # Re-verify price at apply time
                        search_results = await driver.search_products(quote.matched_product_name, location.pincode)
                        matched_product = next(
                            (p for p in search_results if p.get("id") == quote.matched_product_id),
                            None,
                        )

                        current_price = None
                        if matched_product:
                            current_price = float(matched_product.get("price", 0))

                        # Check price drift
                        if current_price is not None:
                            normalized = self.unit_normalizer.normalize(matched_product.get("size", ""))
                            if normalized and normalized.amount > 0:
                                current_unit_price = current_price / normalized.amount
                                drift_percent = abs(current_unit_price - quote.unit_price) / quote.unit_price * 100

                                drift_record = PriceDriftRecord(
                                    item_name=quote.item_name,
                                    provider_id=provider.id,
                                    planned_unit_price=quote.unit_price,
                                    actual_unit_price=current_unit_price,
                                    drift_percent=drift_percent,
                                    drift_flag=drift_percent > 10.0,
                                )
                                price_drift_records.append(drift_record)

                        # Add to cart
                        cart_item = {
                            "product_id": quote.matched_product_id,
                            "name": quote.matched_product_name,
                            "quantity": quote.quantity,
                        }

                        # Determine mode: replace merges with existing
                        mode = provider.cart_mode.value
                        await driver.set_cart([cart_item], mode=mode)
                        items_added.append(quote.item_name)

                    except Exception as e:
                        error_msg = str(e)
                        if "login" in error_msg.lower() or "auth" in error_msg.lower() or "token" in error_msg.lower():
                            raise login_expired(provider.id) from e
                        elif "rate" in error_msg.lower():
                            raise create_error(
                                ErrorCode.RATE_LIMIT_EXCEEDED,
                                f"Rate limited by provider '{provider.id}'",
                                "Wait before retrying",
                                provider_id=provider.id,
                            ) from e
                        items_failed.append({"item": quote.item_name, "error": error_msg})

                # Read final cart
                final_cart = None
                if can_get_cart(provider):
                    try:
                        final_cart = await driver.get_cart()
                    except Exception:
                        pass

                # Check if cart was replaced and items displaced
                displaced = []
                if provider.cart_mode == CartMode.REPLACE and existing_items:
                    final_names = {item.get("name", "").lower() for item in final_cart.get("items", [])} if final_cart else set()
                    for name in existing_items:
                        if name not in final_names:
                            displaced.append(name)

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
            return ApplyResult(
                provider_id=provider.id,
                success=False,
                items_added=items_added,
                items_failed=[{"item": q.item_name, "error": str(e)} for q in plan_basket.items],
                price_drift_records=price_drift_records,
                error=provider_down(provider.id),
            )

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
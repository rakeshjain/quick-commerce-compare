"""Fee calculation engine for qcompare.

Calculates delivery, handling, small cart fees, free delivery thresholds,
and minimum order values per provider.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import httpx
import yaml

from qcompare.config import log_operation, log_warning
from qcompare.core.models import Currency, FeeBreakdown, Provider


@dataclass
class FeeRules:
    """Fee rules for a provider."""

    delivery_type: str = "flat"
    delivery_amount: float = 20.0
    handling_type: str = "flat"
    handling_amount: float = 5.0
    small_cart_fee_type: str = "flat"
    small_cart_fee_amount: float = 15.0
    small_cart_fee_threshold: float = 200.0
    free_delivery_threshold: float = 499.0
    minimum_order_value: float = 199.0
    currency: Currency = Currency.INR


class FeeCalculator:
    """Calculates fees for provider baskets."""

    # Fixed exchange rates (INR as base) - in production, fetch from API
    EXCHANGE_RATES = {
        Currency.INR: 1.0,
        Currency.USD: 0.012,  # 1 INR = 0.012 USD
    }

    def __init__(self, fees_file: Path | None = None):
        if fees_file is None:
            repo_root = Path(__file__).parent.parent.parent.parent
            fees_file = repo_root / "data" / "fees.yaml"
            if not fees_file.exists():
                fees_file = Path(__file__).parent.parent.parent / "data" / "fees.yaml"
        self.default_rules = self._load_default_rules(fees_file)
        self._exchange_rate_cache: dict[tuple[Currency, Currency], float] = {}
        self._cache_time = 0

    def _get_exchange_rate(self, from_currency: Currency, to_currency: Currency) -> float:
        """Get exchange rate from one currency to another."""
        import time

        # Check cache (valid for 1 hour)
        cache_key = (from_currency, to_currency)
        if cache_key in self._exchange_rate_cache and time.time() - self._cache_time < 3600:
            return self._exchange_rate_cache[cache_key]

        # Try to fetch live rates
        try:
            async def fetch_rates():
                async with httpx.AsyncClient(timeout=5.0) as client:
                    # Using a free exchange rate API
                    response = await client.get("https://api.exchangerate-api.com/v4/latest/INR")
                    response.raise_for_status()
                    return response.json()

            # For sync context, use fixed rates
            rate = self.EXCHANGE_RATES.get(to_currency, 1.0) / self.EXCHANGE_RATES.get(from_currency, 1.0)
        except Exception:
            log_warning("exchange_rate_fetch_failed", from_currency=from_currency.value, to_currency=to_currency.value)
            rate = self.EXCHANGE_RATES.get(to_currency, 1.0) / self.EXCHANGE_RATES.get(from_currency, 1.0)

        self._exchange_rate_cache[cache_key] = rate
        self._cache_time = time.time()
        return rate

    def convert_amount(self, amount: float, from_currency: Currency, to_currency: Currency) -> float:
        """Convert amount from one currency to another."""
        if from_currency == to_currency:
            return amount
        rate = self._get_exchange_rate(from_currency, to_currency)
        return amount * rate

    def _load_default_rules(self, fees_file: Path) -> FeeRules:
        """Load default fee rules from YAML."""
        with open(fees_file) as f:
            data = yaml.safe_load(f)

        defaults = data.get("default_fees", {})
        return FeeRules(
            delivery_type=defaults.get("delivery", {}).get("type", "flat"),
            delivery_amount=defaults.get("delivery", {}).get("amount", 20.0),
            handling_type=defaults.get("handling", {}).get("type", "flat"),
            handling_amount=defaults.get("handling", {}).get("amount", 5.0),
            small_cart_fee_type=defaults.get("small_cart_fee", {}).get("type", "flat"),
            small_cart_fee_amount=defaults.get("small_cart_fee", {}).get("amount", 15.0),
            small_cart_fee_threshold=defaults.get("small_cart_fee", {}).get("threshold", 200.0),
            free_delivery_threshold=defaults.get("free_delivery_threshold", {}).get("amount", 499.0),
            minimum_order_value=defaults.get("minimum_order_value", {}).get("amount", 199.0),
            currency=Currency(defaults.get("delivery", {}).get("currency", "INR")),
        )

    def _get_provider_rules(self, provider: Provider) -> FeeRules:
        """Get fee rules for a provider, merging defaults with overrides."""
        rules = FeeRules(
            delivery_type=self.default_rules.delivery_type,
            delivery_amount=self.default_rules.delivery_amount,
            handling_type=self.default_rules.handling_type,
            handling_amount=self.default_rules.handling_amount,
            small_cart_fee_type=self.default_rules.small_cart_fee_type,
            small_cart_fee_amount=self.default_rules.small_cart_fee_amount,
            small_cart_fee_threshold=self.default_rules.small_cart_fee_threshold,
            free_delivery_threshold=self.default_rules.free_delivery_threshold,
            minimum_order_value=self.default_rules.minimum_order_value,
            currency=provider.currency,
        )

        overrides = provider.fee_overrides
        if not overrides:
            return rules

        # Apply overrides
        if "delivery" in overrides:
            d = overrides["delivery"]
            rules.delivery_type = d.get("type", rules.delivery_type)
            rules.delivery_amount = d.get("amount", rules.delivery_amount)
        if "handling" in overrides:
            h = overrides["handling"]
            rules.handling_type = h.get("type", rules.handling_type)
            rules.handling_amount = h.get("amount", rules.handling_amount)
        if "small_cart_fee" in overrides:
            scf = overrides["small_cart_fee"]
            rules.small_cart_fee_type = scf.get("type", rules.small_cart_fee_type)
            rules.small_cart_fee_amount = scf.get("amount", rules.small_cart_fee_amount)
            rules.small_cart_fee_threshold = scf.get("threshold", rules.small_cart_fee_threshold)
        if "free_delivery_threshold" in overrides:
            rules.free_delivery_threshold = overrides["free_delivery_threshold"]
        if "minimum_order_value" in overrides:
            rules.minimum_order_value = overrides["minimum_order_value"]
        if "currency" in overrides:
            rules.currency = Currency(overrides["currency"])

        return rules

    def calculate(self, provider: Provider, subtotal: float, target_currency: Currency | None = None) -> FeeBreakdown:
        """Calculate fee breakdown for a basket.

        Args:
            provider: Provider configuration
            subtotal: Sum of item prices (before fees)
            target_currency: Currency to convert fees to (for comparison)

        Returns:
            FeeBreakdown with all fee components
        """
        rules = self._get_provider_rules(provider)

        # Check minimum order value
        minimum_order_met = subtotal >= rules.minimum_order_value

        # Delivery fee
        free_delivery_applied = subtotal >= rules.free_delivery_threshold
        delivery_fee = 0.0 if free_delivery_applied else rules.delivery_amount

        # Handling fee (always applied)
        handling_fee = rules.handling_amount

        # Small cart fee
        small_cart_fee = 0.0
        if subtotal < rules.small_cart_fee_threshold:
            small_cart_fee = rules.small_cart_fee_amount

        total = subtotal + delivery_fee + handling_fee + small_cart_fee

        # Convert to target currency if specified
        currency = rules.currency
        if target_currency and target_currency != rules.currency:
            subtotal = self.convert_amount(subtotal, rules.currency, target_currency)
            delivery_fee = self.convert_amount(delivery_fee, rules.currency, target_currency)
            handling_fee = self.convert_amount(handling_fee, rules.currency, target_currency)
            small_cart_fee = self.convert_amount(small_cart_fee, rules.currency, target_currency)
            total = self.convert_amount(total, rules.currency, target_currency)
            currency = target_currency

        return FeeBreakdown(
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            handling_fee=handling_fee,
            small_cart_fee=small_cart_fee,
            free_delivery_applied=free_delivery_applied,
            minimum_order_met=minimum_order_met,
            total=total,
            currency=currency,
        )

    def validate_minimum_order(self, provider: Provider, subtotal: float) -> tuple[bool, str | None]:
        """Check if subtotal meets minimum order value.

        Returns:
            (is_valid, error_message)
        """
        rules = self._get_provider_rules(provider)
        if subtotal < rules.minimum_order_value:
            return False, f"Minimum order value of ₹{rules.minimum_order_value:.2f} not met (current: ₹{subtotal:.2f})"
        return True, None

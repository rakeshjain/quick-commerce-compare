"""Unit tests for fee calculation."""

import pytest
from qcompare.core.fees import FeeCalculator, FeeRules
from qcompare.core.models import Provider, Currency, TransportType, Capability, CartMode


class TestFeeCalculator:
    """Tests for FeeCalculator."""

    @pytest.fixture
    def calculator(self):
        return FeeCalculator()

    @pytest.fixture
    def provider(self):
        return Provider(
            id="test",
            display_name="Test Provider",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.FEES],
            rate_limit_seconds=5,
            serves_pincodes=["110001"],
            currency=Currency.INR,
        )

    def test_default_fees(self, calculator, provider):
        fees = calculator.calculate(provider, 300)  # ₹300 subtotal

        assert fees.subtotal == 300
        assert fees.delivery_fee == 20  # Default delivery
        assert fees.handling_fee == 5   # Default handling
        assert fees.small_cart_fee == 0  # Above ₹200 threshold
        assert fees.free_delivery_applied is False
        assert fees.minimum_order_met is True  # ₹300 > ₹199
        assert fees.total == 325  # 300 + 20 + 5

    def test_free_delivery_threshold(self, calculator, provider):
        fees = calculator.calculate(provider, 500)  # Above ₹499

        assert fees.free_delivery_applied is True
        assert fees.delivery_fee == 0
        assert fees.total == 505  # 500 + 0 + 5

    def test_small_cart_fee(self, calculator, provider):
        fees = calculator.calculate(provider, 100)  # Below ₹200

        assert fees.small_cart_fee == 15
        assert fees.total == 140  # 100 + 20 + 5 + 15

    def test_minimum_order_not_met(self, calculator, provider):
        fees = calculator.calculate(provider, 100)  # Below ₹199

        assert fees.minimum_order_met is False

    def test_validate_minimum_order(self, calculator, provider):
        valid, msg = calculator.validate_minimum_order(provider, 300)
        assert valid is True
        assert msg is None

        valid, msg = calculator.validate_minimum_order(provider, 100)
        assert valid is False
        assert "Minimum order value" in msg
        assert "199" in msg

    def test_provider_fee_overrides(self, calculator):
        provider = Provider(
            id="test",
            display_name="Test Provider",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.FEES],
            rate_limit_seconds=5,
            serves_pincodes=["110001"],
            currency=Currency.INR,
            fee_overrides={
                "delivery": {"type": "flat", "amount": 30},
                "free_delivery_threshold": 299,
                "minimum_order_value": 99,
            },
        )

        # Test overridden delivery fee
        fees = calculator.calculate(provider, 200)
        assert fees.delivery_fee == 30

        # Test overridden free delivery threshold
        fees = calculator.calculate(provider, 300)
        assert fees.free_delivery_applied is True
        assert fees.delivery_fee == 0

        # Test overridden minimum order
        fees = calculator.calculate(provider, 150)
        assert fees.minimum_order_met is True

    def test_different_currency(self, calculator):
        provider = Provider(
            id="test",
            display_name="Test Provider",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.FEES],
            rate_limit_seconds=5,
            serves_pincodes=["110001"],
            currency=Currency.USD,
            fee_overrides={"delivery": {"amount": 5, "currency": "USD"}},
        )

        fees = calculator.calculate(provider, 10)
        assert fees.currency == Currency.USD
        assert fees.delivery_fee == 5
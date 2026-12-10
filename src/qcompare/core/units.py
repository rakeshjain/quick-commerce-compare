"""Unit normalization engine for qcompare.

Normalizes all quantities to base units: grams, milliliters, count.
Reads rules from data/units.yaml.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import yaml

from qcompare.core.models import NormalizedUnit


@dataclass
class UnitRule:
    """Single unit conversion rule."""

    base_unit: str
    factor: float


class UnitNormalizer:
    """Normalizes product units to base units for comparison."""

    def __init__(self, units_file: Path | None = None):
        if units_file is None:
            # Try repo root first, then src/qcompare/../data
            repo_root = Path(__file__).parent.parent.parent.parent
            units_file = repo_root / "data" / "units.yaml"
            if not units_file.exists():
                units_file = Path(__file__).parent.parent.parent / "data" / "units.yaml"
        self.rules = self._load_rules(units_file)

    def _load_rules(self, units_file: Path) -> dict[str, UnitRule]:
        """Load unit conversion rules from YAML."""
        with open(units_file) as f:
            data = yaml.safe_load(f)

        rules = {}
        for category in ["weight", "volume", "count"]:
            category_data = data.get(category, {})
            if isinstance(category_data, dict):
                for unit, config in category_data.items():
                    if isinstance(config, dict) and "base" in config and "factor" in config:
                        rules[unit.lower()] = UnitRule(
                            base_unit=config["base"],
                            factor=config["factor"],
                        )
        return rules

    def parse_quantity(self, size_str: str | None) -> tuple[float, str] | None:
        """Parse size string like '500g', '1kg', '6pcs' into (amount, unit).

        Returns None if parsing fails.
        """
        if not size_str:
            return None

        size_str = size_str.strip().lower()
        if not size_str:
            return None

        # Try to split number from unit
        import re
        match = re.match(r"^([\d.]+)\s*([a-zA-Z]+)$", size_str)
        if not match:
            return None

        amount = float(match.group(1))
        unit = match.group(2).lower()
        return (amount, unit)

    def normalize(self, size_str: str | None) -> NormalizedUnit | None:
        """Normalize a size string to base unit.

        Args:
            size_str: Size string like '500g', '1kg', '6pcs', '1L'

        Returns:
            NormalizedUnit with base_unit, amount in base unit, and original values.
            Returns None if size_str is None/empty or unit not recognized.
        """
        if not size_str:
            return None

        parsed = self.parse_quantity(size_str)
        if not parsed:
            return None

        amount, unit = parsed
        rule = self.rules.get(unit.lower())
        if not rule:
            return None

        base_amount = amount * rule.factor
        return NormalizedUnit(
            base_unit=rule.base_unit,
            amount=base_amount,
            original_unit=unit,
            original_amount=amount,
        )

    def unit_price(self, price: float, size_str: str | None) -> float | None:
        """Calculate unit price (price per base unit).

        Args:
            price: Total price for the item
            size_str: Size string like '500g', '1kg'

        Returns:
            Price per base unit (e.g., per gram, per ml, per count)
            Returns None if normalization fails.
        """
        normalized = self.normalize(size_str)
        if not normalized or normalized.amount <= 0:
            return None
        return price / normalized.amount

    def format_normalized(self, normalized: NormalizedUnit) -> str:
        """Format normalized unit for display."""
        if normalized.base_unit == "grams":
            if normalized.amount >= 1000:
                return f"{normalized.amount / 1000:.2f} kg"
            return f"{normalized.amount:.0f} g"
        elif normalized.base_unit == "milliliters":
            if normalized.amount >= 1000:
                return f"{normalized.amount / 1000:.2f} L"
            return f"{normalized.amount:.0f} ml"
        else:  # count
            return f"{normalized.amount:.0f} count"

    def are_compatible(self, size1: str | None, size2: str | None) -> bool:
        """Check if two size strings normalize to the same base unit."""
        n1 = self.normalize(size1)
        n2 = self.normalize(size2)
        if not n1 or not n2:
            return False
        return n1.base_unit == n2.base_unit
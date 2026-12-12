"""User configuration loader for qcompare.

Loads user config from ~/.config/qcompare/config.yaml including:
- Locations
- Preferences
- Product equivalences (matches.yaml)
"""

import json
import logging
import os
from pathlib import Path
from typing import Any

import yaml

from qcompare.core.models import (
    Location,
    Preference,
    ProductEquivalence,
)

CONFIG_DIR = Path.home() / ".config" / "qcompare"
LOG_FILE = CONFIG_DIR / "qcompare.log"


def setup_logging() -> logging.Logger:
    """Configure structured JSON logging to ~/.config/qcompare/qcompare.log."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(CONFIG_DIR, 0o700)

    logger = logging.getLogger("qcompare")
    logger.setLevel(logging.INFO)

    # Clear existing handlers
    logger.handlers.clear()

    # File handler with JSON formatting
    file_handler = logging.FileHandler(LOG_FILE)
    file_handler.setLevel(logging.INFO)

    class JSONFormatter(logging.Formatter):
        def format(self, record: logging.LogRecord) -> str:
            log_data = {
                "timestamp": self.formatTime(record),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "module": record.module,
                "function": record.funcName,
                "line": record.lineno,
            }
            if record.exc_info:
                log_data["exception"] = self.formatException(record.exc_info)
            if hasattr(record, "extra_data"):
                log_data["extra"] = record.extra_data
            return json.dumps(log_data)

    file_handler.setFormatter(JSONFormatter())
    logger.addHandler(file_handler)

    # Prevent propagation to root logger
    logger.propagate = False

    return logger


LOGGER = setup_logging()


def log_operation(operation: str, **kwargs) -> None:
    """Log an operation with structured data."""
    LOGGER.info(operation, extra={"extra_data": kwargs})


def log_error(operation: str, error: Exception, **kwargs) -> None:
    """Log an error with structured data."""
    LOGGER.error(f"{operation}: {error}", exc_info=error, extra={"extra_data": kwargs})


def log_warning(operation: str, message: str, **kwargs) -> None:
    """Log a warning with structured data."""
    LOGGER.warning(f"{operation}: {message}", extra={"extra_data": kwargs})

CONFIG_DIR = Path.home() / ".config" / "qcompare"
CONFIG_FILE = CONFIG_DIR / "config.yaml"
MATCHES_FILE = CONFIG_DIR / "matches.yaml"
STATE_DIR = CONFIG_DIR / "state"
PLANS_DIR = STATE_DIR / "plans"


def ensure_config_dirs() -> None:
    """Create config directories if they don't exist."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    PLANS_DIR.mkdir(parents=True, exist_ok=True)

    # Set restrictive permissions
    os.chmod(CONFIG_DIR, 0o700)
    os.chmod(STATE_DIR, 0o700)
    os.chmod(PLANS_DIR, 0o700)


def load_config() -> dict[str, Any]:
    """Load user config from config.yaml."""
    ensure_config_dirs()

    if not CONFIG_FILE.exists():
        return create_default_config()

    with open(CONFIG_FILE) as f:
        data = yaml.safe_load(f) or {}

    # Ensure all sections exist
    data.setdefault("locations", [])
    data.setdefault("preferences", {})
    return data


def save_config(config: dict[str, Any]) -> None:
    """Save user config to config.yaml."""
    ensure_config_dirs()

    with open(CONFIG_FILE, "w") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)

    os.chmod(CONFIG_FILE, 0o600)


def create_default_config() -> dict[str, Any]:
    """Create default configuration."""
    return {
        "locations": [],
        "preferences": {
            "split_savings_threshold": 10.0,
            "max_providers_per_basket": 3,
            "brand_strictness": {},
            "default_location": None,
            "currency": "INR",
            "currency_override": None,
            "price_drift_threshold": 10.0,
        },
    }


def load_locations() -> list[Location]:
    """Load all saved locations."""
    config = load_config()
    locations = []
    for loc_data in config.get("locations", []):
        try:
            locations.append(Location(**loc_data))
        except Exception:
            continue  # Skip invalid locations
    return locations


def save_location(location: Location) -> None:
    """Save or update a location."""
    config = load_config()
    locations = config.get("locations", [])

    # Remove existing with same name
    locations = [l for l in locations if l.get("name") != location.name]

    # If this is default, unset others
    if location.is_default:
        for loc in locations:
            loc["is_default"] = False

    locations.append(location.model_dump())
    config["locations"] = locations
    save_config(config)


def remove_location(name: str) -> bool:
    """Remove a location by name."""
    config = load_config()
    locations = config.get("locations", [])
    original_len = len(locations)
    locations = [l for l in locations if l.get("name") != name]
    config["locations"] = locations
    save_config(config)
    return len(locations) < original_len


def get_location(name: str) -> Location | None:
    """Get a location by name."""
    for loc in load_locations():
        if loc.name == name:
            return loc
    return None


def get_default_location() -> Location | None:
    """Get the default location."""
    for loc in load_locations():
        if loc.is_default:
            return loc
    locations = load_locations()
    return locations[0] if locations else None


def set_default_location(name: str) -> bool:
    """Set a location as default."""
    config = load_config()
    locations = config.get("locations", [])
    found = False
    for loc in locations:
        if loc.get("name") == name:
            loc["is_default"] = True
            found = True
        else:
            loc["is_default"] = False
    if found:
        config["locations"] = locations
        save_config(config)
    return found


def load_preferences() -> Preference:
    """Load user preferences."""
    config = load_config()
    pref_data = config.get("preferences", {})
    return Preference(**pref_data)


def save_preferences(preferences: Preference) -> None:
    """Save user preferences."""
    config = load_config()
    config["preferences"] = preferences.model_dump()
    save_config(config)


def load_equivalences() -> dict[str, ProductEquivalence]:
    """Load product equivalences from matches.yaml."""
    if not MATCHES_FILE.exists():
        return {}

    with open(MATCHES_FILE) as f:
        data = yaml.safe_load(f) or {}

    equivalences = {}
    for item in data.get("equivalences", []):
        try:
            eq = ProductEquivalence(**item)
            equivalences[eq.canonical_name.lower()] = eq
        except Exception:
            continue
    return equivalences


def save_equivalences(equivalences: dict[str, ProductEquivalence]) -> None:
    """Save product equivalences to matches.yaml."""
    ensure_config_dirs()

    data = {
        "equivalences": [eq.model_dump() for eq in equivalences.values()]
    }

    with open(MATCHES_FILE, "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)

    os.chmod(MATCHES_FILE, 0o600)


def add_equivalence(equivalence: ProductEquivalence) -> None:
    """Add or update a product equivalence."""
    equivalences = load_equivalences()
    equivalences[equivalence.canonical_name.lower()] = equivalence
    save_equivalences(equivalences)


def remove_equivalence(canonical_name: str) -> bool:
    """Remove a product equivalence."""
    equivalences = load_equivalences()
    key = canonical_name.lower()
    if key in equivalences:
        del equivalences[key]
        save_equivalences(equivalences)
        return True
    return False


# Plan storage functions
def save_plan(plan) -> Path:
    """Save an approved plan to disk."""
    ensure_config_dirs()
    plan_file = PLANS_DIR / f"{plan.plan_id}.json"

    # Set restrictive permissions on directory
    os.chmod(PLANS_DIR, 0o700)

    import json
    with open(plan_file, "w") as f:
        json.dump(plan.model_dump(mode="json"), f, indent=2, default=str)

    os.chmod(plan_file, 0o600)
    return plan_file


def load_plan(plan_id: str):
    """Load an approved plan by ID."""
    plan_file = PLANS_DIR / f"{plan_id}.json"
    if not plan_file.exists():
        return None

    import json

    from qcompare.core.models import Plan
    with open(plan_file) as f:
        data = json.load(f)

    # Convert datetime strings back to datetime objects
    for key in ["created_at", "approved_at", "applied_at"]:
        if data.get(key):
            from datetime import datetime
            data[key] = datetime.fromisoformat(data[key])

    for basket in data.get("baskets", []):
        if basket.get("fetched_at"):
            basket["fetched_at"] = datetime.fromisoformat(basket["fetched_at"])
        for item in basket.get("items", []):
            if item.get("fetched_at"):
                item["fetched_at"] = datetime.fromisoformat(item["fetched_at"])

    return Plan(**data)


def list_plans() -> list:
    """List all saved plans."""
    ensure_config_dirs()
    plans = []
    for plan_file in PLANS_DIR.glob("*.json"):
        try:
            plan = load_plan(plan_file.stem)
            if plan:
                plans.append(plan)
        except Exception:
            continue
    return sorted(plans, key=lambda p: p.created_at, reverse=True)


def cleanup_old_plans(max_days: int = 7) -> int:
    """Remove plans older than max_days. Returns count removed."""
    from datetime import datetime, timedelta
    cutoff = datetime.utcnow() - timedelta(days=max_days)
    removed = 0

    for plan_file in PLANS_DIR.glob("*.json"):
        try:
            plan = load_plan(plan_file.stem)
            if plan and plan.created_at < cutoff:
                plan_file.unlink()
                removed += 1
        except Exception:
            continue

    return removed

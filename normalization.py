"""Product normalization and comparable unit pricing.

The module answers one question: are two listings the same product, and if so
what is the price per kilogram, litre, 100 g, or piece? Variants (tone, flavour,
pack size) are never merged unless brand, name, variant and pack all match.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_PACK_RE = re.compile(
    r"(?:(?P<count>\d+)\s*[xX×]\s*)?(?P<qty>\d+(?:\.\d+)?)\s*(?P<unit>kg|g|gm|gms|ml|l|ltr|litre|litres|pc|pcs|piece|pieces|tablet|tablets|pant|pants|diaper|diapers|count)\b",
    re.IGNORECASE,
)

_UNIT_ALIASES = {
    "kg": ("g", 1000.0), "g": ("g", 1.0), "gm": ("g", 1.0), "gms": ("g", 1.0),
    "ml": ("ml", 1.0), "l": ("ml", 1000.0), "ltr": ("ml", 1000.0),
    "litre": ("ml", 1000.0), "litres": ("ml", 1000.0),
    "pc": ("count", 1.0), "pcs": ("count", 1.0), "piece": ("count", 1.0),
    "pieces": ("count", 1.0), "tablet": ("count", 1.0), "tablets": ("count", 1.0),
    "pant": ("count", 1.0), "pants": ("count", 1.0),
    "diaper": ("count", 1.0), "diapers": ("count", 1.0),
    "count": ("count", 1.0),
}


@dataclass(frozen=True)
class Pack:
    """A parsed pack: total base quantity plus a human-readable label."""

    total_qty: float  # grams, millilitres, or pieces
    unit: str  # "g" | "ml" | "count"
    count: int
    label: str


def parse_pack(text: str) -> Pack:
    """Parse strings such as "500 g", "1 L", "12 x 70 g", "3 x 100 g"."""
    match = _PACK_RE.search(str(text))
    if not match:
        raise ValueError(f"Cannot parse pack size: {text!r}")
    qty = float(match.group("qty"))
    unit_raw = match.group("unit").lower()
    count = int(match.group("count") or 1)
    unit, factor = _UNIT_ALIASES[unit_raw]
    total = qty * factor * count
    label = str(text).strip()
    return Pack(total_qty=total, unit=unit, count=count, label=label)


def normalize_sku(
    brand: str, product_name: str, variant: str, pack_size: str
) -> str:
    """Build a stable matching key. Different variants/packs get different keys."""
    def clean(value: str) -> str:
        value = str(value).lower().strip()
        value = re.sub(r"[^a-z0-9]+", "-", value)
        return value.strip("-")

    pack = parse_pack(pack_size)
    return "|".join(
        [
            clean(brand),
            clean(product_name),
            clean(variant),
            f"{round(pack.total_qty, 3)}{pack.unit}",
        ]
    )


def unit_price(price: float, total_qty: float, unit: str) -> float:
    """Return a comparable price.

    g -> rupees per kg, ml -> rupees per litre, count -> rupees per piece.
    """
    if total_qty <= 0:
        raise ValueError("Quantity must be positive")
    if unit == "g":
        return price / total_qty * 1000.0
    if unit == "ml":
        return price / total_qty * 1000.0
    return price / total_qty


def unit_price_per_100(price: float, total_qty: float, unit: str) -> float:
    """Rupees per 100 g or 100 ml. Count items fall back to rupees per piece."""
    per_base = unit_price(price, total_qty, unit)
    return per_base / 10.0 if unit in {"g", "ml"} else per_base


def unit_label(unit: str) -> str:
    return {"g": "₹/kg", "ml": "₹/L", "count": "₹/piece"}[unit]

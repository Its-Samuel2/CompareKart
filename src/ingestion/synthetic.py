"""Deterministic synthetic price source.

This adapter is the only enabled source. It produces realistic Indian grocery
price behaviour: category inflation, weekly noise, stock-outs, real promotions,
permanent price cuts, reference-price inflation, and anomalies. Every row it
returns is labelled `simulated`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import CATEGORY_INFLATION
from src.ingestion.base import PriceSourceAdapter


class SyntheticAdapter(PriceSourceAdapter):
    source_type = "simulated"

    def __init__(self, listings: pd.DataFrame, history: pd.DataFrame):
        self._listings = listings
        self._history = history

    @property
    def name(self) -> str:
        return "Seeded synthetic generator"

    def fetch_listings(self) -> pd.DataFrame:
        return self._listings.copy()

    def fetch_history(self, days: int) -> pd.DataFrame:
        hist = self._history
        cutoff = hist["date"].max() - pd.Timedelta(days=days - 1)
        return hist[hist["date"] >= cutoff].copy()


def simulate_price_path(
    base_price: float,
    annual_inflation: float,
    n_days: int,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray, dict]:
    """Create one listing's price and reference-price path.

    Returns (price, reference_price, event_summary). The event summary records
    what was injected, so the analytics can be validated against ground truth.
    """
    t = np.arange(n_days)
    drift = (1.0 + annual_inflation) ** (t / 365.0)
    weekly = 1.0 + 0.008 * np.sin(2 * np.pi * t / 7.0 + rng.uniform(0, 6.28))
    noise = np.exp(rng.normal(0.0, 0.011, n_days))
    price = base_price * drift * weekly * noise
    reference = np.full(n_days, base_price * 1.15)  # displayed MRP, tax-inclusive

    events = []

    # Permanent price cut: a genuine, sustained reduction.
    if rng.random() < 0.20:
        start = int(rng.integers(35, n_days - 10))
        factor = float(rng.uniform(0.88, 0.95))
        price[start:] *= factor
        events.append({"type": "genuine_cut", "start": start, "end": n_days - 1, "factor": factor})

    # Temporary real promotion (price falls, reference unchanged).
    for _ in range(int(rng.integers(1, 3))):
        dur = int(rng.integers(3, 10))
        start = int(rng.integers(10, n_days - dur))
        disc = float(rng.uniform(0.07, 0.22))
        price[start:start + dur] *= (1 - disc)
        events.append({"type": "real_promo", "start": start, "end": start + dur - 1, "factor": 1 - disc})

    # A promotion that is still live at the snapshot date.
    if rng.random() < 0.16:
        dur = int(rng.integers(3, 8))
        start = n_days - dur
        disc = float(rng.uniform(0.08, 0.18))
        price[start:] *= (1 - disc)
        events.append({"type": "real_promo", "start": start, "end": n_days - 1, "factor": 1 - disc})

    # Misleading promotion: reference price is inflated, shelf price is normal.
    if rng.random() < 0.28:
        dur = int(rng.integers(7, 18))
        start = int(rng.integers(n_days - 25, n_days - dur + 1))
        inflation = float(rng.uniform(0.18, 0.45))
        price[start:start + dur] = base_price * drift[start:start + dur] * (1 - 0.02)
        reference[start:start + dur] = price[start:start + dur] * (1 + inflation)
        events.append({"type": "fake_discount", "start": start, "end": start + dur - 1, "factor": 1 + inflation})

    # Short anomaly (supply shock).
    if rng.random() < 0.22:
        start = int(rng.integers(20, n_days - 3))
        dur = int(rng.integers(1, 4))
        price[start:start + dur] *= float(rng.uniform(1.25, 1.8))
        events.append({"type": "anomaly", "start": start, "end": start + dur - 1, "factor": 1.0})

    price = np.maximum(price, 1.0)
    # A displayed MRP can never sit below the shelf price; anomalies can push
    # the price above it, so floor the reference at the price.
    reference = np.maximum(reference, price)
    return np.round(price, 1), np.round(reference, 1), {"events": events}


def simulate_stock(n_days: int, rng: np.random.Generator) -> np.ndarray:
    in_stock = np.ones(n_days, dtype=bool)
    for _ in range(int(rng.integers(0, 3))):
        start = int(rng.integers(0, max(1, n_days - 5)))
        length = int(rng.integers(1, 6))
        in_stock[start:start + length] = False
    return in_stock

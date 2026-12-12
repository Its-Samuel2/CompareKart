"""Adapter contract for price sources.

No Indian quick-commerce or grocery platform offers a public price API. This
interface exists so a permitted source (brand portal export, affiliate feed,
licensed aggregator, or a manual price log) can be plugged in without touching
analytics or the dashboard. The project never scrapes in violation of terms.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd


class PriceSourceAdapter(ABC):
    """A read-only source of listings and daily prices."""

    #: One of "simulated", "manual_log", "licensed_feed", "verified_live".
    source_type: str = "simulated"

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable source name shown in the provenance panel."""

    @abstractmethod
    def fetch_listings(self) -> pd.DataFrame:
        """Return listing rows with product_id, platform_id, price, pack_size."""

    @abstractmethod
    def fetch_history(self, days: int) -> pd.DataFrame:
        """Return daily rows with date, listing_id, price, reference_price."""

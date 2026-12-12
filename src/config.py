"""Project configuration: paths, platform fee models, categories and priors.

All rupee amounts are Indian rupees (INR). Retail prices in India are quoted
inclusive of GST (MRP), so GST is recorded for analysis and is *not* added on
top of a listing price. See docs/methodology.md.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
GENERATED_DIR = DATA_DIR / "generated"
DOCS_DIR = ROOT / "docs"
IMAGE_DIR = DOCS_DIR / "images"
SQL_DIR = ROOT / "sql"
DB_PATH = DATA_DIR / "comparekart.sqlite"

# The dataset ends on this date. Every generated record is synthetic.
AS_OF = date(2026, 12, 10)
HISTORY_DAYS = 180
SEED = 20261210

# ---------------------------------------------------------------------------
# Platforms. Fees are *modelled* from publicly visible pricing patterns; they
# are configuration, not scraped live fees. `source` is shown in the app.
# ---------------------------------------------------------------------------
PLATFORMS = [
    dict(
        platform_id="blinkit", name="Blinkit", channel="quick_commerce",
        categories=["dairy", "staples", "packaged", "beverages", "personal_care", "household"],
        delivery_fee=25.0, free_delivery_above=199.0, platform_fee=6.0,
        min_order=99.0, coupon_pct=0.05, coupon_cap=50.0,
        eta_min=12, color="#F8CB46", source="modelled",
    ),
    dict(
        platform_id="zepto", name="Zepto", channel="quick_commerce",
        categories=["dairy", "staples", "packaged", "beverages", "personal_care", "household"],
        delivery_fee=23.0, free_delivery_above=199.0, platform_fee=7.0,
        min_order=99.0, coupon_pct=0.06, coupon_cap=60.0,
        eta_min=11, color="#6C2BD9", source="modelled",
    ),
    dict(
        platform_id="instamart", name="Swiggy Instamart", channel="quick_commerce",
        categories=["dairy", "staples", "packaged", "beverages", "personal_care", "household"],
        delivery_fee=27.0, free_delivery_above=199.0, platform_fee=8.0,
        min_order=99.0, coupon_pct=0.05, coupon_cap=50.0,
        eta_min=15, color="#FC8019", source="modelled",
    ),
    dict(
        platform_id="bigbasket", name="BigBasket", channel="online_grocery",
        categories=["dairy", "staples", "packaged", "beverages", "personal_care", "household"],
        delivery_fee=30.0, free_delivery_above=500.0, platform_fee=5.0,
        min_order=300.0, coupon_pct=0.04, coupon_cap=100.0,
        eta_min=180, color="#84C225", source="modelled",
    ),
    dict(
        platform_id="jiomart", name="JioMart", channel="online_grocery",
        categories=["dairy", "staples", "packaged", "beverages", "personal_care", "household"],
        delivery_fee=40.0, free_delivery_above=500.0, platform_fee=0.0,
        min_order=250.0, coupon_pct=0.05, coupon_cap=100.0,
        eta_min=240, color="#0F3CC9", source="modelled",
    ),
    dict(
        platform_id="dmart", name="DMart Ready", channel="online_grocery",
        categories=["dairy", "staples", "packaged", "beverages", "personal_care", "household"],
        delivery_fee=0.0, free_delivery_above=0.0, platform_fee=0.0,
        min_order=0.0, coupon_pct=0.0, coupon_cap=0.0,
        eta_min=360, color="#F2A900", source="modelled",
    ),
    dict(
        platform_id="amazon", name="Amazon India", channel="marketplace",
        categories=["dairy", "staples", "packaged", "beverages", "personal_care", "household", "pharmacy"],
        delivery_fee=0.0, free_delivery_above=0.0, platform_fee=0.0,
        min_order=0.0, coupon_pct=0.03, coupon_cap=75.0,
        eta_min=1440, color="#FF9900", source="modelled",
    ),
    dict(
        platform_id="flipkart", name="Flipkart", channel="marketplace",
        categories=["dairy", "staples", "packaged", "beverages", "personal_care", "household"],
        delivery_fee=40.0, free_delivery_above=500.0, platform_fee=0.0,
        min_order=0.0, coupon_pct=0.03, coupon_cap=60.0,
        eta_min=1440, color="#2874F0", source="modelled",
    ),
    dict(
        platform_id="myntra", name="Myntra", channel="beauty_fashion",
        categories=["personal_care"],
        delivery_fee=49.0, free_delivery_above=999.0, platform_fee=0.0,
        min_order=0.0, coupon_pct=0.10, coupon_cap=200.0,
        eta_min=2880, color="#FF3F6C", source="modelled",
    ),
    dict(
        platform_id="nykaa", name="Nykaa", channel="beauty_fashion",
        categories=["personal_care"],
        delivery_fee=49.0, free_delivery_above=499.0, platform_fee=0.0,
        min_order=0.0, coupon_pct=0.08, coupon_cap=150.0,
        eta_min=1440, color="#FC2779", source="modelled",
    ),
    dict(
        platform_id="netmeds", name="Netmeds", channel="pharmacy",
        categories=["pharmacy", "personal_care"],
        delivery_fee=40.0, free_delivery_above=199.0, platform_fee=0.0,
        min_order=99.0, coupon_pct=0.05, coupon_cap=50.0,
        eta_min=1440, color="#00A99D", source="modelled",
    ),
    dict(
        platform_id="apollo", name="Apollo Pharmacy", channel="pharmacy",
        categories=["pharmacy", "personal_care"],
        delivery_fee=45.0, free_delivery_above=199.0, platform_fee=0.0,
        min_order=99.0, coupon_pct=0.04, coupon_cap=40.0,
        eta_min=120, color="#0B5AA5", source="modelled",
    ),
]

PLATFORM_BY_ID = {p["platform_id"]: p for p in PLATFORMS}

CATEGORY_LABELS = {
    "dairy": "Dairy & Bakery",
    "staples": "Staples & Cooking",
    "packaged": "Packaged Foods",
    "beverages": "Beverages",
    "personal_care": "Personal Care",
    "household": "Household",
    "pharmacy": "Pharmacy",
}

# GST rates applied to these shelves (prices are MRP, tax-inclusive).
CATEGORY_GST = {
    "dairy": 0.0, "staples": 0.05, "packaged": 0.12, "beverages": 0.12,
    "personal_care": 0.18, "household": 0.18, "pharmacy": 0.12,
}

# Simulated annualised shelf inflation used by the data generator only.
CATEGORY_INFLATION = {
    "dairy": 0.055, "staples": 0.088, "packaged": 0.045, "beverages": 0.040,
    "personal_care": 0.035, "household": 0.050, "pharmacy": 0.030,
}

# ---------------------------------------------------------------------------
# Commute tariff assumptions (Delhi NCR). See docs/methodology.md for sources.
# All ride-hailing figures are modelled; metro slabs follow DMRC's published
# distance-based fare table.
# ---------------------------------------------------------------------------
METRO_SLABS = [(2, 11), (5, 21), (12, 32), (21, 43), (32, 54), (10**9, 64)]
METRO_SUNDAY_SLABS = [(2, 11), (5, 11), (12, 21), (21, 32), (32, 43), (10**9, 54)]
BUS_SLABS = [(5, 10), (10, 15), (10**9, 25)]  # DTC ordinary stage fare, modelled
CAB = dict(base=50.0, per_km=18.0)
AUTO = dict(base=30.0, per_km=11.0, included_km=1.5)
BIKE_TAXI = dict(base=25.0, per_km=8.0)
CAR_OWN = dict(per_km=7.5, parking_per_day=40.0)
TWO_WHEELER_OWN = dict(per_km=2.8, parking_per_day=10.0)
WORKING_DAYS_PER_MONTH = 22

DATA_SOURCES = {
    "metro_fare": "DMRC published fare table (effective 25 Aug 2025); smart card 10% off, off-peak 20% off.",
    "bus_fare": "DTC ordinary bus stage fares; modelled per stage, verify at the operator.",
    "ride_hailing": "Modelled base fare + per-km rate + surge. Not live Uber/Ola/Rapido prices.",
    "product_prices": "Synthetic, seeded, clearly labelled 'simulated'. No platform API or scraping is used.",
}

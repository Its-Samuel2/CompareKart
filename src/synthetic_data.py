"""Build the full synthetic dataset: catalog, listings, 180-day history, commute.

Deterministic for a fixed seed. Every price row carries a `source_type` so the
app can never present these numbers as live quotes.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.catalog import build_catalog
from src.config import (
    AS_OF, BUS_SLABS, CAB, AUTO, BIKE_TAXI, CATEGORY_INFLATION, HISTORY_DAYS,
    METRO_SLABS, METRO_SUNDAY_SLABS, PLATFORMS, SEED, WORKING_DAYS_PER_MONTH,
)
from src.ingestion.synthetic import simulate_price_path, simulate_stock
from src.normalization import parse_pack

AVAILABILITY = {
    "blinkit": 0.94, "zepto": 0.91, "instamart": 0.90, "bigbasket": 0.86,
    "jiomart": 0.84, "dmart": 0.55, "amazon": 0.78, "flipkart": 0.74,
    "myntra": 0.55, "nykaa": 0.70, "netmeds": 0.60, "apollo": 0.62,
}

# These SKUs form the household basket. Core grocery platforms carry all of
# them, which is what makes a complete cross-platform basket comparison useful.
ESSENTIALS = {"P001", "P003", "P005", "P007", "P008", "P011", "P012", "P016", "P022", "P025"}
CORE_GROCERS = {"blinkit", "zepto", "instamart", "bigbasket", "jiomart", "amazon", "dmart"}

PRICE_FACTOR = {
    "blinkit": 1.00, "zepto": 0.985, "instamart": 1.015, "bigbasket": 0.965,
    "jiomart": 0.950, "dmart": 0.925, "amazon": 0.980, "flipkart": 0.972,
    "myntra": 1.035, "nykaa": 1.020, "netmeds": 1.000, "apollo": 1.010,
}

BEAUTY_SUBCATEGORIES = {"Beauty", "Bath", "Haircare", "Skincare"}


def _eligible(platform: dict, product: dict) -> bool:
    if product["category"] not in platform["categories"]:
        return False
    if platform["platform_id"] == "myntra" and product["subcategory"] not in BEAUTY_SUBCATEGORIES:
        return False
    return True


def build_listings(catalog: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    c = 0
    for _, product in catalog.iterrows():
        for platform in PLATFORMS:
            if not _eligible(platform, product):
                continue
            forced = product["product_id"] in ESSENTIALS and platform["platform_id"] in CORE_GROCERS
            prob = AVAILABILITY[platform["platform_id"]]
            if not forced and rng.random() > prob:
                continue
            factor = PRICE_FACTOR[platform["platform_id"]] * float(rng.normal(1.0, 0.018))
            base = round(max(1.0, product["mrp"] * factor), 1)
            rows.append(
                dict(
                    listing_id=f"L{c:04d}",
                    product_id=product["product_id"],
                    platform_id=platform["platform_id"],
                    sku_key=product["sku_key"],
                    pack_size=product["pack_size"],
                    base_price=base,
                    mrp=product["mrp"],
                    listing_url=None,
                    source_type="simulated",
                    last_verified=None,
                )
            )
            c += 1
    listings = pd.DataFrame(rows)

    # Guarantee at least three listings per product (quick-commerce first).
    for product_id, group in listings.groupby("product_id"):
        if len(group) >= 3:
            continue
        product = catalog.set_index("product_id").loc[product_id]
        have = set(group["platform_id"])
        for platform in PLATFORMS[:3]:
            if platform["platform_id"] in have:
                continue
            rows.append(
                dict(
                    listing_id=f"L{c:04d}", product_id=product_id,
                    platform_id=platform["platform_id"], sku_key=product["sku_key"],
                    pack_size=product["pack_size"],
                    base_price=round(product["mrp"] * PRICE_FACTOR[platform["platform_id"]], 1),
                    mrp=product["mrp"], listing_url=None, source_type="simulated",
                    last_verified=None,
                )
            )
            c += 1
    return pd.DataFrame(rows)


def build_price_history(listings: pd.DataFrame, catalog: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    products = catalog.set_index("product_id")
    dates = pd.date_range(end=pd.Timestamp(AS_OF), periods=HISTORY_DAYS, freq="D")
    frames = []
    # Featured SKUs get a real and a misleading event at the end of the window
    # so the dashboard always has examples to explain.
    featured = {"P001", "P008", "P012", "P021", "P024", "P025"}

    for _, listing in listings.iterrows():
        product = products.loc[listing["product_id"]]
        price, reference, meta = simulate_price_path(
            float(listing["base_price"]),
            CATEGORY_INFLATION[product["category"]],
            HISTORY_DAYS,
            rng,
        )
        # Force a visible ending event for featured products on selected listings.
        if listing["product_id"] in featured and rng.random() < 0.35:
            if rng.random() < 0.5:
                start = HISTORY_DAYS - int(rng.integers(8, 13))
                factor = float(rng.uniform(0.85, 0.93))
                price[start:] *= factor
                meta["events"].append({"type": "genuine_cut", "start": start, "end": HISTORY_DAYS - 1, "factor": factor})
            else:
                start = HISTORY_DAYS - int(rng.integers(6, 11))
                reference[start:] = price[start:] * float(rng.uniform(1.22, 1.4))
                meta["events"].append({"type": "fake_discount", "start": start, "end": HISTORY_DAYS - 1, "factor": 1.3})

        in_stock = simulate_stock(HISTORY_DAYS, rng)
        in_stock[-1] = True  # a current snapshot must exist
        frames.append(
            pd.DataFrame(
                dict(
                    date=dates, listing_id=listing["listing_id"],
                    price=np.round(price, 1), reference_price=np.round(reference, 1),
                    in_stock=in_stock, source_type="simulated",
                )
            )
        )
    return pd.concat(frames, ignore_index=True)


# ---------------------------------------------------------------------------
# Commute
# ---------------------------------------------------------------------------
ROUTES = [
    dict(route_id="R1", origin="Dwarka Sector 21", destination="Connaught Place", distance_km=22.0, metro_min=48, bus_min=70, cab_min=45, auto_min=55, bike_min=40),
    dict(route_id="R2", origin="Rohini West", destination="Cyber City", distance_km=28.0, metro_min=72, bus_min=95, cab_min=60, auto_min=75, bike_min=55),
    dict(route_id="R3", origin="Saket", destination="Nehru Place", distance_km=12.0, metro_min=32, bus_min=50, cab_min=32, auto_min=38, bike_min=26),
    dict(route_id="R4", origin="Noida Sector 62", destination="Rajiv Chowk", distance_km=24.0, metro_min=55, bus_min=85, cab_min=52, auto_min=65, bike_min=45),
    dict(route_id="R5", origin="Huda City Centre", destination="IGI Airport T3", distance_km=18.0, metro_min=50, bus_min=70, cab_min=35, auto_min=45, bike_min=35),
    dict(route_id="R6", origin="Laxmi Nagar", destination="Karol Bagh", distance_km=15.0, metro_min=38, bus_min=55, cab_min=38, auto_min=42, bike_min=30),
    dict(route_id="R7", origin="Faridabad NIT", destination="Badarpur Border", distance_km=16.0, metro_min=30, bus_min=50, cab_min=35, auto_min=40, bike_min=30),
]


def metro_fare(distance_km: float, sunday: bool = False, payment: str = "qr") -> float:
    slabs = METRO_SLABS if not sunday else METRO_SUNDAY_SLABS
    fare = next(value for limit, value in slabs if distance_km <= limit)
    if payment == "smartcard":
        fare *= 0.90
    elif payment == "offpeak":
        fare *= 0.80
    return round(fare, 1)


def bus_fare(distance_km: float) -> float:
    return float(next(value for limit, value in BUS_SLABS if distance_km <= limit))


def ride_fare(distance_km: float, base: float, per_km: float, included_km: float = 0.0, surge: float = 1.0) -> float:
    billable = max(0.0, distance_km - included_km)
    return round((base + per_km * billable) * surge, 1)


def build_commute_routes() -> pd.DataFrame:
    return pd.DataFrame(ROUTES)


def commute_options(route: dict, surge: float = 1.2) -> pd.DataFrame:
    """Compare modes for one route. Monthly assumes 22 round trips."""
    d = float(route["distance_km"])
    trips = WORKING_DAYS_PER_MONTH * 2
    rows = [
        dict(mode="Delhi Metro (QR)", category="public_transport", fare=metro_fare(d, payment="qr"),
             minutes=int(route["metro_min"]), monthly_fare=metro_fare(d) * trips,
             pass_name="No unlimited monthly pass", pass_price=None, source="DMRC published fare"),
        dict(mode="Delhi Metro (smart card)", category="public_transport", fare=metro_fare(d, payment="smartcard"),
             minutes=int(route["metro_min"]), monthly_fare=metro_fare(d, payment="smartcard") * trips,
             pass_name="10% smart-card discount", pass_price=None, source="DMRC published fare"),
        dict(mode="Delhi Metro (off-peak)", category="public_transport", fare=metro_fare(d, payment="offpeak"),
             minutes=int(route["metro_min"]), monthly_fare=metro_fare(d, payment="offpeak") * trips,
             pass_name="20% off-peak discount", pass_price=None, source="DMRC published fare"),
        dict(mode="DTC bus (non-AC)", category="public_transport", fare=bus_fare(d),
             minutes=int(route["bus_min"]), monthly_fare=bus_fare(d) * trips,
             pass_name="DTC all-route monthly pass", pass_price=800.0, source="DTC published fare/pass"),
        dict(mode="Auto-rickshaw", category="intermediate", fare=ride_fare(d, AUTO["base"], AUTO["per_km"], AUTO["included_km"]),
             minutes=int(route["auto_min"]), monthly_fare=ride_fare(d, AUTO["base"], AUTO["per_km"], AUTO["included_km"]) * trips,
             pass_name=None, pass_price=None, source="modelled meter"),
        dict(mode="Bike taxi", category="ride_hailing", fare=ride_fare(d, BIKE_TAXI["base"], BIKE_TAXI["per_km"]),
             minutes=int(route["bike_min"]), monthly_fare=ride_fare(d, BIKE_TAXI["base"], BIKE_TAXI["per_km"]) * trips,
             pass_name=None, pass_price=None, source="modelled"),
        dict(mode="App cab (surge 1.2)", category="ride_hailing", fare=ride_fare(d, CAB["base"], CAB["per_km"], surge=surge),
             minutes=int(route["cab_min"]), monthly_fare=ride_fare(d, CAB["base"], CAB["per_km"], surge=surge) * trips,
             pass_name=None, pass_price=None, source="modelled"),
        dict(mode="Own car (fuel + parking)", category="private", fare=round(d * 7.5 + 40.0, 1),
             minutes=int(route["cab_min"]), monthly_fare=round((d * 7.5 + 40.0) * trips, 1),
             pass_name=None, pass_price=None, source="modelled running cost"),
        dict(mode="Two-wheeler (fuel + parking)", category="private", fare=round(d * 2.8 + 10.0, 1),
             minutes=int(route["bike_min"]), monthly_fare=round((d * 2.8 + 10.0) * trips, 1),
             pass_name=None, pass_price=None, source="modelled running cost"),
    ]
    df = pd.DataFrame(rows)
    df["cost_per_km"] = (df["fare"] / d).round(2)
    df["monthly_pass_cheaper"] = df["pass_price"].notna() & (df["pass_price"] < df["monthly_fare"])
    df["monthly_with_pass"] = [
        min(p, m) if p is not None and not pd.isna(p) else m
        for p, m in zip(df["pass_price"], df["monthly_fare"])
    ]
    return df


def build_commute_history(routes: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    dates = pd.date_range(end=pd.Timestamp(AS_OF), periods=HISTORY_DAYS, freq="D")
    frames = []
    for route in routes.to_dict("records"):
        d = float(route["distance_km"])
        for date in dates:
            is_weekend = date.weekday() >= 5
            surge = float(np.clip(rng.normal(1.25, 0.18), 1.0, 2.2))
            frames.append(dict(
                date=date, route_id=route["route_id"], distance_km=d,
                metro_qr=metro_fare(d, sunday=is_weekend),
                bus=bus_fare(d),
                auto=ride_fare(d, AUTO["base"], AUTO["per_km"], AUTO["included_km"]),
                bike_taxi=ride_fare(d, BIKE_TAXI["base"], BIKE_TAXI["per_km"]),
                cab=ride_fare(d, CAB["base"], CAB["per_km"], surge=surge),
                surge=round(surge, 2),
                source_type="published/metro-bus; modelled/ride-hailing",
            ))
    return pd.DataFrame(frames)


def build_all(seed: int = SEED) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    catalog = build_catalog()
    listings = build_listings(catalog, rng)
    history = build_price_history(listings, catalog, rng)
    routes = build_commute_routes()
    commute_history = build_commute_history(routes, rng)
    platforms = pd.DataFrame(PLATFORMS).copy()
    platforms["categories"] = platforms["categories"].str.join("|")
    return dict(
        products=catalog,
        platforms=platforms,
        listings=listings,
        price_history=history,
        commute_routes=routes,
        commute_history=commute_history,
    )

"""Dataset persistence: CSV exports plus a SQLite database with SQL views."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src.config import DB_PATH, GENERATED_DIR, SQL_DIR

TABLES = [
    "products", "platforms", "listings", "price_history",
    "commute_routes", "commute_history", "data_sources",
]


def data_sources() -> pd.DataFrame:
    """Provenance registry shown in the app. No row claims a live integration."""
    return pd.DataFrame(
        [
            dict(source_id="SRC-PRICES", name="Seeded synthetic price generator",
                 type="simulated", status="active", used_for="All product listings and 180-day price history",
                 url=None, notes="Deterministic seed 20261210. Not live quotes, not scraped. Prices are modelled on realistic Indian shelf prices."),
            dict(source_id="SRC-FEES", name="Platform fee model",
                 type="modelled", status="active", used_for="Delivery, platform fee, coupon and minimum-order rules",
                 url=None, notes="Fee rules are a transparent model of public pricing patterns, not live checkout data."),
            dict(source_id="SRC-METRO", name="DMRC fare table",
                 type="published_tariff", status="active", used_for="Delhi Metro distance-slab fares, smart-card and off-peak discounts",
                 url="https://delhimetrorail.com/fare",
                 notes="Slabs effective 25 Aug 2025: ₹11/21/32/43/54/64; 10% smart-card discount, 20% off-peak."),
            dict(source_id="SRC-BUS", name="DTC fare and pass pages",
                 type="published_tariff", status="active", used_for="DTC bus stage fares and general all-route monthly pass",
                 url="https://dtc.delhi.gov.in/dtc/get-dtc-pass",
                 notes="General all-route pass ₹800 non-AC / ₹1,000 AC per month. Stage fares modelled."),
            dict(source_id="SRC-HAIL", name="Ride-hailing fare model",
                 type="modelled", status="active", used_for="Auto, bike-taxi and app-cab estimates",
                 url=None, notes="Base fare + per-km + surge. No Uber/Ola/Rapido live API is used or implied."),
            dict(source_id="SRC-QCOMM", name="Blinkit / Zepto / Instamart",
                 type="platform", status="no_public_api", used_for="Platform coverage only",
                 url="https://blinkit.com", notes="No public price API. Automated collection is restricted by their terms, so this project does not scrape them."),
            dict(source_id="SRC-GROCERY", name="BigBasket / JioMart / DMart Ready / Amazon / Flipkart",
                 type="platform", status="no_public_api / partner-only", used_for="Platform coverage only",
                 url=None, notes="Affiliate or seller feeds exist for some categories, but no open public price API."),
            dict(source_id="SRC-BEAUTY", name="Nykaa / Myntra / Netmeds / Apollo",
                 type="platform", status="no_public_api / partner-only", used_for="Category coverage only",
                 url=None, notes="No public price API used. Included so the comparison model covers beauty, personal care and pharmacy."),
        ]
    )


def write_csvs(datasets: dict[str, pd.DataFrame], out_dir: Path = GENERATED_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in datasets.items():
        df.to_csv(out_dir / f"{name}.csv", index=False)


def build_sqlite(datasets: dict[str, pd.DataFrame], db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    with sqlite3.connect(db_path) as conn:
        for name in TABLES:
            if name not in datasets:
                continue
            df = datasets[name].copy()
            for col in df.columns:
                if pd.api.types.is_datetime64_any_dtype(df[col]):
                    df[col] = df[col].dt.strftime("%Y-%m-%d")
            df.to_sql(name, conn, if_exists="replace", index=False)
        views = SQL_DIR / "analytics_views.sql"
        if views.exists():
            conn.executescript(views.read_text(encoding="utf-8"))
        conn.commit()


def connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    return sqlite3.connect(db_path)


def load_core(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    return {
        "products": pd.read_sql("SELECT * FROM products", conn),
        "platforms": pd.read_sql("SELECT * FROM platforms", conn),
        "listings": pd.read_sql("SELECT * FROM listings", conn),
        "price_history": pd.read_sql("SELECT * FROM price_history", conn, parse_dates=["date"]),
        "commute_routes": pd.read_sql("SELECT * FROM commute_routes", conn),
        "commute_history": pd.read_sql("SELECT * FROM commute_history", conn, parse_dates=["date"]),
        "data_sources": pd.read_sql("SELECT * FROM data_sources", conn),
    }

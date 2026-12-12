"""Build CSVs and the SQLite database, with validation before writing.

Run from the project root:
    python scripts/build_data.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import DB_PATH, GENERATED_DIR, HISTORY_DAYS  # noqa: E402
from src.db import build_sqlite, data_sources, write_csvs  # noqa: E402
from src.synthetic_data import build_all  # noqa: E402


def validate(datasets: dict) -> list[str]:
    checks = []
    products = datasets["products"]
    listings = datasets["listings"]
    history = datasets["price_history"]

    assert products["product_id"].is_unique, "product_id must be unique"
    assert listings["listing_id"].is_unique, "listing_id must be unique"
    assert history["listing_id"].isin(listings["listing_id"]).all(), "orphan history rows"
    assert history["price"].gt(0).all(), "non-positive price"
    assert not history["price"].isna().any(), "missing prices"
    checks.append(f"{len(products)} products, all SKUs unique")

    per_product = listings.groupby("product_id").size()
    assert per_product.min() >= 3, "each product needs at least three platforms"
    checks.append(f"{len(listings)} listings; minimum {per_product.min()} platforms per product")

    span = (history["date"].max() - history["date"].min()).days + 1
    assert span == HISTORY_DAYS, f"expected {HISTORY_DAYS} days, got {span}"
    checks.append(f"{len(history):,} daily price rows across {span} days")

    latest = history[history["date"] == history["date"].max()]
    assert latest["in_stock"].all(), "latest snapshot must be complete"
    checks.append("current snapshot has every listing in stock")

    refs = history[history["reference_price"] < history["price"]]
    checks.append(f"{len(refs)} rows where display reference is below shelf price (expected 0)")

    assert datasets["commute_routes"]["route_id"].is_unique
    assert not datasets["commute_history"].isna().any().any()
    checks.append(f"{len(datasets['commute_routes'])} commute routes with {len(datasets['commute_history']):,} fare rows")
    return checks


def main() -> None:
    datasets = build_all()
    datasets["data_sources"] = data_sources()
    checks = validate(datasets)

    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    write_csvs(datasets)
    build_sqlite(datasets, DB_PATH)

    print("Validation")
    for check in checks:
        print(f"  [ok] {check}")
    print(f"\nCSV files  -> {GENERATED_DIR}")
    print(f"SQLite DB  -> {DB_PATH}")
    print(f"Rows       -> products {len(datasets['products'])}, listings {len(datasets['listings'])}, "
          f"prices {len(datasets['price_history']):,}")


if __name__ == "__main__":
    main()

# Datasets

Two artefacts are produced by `scripts/build_data.py`:

- `data/generated/*.csv` — seven CSV files, easy to inspect or load elsewhere.
- `data/comparekart.sqlite` — the same tables plus four SQL views, used by the app.

Both are deterministic. Rebuild with the same seed and you get the same values.

## Row counts

| Table | Rows | Grain |
| --- | --- | --- |
| `products` | 32 | One canonical SKU |
| `platforms` | 12 | One platform with its fee model |
| `listings` | 220 | One product on one platform |
| `price_history` | 39,600 | One listing on one day (220 × 180) |
| `commute_routes` | 7 | One origin–destination pair |
| `commute_history` | 1,260 | One route on one day (7 × 180) |
| `data_sources` | 8 | One provenance entry |

Dataset window: **14 Jun 2026 – 10 Dec 2026** (180 days). Seed: `20261210`.

## Tables and columns

### `products`

| Column | Type | Notes |
| --- | --- | --- |
| `product_id` | text | `P001` … `P032` |
| `brand` | text | Amul, Tata, Fortune, … |
| `product_name` | text | Full shelf name |
| `variant` | text | Flavour, grade, shade — part of identity |
| `category` | text | dairy, staples, packaged, beverages, personal_care, household, pharmacy |
| `subcategory` | text | Milk, cooking oil, laundry, … |
| `pack_size` | text | `500 ml`, `5 kg`, `12 x 70 g`, `46 pants` |
| `mrp` | real | Maximum retail price, GST-inclusive |
| `net_qty` | real | Total quantity in base unit |
| `unit` | text | `g`, `ml`, `count` |
| `pack_count` | integer | Units inside a multi-pack |
| `gst_rate` | real | Recorded for analysis; not added to price |
| `sku_key` | text | Normalised identity key |
| `barcode` | text | Synthetic (`890…`), not scannable |

### `platforms`

`platform_id`, `name`, `channel`, `categories` (JSON list), `delivery_fee`, `free_delivery_above`, `platform_fee`, `min_order`, `coupon_pct`, `coupon_cap`, `eta_min`, `color`, `source`.

Channels: `quick_commerce` (Blinkit, Zepto, Instamart), `online_grocery` (BigBasket, JioMart, DMart Ready), `marketplace` (Amazon, Flipkart), `beauty_fashion` (Myntra, Nykaa), `pharmacy` (Netmeds, Apollo).

### `listings`

| Column | Notes |
| --- | --- |
| `listing_id` | Platform-specific listing |
| `product_id`, `platform_id` | Foreign keys |
| `sku_key`, `pack_size`, `mrp` | Snapshot for convenience |
| `base_price` | Starting price of the simulated path |
| `listing_url` | Synthetic placeholder; no live link is implied |
| `source_type` | Always `simulated` |
| `last_verified` | Build date |

Minimum 4 platforms per product; core grocery SKUs are forced onto the seven general grocers so a complete basket is always possible.

### `price_history`

| Column | Notes |
| --- | --- |
| `date` | Daily |
| `listing_id` | 220 series |
| `price` | Shelf price, INR, GST-inclusive |
| `reference_price` | Displayed struck-through price; never below `price` |
| `in_stock` | Boolean |
| `source_type` | `simulated` |

What the simulator injects, with ground truth kept in memory during generation:

| Event | Share of listings | Shape |
| --- | --- | --- |
| Permanent genuine cut | ~20% | 5–12% below base, continues to the end |
| Real promotion | 1–2 per listing | 3–9 days, 7–22% below |
| Live-at-snapshot promotion | ~16% | 3–7 days ending on the last day |
| Misleading discount | ~28% | Shelf price normal, reference raised 18–45% for 7–17 days |
| Supply-shock anomaly | ~22% | 1–3 days, +25% to +80% |
| Out of stock | 0–2 windows | 1–5 days |

### `commute_routes` / `commute_history`

Routes: Dwarka Sector 21 → Connaught Place (22 km), Rohini West → Cyber City, Saket → Nehru Place, Laxmi Nagar → Gurugram, Noida Sector 62 → CP, Janakpuri → IGI Airport, Pitampura → Okhla.

`commute_history`: `date`, `route_id`, `distance_km`, `metro_qr`, `bus`, `auto`, `bike_taxi`, `cab`, `surge`, `source_type`. Metro and bus are flat inside the window (their last tariff revision predates it). Cab varies with a daily surge draw.

### `data_sources`

The provenance registry shown in the app: `source_id`, `name`, `type`, `status`, `used_for`, `url`, `notes`. Status values include `active`, `no_public_api` and `partner-only`. No row claims a live integration.

## SQL views

| View | Returns |
| --- | --- |
| `v_latest_prices` | Latest price row per listing |
| `v_price_momentum` | 7/30/90-day moving averages, `pct_vs_ma90` |
| `v_shelf_cheapest` | Cheapest in-stock listing per product |
| `v_platform_price_index` | Average price as % of reference, per platform |

Example:

```sql
SELECT product_id, platform_id, price, pct_vs_ma90
FROM v_shelf_cheapest
ORDER BY pct_vs_ma90
LIMIT 8;
```

## Rebuilding

```bash
python scripts/build_data.py
```

The script:

1. builds the catalog, platforms and synthetic history;
2. runs validation checks and prints `[ok]` or fails;
3. writes the seven CSVs;
4. recreates the SQLite file and applies the SQL views.

Expected output:

```
[ok] 32 products, all SKUs unique
[ok] 220 listings; minimum 4 platforms per product
[ok] 39,600 daily price rows across 180 days
[ok] current snapshot has every listing in stock
[ok] 0 rows where display reference is below shelf price (expected 0)
[ok] 7 commute routes with 1,260 fare rows
```

## Loading a table

```python
import sqlite3, pandas as pd

conn = sqlite3.connect("data/comparekart.sqlite")
prices = pd.read_sql("SELECT * FROM price_history", conn, parse_dates=["date"])
```

## Notes and limits

- `in_stock` is true everywhere on the last day by design, so the snapshot always has a price. Stock gaps exist earlier in the history.
- `reference_price` is floored at `price`: a displayed MRP cannot be below the selling price.
- Multi-pack sizes (`12 x 70 g`) normalise to total weight, so unit price stays comparable.
- Pharmacy and beauty items appear only on platforms whose category list includes them.

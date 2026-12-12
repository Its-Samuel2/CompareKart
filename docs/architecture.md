# Architecture

## Shape of the system

A batch pipeline builds a reproducible dataset, an analytics layer derives features and decisions from it, and a Streamlit app reads both. There is no server, no scheduler and no network call.

```
                 +-------------------+
                 |  src/catalog.py   |  32 SKUs, brand / variant / pack identity
                 |  src/config.py    |  12 platforms, fees, GST, tariffs
                 +---------+---------+
                           |
                 +---------v---------+
                 | src/ingestion/    |  adapter contract + seeded simulator
                 |  base.py          |  (the only place data is born)
                 |  synthetic.py     |
                 +---------+---------+
                           | DataFrames
                 +---------v---------+
                 | src/synthetic_data|  eligibility, listings, 180-day paths,
                 |                   |  stock, commute routes and fares
                 +---------+---------+
                           |
        +------------------+-------------------+
        |                                      |
+-------v--------+                    +--------v--------+
| src/db.py      |                    | scripts/        |
| CSV + SQLite   |                    | build_data.py   |
| + SQL views    |                    | validate_engine |
+-------+--------+                    +-----------------+
        |
+-------v---------+     +----------------------+
| src/analytics.py|     | src/commute.py       |
| baselines,      |     | mode comparison,     |
| status, basket, |     | pass break-even,     |
| inflation,      |     | fare trend           |
| alerts          |     +----------+-----------+
+-------+---------+                |
        |                          |
+-------v--------------------------v--------+
|            app/dashboard.py               |
|  5 pages, cached bundle, Plotly charts    |
+-------------------------------------------+
```

## Module responsibilities

| Module | Owns | Does not own |
| --- | --- | --- |
| `src/config` | Paths, platform fee models, GST, tariff constants, provenance notes | Business logic |
| `src/catalog` | Canonical SKUs and their identity fields | Prices over time |
| `src/normalization` | Pack parsing, SKU keys, unit labels, unit price | Platform behaviour |
| `src/pricing` | Landed cost, coupon caps, minimum-order gaps | Baselines |
| `src/analytics` | Features, classification, baskets, inflation, alerts, recommendation | Deals with any external service |
| `src/commute` | Fares, pass break-even, trends | Grocery data |
| `src/db` | CSV export, SQLite build, SQL views, provenance registry | Computation |
| `src/ingestion/*` | The adapter contract and the simulator | Storage or display |
| `app/dashboard.py` | Presentation, caching, charts | Reimplementing analytics |

A deliberate rule: the dashboard never computes a metric that also exists in `src/analytics.py`. The one exception is small display formatting (money, percent).

## Ingestion contract

`src/ingestion/base.py` defines the seam a real feed would use:

```python
class PriceSource(Protocol):
    name: str
    kind: str                       # simulated | manual_log | licensed_feed
    def fetch_products(self) -> pd.DataFrame: ...
    def fetch_history(self, days: int) -> pd.DataFrame: ...
```

A permitted source (brand export, manual shop log, licensed data vendor) implements these two methods and returns the same columns. Everything downstream — normalisation, pricing, analytics, dashboard — stays unchanged. That is the point of the seam: the analytics is not coupled to the simulator.

The synthetic source is seeded (`numpy.random.default_rng`) so a rebuild reproduces the dataset exactly.

## Data model

Seven tables in `data/comparekart.sqlite`:

```
products 1---* listings 1---* price_history
platforms 1---* listings
commute_routes 1---* commute_history
data_sources (standalone registry)
```

- `price_history` is the fact table: one row per listing per day (220 × 180 = 39,600).
- `listings` carries platform eligibility and the current stock flag.
- `data_sources` is the provenance registry rendered in the app. Every row says `simulated`, `modelled`, `published_tariff`, or `no_public_api`.

## SQL views

`sql/analytics_views.sql` provides four views for validation and for the SQL panel:

| View | Purpose |
| --- | --- |
| `v_latest_prices` | Latest row per listing |
| `v_price_momentum` | 7/30/90-day moving averages and % vs MA90 |
| `v_shelf_cheapest` | Cheapest in-stock listing per product |
| `v_platform_price_index` | Average price as % of reference, by platform |

The SQL layer uses a 90-day moving **average**; Python analytics uses a 90-day **median**. Column names say `ma90` versus `baseline_90` so the two are never confused. This is intentional: SQL is there to cross-check the snapshot, not to duplicate the robust estimator.

## Request path in the dashboard

```
load_bundle()  (st.cache_data)
  -> connect() + load_core()
  -> build_snapshot()            # features + status per listing
  -> add_cheapest()              # cheapest usable listing per product
  -> inflation_by_product()      # 120-day log-linear trend
  -> basket_comparison()         # 10-SKU basket, landed cost
  -> monthly_spend_trend()       # cheapest complete platform per month
```

The bundle is cached for the process. Switching pages re-renders from memory; no recomputation. If the SQLite file is missing, `ensure_database()` runs the full build once.

## Performance notes

- Building the dataset: about 5–8 seconds (39,600 rows).
- Building the snapshot: about 2–4 seconds (groupby rolling per listing).
- Dashboard first load pays both; later page switches are instant.
- No database indexes are needed at this size. At 10× volume, `price_history(listing_id, date)` would be the first index.

## Design trade-offs

| Choice | Benefit | Cost |
| --- | --- | --- |
| Exact SKU matching | No false merges | Misses true equivalents |
| Median baseline | Resists promos | Slower to react to a real trend change |
| 6% threshold | Few false positives | Misses 2–5% cuts |
| Complete-basket ranking | Honest comparison | Fewer platforms ranked |
| Simulator + adapter seam | Reproducible, honest provenance | No live data |

## What would change for production

1. Replace the simulator with a licensed feed or manual logs behind `PriceSource`.
2. Add a SKU review queue for fuzzy matches and pack-size conversions.
3. Move price history to Postgres or DuckDB; keep the same views as tests.
4. Add a scheduler for daily ingestion and snapshot materialisation.
5. Add per-pincode serviceability, because quick-commerce prices vary by dark store.

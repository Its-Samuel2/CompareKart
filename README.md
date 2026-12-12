# CompareKart — Commute & Grocery Price-Drop Tracker

A portfolio project about a question every Indian household asks: **is this "60% off" real, and is this platform actually cheaper?** It compares one grocery basket across 12 Indian platforms, separates a genuine price cut from an inflated-reference promotion, tracks shelf inflation, and prices the daily commute against published metro and bus fares.

Everything runs locally with Python, Pandas, SQLite and Streamlit. No platform is scraped, and no live price is implied.

![Dashboard overview](docs/images/dashboard_overview.png)

*The same page at phone width: metric cards go two per row, chart columns stack, and tables scroll inside their own box.*

![Dashboard on a phone](docs/images/mobile_overview.png)

---

## Why this exists

Quick-commerce apps in India show a struck-through MRP, a discount badge and a countdown. Three things are easy to get wrong when you compare them:

1. **The reference price moves.** A "40% off" can be built on an MRP that was raised two weeks earlier. The shelf price never changed.
2. **Pack sizes differ.** ₹99 for 400 g and ₹120 for 500 g are not the same offer. Comparison must be per kg, per litre or per piece.
3. **The sticker price is not the checkout price.** Delivery, platform fee, coupon caps and minimum orders decide the real cost.

This project handles all three, then adds a second everyday cost — the commute — so the dashboard answers "where should I shop and how should I travel this month" with numbers.

## What it does

| Area | Output |
| --- | --- |
| Cross-platform comparison | Same SKU on up to 8 platforms, with unit price, landed cost and stock |
| Genuine vs fake discount | Six statuses: genuine drop, temporary promo, misleading discount, price increase, stable, insufficient history |
| Inflation analytics | Annualised per-SKU and per-category trend from 120 days of prices |
| Anomaly detection | Robust z-score on log price, flagged only with a large real move |
| Basket optimisation | 10-SKU monthly basket; complete platforms ranked by checkout cost |
| Commute analysis | Metro, bus, auto, bike taxi, cab and own vehicle; ₹/km, monthly cost, pass break-even |
| Dashboard | Five Streamlit pages with Plotly charts, alerts and a methodology page; the layout reflows for a phone screen |

## Results from the current snapshot (10 Dec 2026)

- **22 of 32 products** show a genuine drop somewhere; 5 products show a misleading discount.
- **Cheapest complete basket: DMart Ready at ₹2,677/month** vs Swiggy Instamart at ₹2,969 — a saving of **₹292/month (₹3,502/year)**. Seven platforms carry all 10 items; Flipkart misses one and is excluded from the ranking.
- **Category inflation:** staples +8.2%, household +3.5%, pharmacy +3.5%, dairy +2.9%, packaged +0.3%, beverages +0.3%, personal care −1.3%. Median SKU: +2.1% a year.
- **Commute, 22 km route:** the DTC all-route pass costs ₹800/month and breaks even at 32 trips; an app cab at 1.2 surge costs about ₹23,549/month. Switching saves **₹22,749/month** and costs 25 extra minutes each way.
- **Detector validation:** 83% of injected misleading promotions caught (5/6); 43% of genuine cuts that started in the last 30 days caught (3/7). Misses are cuts of 2–5%, below the 6% threshold by design. See [validation](#validation).

## Quick start

```bash
python -m pip install -r requirements.txt
python scripts/build_data.py            # rebuild CSV + SQLite, prints validation
python -m unittest discover -s tests    # 22 unit tests
streamlit run app/dashboard.py          # http://127.0.0.1:8501
```

The dashboard rebuilds the database automatically if `data/comparekart.sqlite` is missing. The build is deterministic: seed `20261210`, 180 days ending 10 Dec 2026.

## Deploy it live

The site is called **CompareKart**. Streamlit Community Cloud is the simplest host: it runs this repo for free, with no server to manage.

1. Push the folder to a public GitHub repository.
2. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
3. Choose **New app**, pick the repo and branch, and set the main file to `app/dashboard.py`.
4. Deploy. The first load takes 2–3 minutes: it installs `requirements.txt` and builds the SQLite file.

The database is gitignored, so the app builds it on first start. Keep the build deterministic and do not commit `data/comparekart.sqlite`. Step-by-step notes, a paid fallback (Render) and a private-repo option: [docs/deploy.md](docs/deploy.md).

## Project structure

```
app/dashboard.py          Streamlit app (5 pages, custom theme, Plotly)
src/config.py             12 platform fee models, GST, tariffs, provenance
src/catalog.py            32 Indian SKUs with brand/variant/pack identity
src/normalization.py      pack parsing, SKU keys, unit price
src/pricing.py            landed cost, coupons, minimum orders
src/analytics.py          baselines, classification, inflation, baskets, alerts
src/commute.py            mode comparison, pass break-even, fare trend
src/db.py                 SQLite build, CSV export, provenance registry
src/ingestion/            adapter contract + seeded simulator
sql/analytics_views.sql   4 SQL views for validation
scripts/                  build_data.py, validate_engine.py
tests/                    22 unit tests
docs/                     methodology, architecture, datasets, insights, API landscape
```

## How a discount is judged

A price is a **genuine drop** only when all three hold:

1. Unit price is at least **6% below the median of the prior 90 days** (current day excluded, so a drop cannot drag its own baseline down).
2. At least **50% of the last 14 days** were below that baseline.
3. The displayed reference price is **no more than 8% above** its own 90-day norm.

Fail rule 2 and it is a *temporary promotion*. Fail rule 3 and it is a *misleading discount*. Full maths and trade-offs: [docs/methodology.md](docs/methodology.md).

## Validation

`scripts/validate_engine.py` replays 300 seeded price paths and compares the detector with the events the simulator injected.

```
Misleading-promo recall:        5/6 (83%)
Genuine cut (last 30 days):     3/7 (43%)
Genuine cut (started earlier):  7/53 (13%)
```

These numbers are reported as they are. A genuine cut of 2–5% is below the 6% threshold, so it scores as Stable — that is a product decision, not a bug. A cut older than the 90-day window has become the new normal, so "Stable" is the correct answer. Only cuts inside the baseline window are a fair test.

## Data provenance

| Data | Type | Notes |
| --- | --- | --- |
| Product prices and stock | `simulated` | Seeded generator, realistic 2026 INR shelf prices |
| Platform fees, coupons, minimum orders | `modelled` | Transparent rules, not live checkout data |
| Delhi Metro fares | `published_tariff` | DMRC slabs ₹11/21/32/43/54/64, 10% smart card, 20% off-peak |
| DTC bus fare and pass | `published_tariff` | General all-route pass ₹800 non-AC / ₹1,000 AC |
| Ride-hailing | `modelled` | Base + per-km + surge; not live Uber/Ola/Rapido |

No public price API exists for Blinkit, Zepto or Swiggy Instamart, and their terms restrict automated collection, so this project does not scrape them. See [docs/api_landscape.md](docs/api_landscape.md) for what is and is not available, and how a licensed feed or manual log would plug into `src/ingestion/base.py` without touching the analytics.

## Limitations

- Prices are synthetic. Do not cite any figure as a market price.
- One serviceable area, one pack per SKU, exact matching on brand + name + variant + pack.
- Fee models change by city, cart and customer; they are configuration.
- Inflation is a descriptive trend, not a causal claim.
- Commute scope is Delhi NCR. Tolls, insurance, depreciation and personalised pass eligibility are excluded.
- No alerts are sent; alerts are a computed table, not email or push.

## Docs

- [Methodology](docs/methodology.md) — baselines, thresholds, inflation estimator, tariffs
- [Architecture](docs/architecture.md) — pipeline, modules, schema, adapter contract
- [Datasets](docs/datasets.md) — tables, columns, row counts, rebuild steps
- [Sample insights](docs/sample_insights.md) — findings with the numbers behind them
- [API landscape](docs/api_landscape.md) — what each platform offers, and the legal limits

Other screenshots: [product comparison](docs/images/dashboard_compare.png), [basket](docs/images/dashboard_basket.png), [commute](docs/images/dashboard_commute.png), [methodology](docs/images/dashboard_methodology.png).

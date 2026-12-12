# Methodology

Every choice below exists to stop a specific, common comparison error. Amounts are in INR.

## 1. Identity before price

Comparing two different products is the most expensive mistake in grocery analytics, so it comes first.

- A SKU key is built from `brand | product_name | variant | pack_size`, lower-cased and whitespace-normalised.
- `variant` is part of the key. "Amul Taaza Toned Milk, 500 ml pouch" never merges with "Amul Gold Full Cream Milk, 1 L".
- Pack size is parsed to a net quantity and a unit (`g`, `ml`, `count`). Multi-packs such as `12 x 70 g` and `3 x 100 g` multiply out.
- Matching is exact, not fuzzy. This is conservative: some true duplicates stay separate. A fuzzy matcher would need a human review queue, which is out of scope.

## 2. Unit price

```
unit_price = price / net_qty_in_base_unit
```

- Weight → ₹/kg, volume → ₹/L, countable goods → ₹/piece.
- All analytics run on unit price. Pack price is shown in the UI only as context.
- Example: 400 g namkeen at ₹78 is ₹195/kg, not "cheaper than" a 1 kg pack at ₹121.

## 3. Baselines

For each listing, sorted by date:

| Feature | Definition |
| --- | --- |
| `roll_7`, `roll_30` | Trailing means, minimum 3 / 10 observations |
| `baseline_90` | Median of unit price over the **prior** 90 days, current day excluded, minimum 30 observations |
| `baseline_ref_90` | Same window on the displayed reference price |
| `pct_vs_baseline` | `unit_price / baseline_90 − 1` |
| `volatility_90` | 90-day standard deviation ÷ 90-day mean |
| `persistence_14` | Share of the last 14 days with price below `baseline_90` |

**Why the median, and why exclude today.** A mean is dragged by promo spikes. If today's price were inside its own baseline, a deep cut would lower the baseline and hide itself. `.shift(1)` prevents that.

**Why 90 days.** Long enough to contain a full promo cycle and a monthly shop, short enough to notice a real shelf change.

## 4. Discount classification

```
if pct_vs_baseline <= -6%:
    genuine  if persistence_14 >= 50%
    temporary otherwise
elif reference_inflation >= 8% and displayed_discount >= 15% and pct_vs_baseline > -5%:
    misleading
elif pct_vs_baseline >= +6%:
    price increase
else:
    stable
```

| Status | Meaning | What a user should do |
| --- | --- | --- |
| Genuine price drop | Below a stable baseline and sustained | Buy if needed |
| Temporary promotion | Below baseline but not sustained | Buy only this week's need |
| Misleading discount | Reference price inflated, shelf price normal | Ignore the badge |
| Price increase | Above baseline by ≥6% | Budget, consider alternatives |
| Stable | Within ±6% of baseline | Waiting has little value |
| Insufficient history | Fewer than 30 prior observations | No claim |

The misleading test runs before the drop test on purpose. A promo can sit 5% below a baseline *because* the reference was raised; calling it genuine would be wrong.

### Threshold choices

- **6%** is above typical weekly noise (±1–2%) and below a real shelf cut (8–15%). Lowering it to 3% raised false "genuine" flags on ordinary weekly variation.
- **50% persistence over 14 days** separates a sustained price change from a 3-day flash sale.
- **8% reference inflation** is the tolerance for ordinary MRP drift; a 15%+ gap between displayed discount and real movement is the signature of a fake markdown.

### Measured performance

| Metric | Result | Reading |
| --- | --- | --- |
| Misleading-promo recall | 5/6 (83%) | One miss is a fake discount that ended before the snapshot |
| Genuine cut, started in last 30 days | 3/7 (43%) | Misses are 2–5% cuts, below the 6% floor |
| Genuine cut, started earlier | 7/53 (13%) | Correct: the cut is the new normal by then |

The low third number is not a defect. Scoring a two-month-old cut as "missed" would punish the detector for being right.

## 5. Inflation

For each SKU over the last 120 days:

1. For each day, take the **75th percentile of unit prices** across platforms that stock it.
2. Regress `log(price)` on days since the window start.
3. Annualise: `exp(slope × 365) − 1`.
4. Category inflation is the median across SKUs in that category.

**Why not the median price.** The median sits inside promo pricing. Measured against the generator's true trend, the median read inflation as broadly negative (staples +6.4% instead of +8.8%, personal care −5.9% instead of +3.5%). A high quantile reads the shelf price, not the deal price:

| Estimator | Mean absolute error vs true inflation |
| --- | --- |
| Daily median (q=0.50) | 5.40 pp |
| q=0.60 | 3.73 pp |
| **q=0.75** | **2.55 pp** |
| q=0.90 | 2.79 pp |

q=0.90 starts to pick up anomalies, so q=0.75 is used.

## 6. Anomalies

Robust z-score on log unit price, against a trailing 30-day median and MAD:

```
z = 0.6745 × (log(price) − median_30) / MAD_30
anomaly = |z| > 3.5 and |pct_vs_baseline| > 10%
```

The MAD makes a single supply-shock spike (milk +60% for two days) not inflate its own scale. The 10% move condition stops statistically large but practically tiny changes from alerting.

## 7. Landed cost

```
landed = shelf_price × qty
       + delivery_fee          (0 if goods ≥ free_delivery_above)
       + platform_fee
       − min(coupon_pct × goods, coupon_cap)
```

- If goods are below `min_order`, the listing is marked `below_minimum` and keeps a gap amount. It is not silently treated as purchasable.
- GST is **not** added: Indian retail prices are MRP, tax-inclusive. The rate is stored per category for analysis.
- Basket ranking uses complete baskets only. A platform missing an item is shown but excluded, because a partial cart is not a comparable price.

## 8. Commute

Delhi NCR, 22 working days × 2 trips.

- **Metro:** distance slabs ₹11/21/32/43/54/64 (DMRC, effective 25 Aug 2025). Smart card −10%, off-peak −20%. Interchange is included in the slab, not the fare.
- **Bus:** DTC ordinary stage fares modelled at ₹10 (≤4 km), ₹15 (4–10 km), ₹25 (>10 km). The general all-route pass is ₹800/month non-AC and ₹1,000 AC.
- **Pass break-even:** `ceil(pass_price / single_fare)` trips; with 44 trips a month, the bus pass wins above 32 trips (16 days).
- **No unlimited Delhi Metro monthly pass exists.** The project does not invent one; the best published metro saving is the smart-card or off-peak discount.
- **Ride-hailing:** base + per-km + surge multiplier. Modelled, not live.
- **Own vehicle:** fuel + parking only. Depreciation, insurance and tolls are excluded, so these rows are a lower bound.

## 9. Reproducibility

- Seed `20261210`, 180 days, `numpy.random.default_rng` per listing.
- The same build produces the same CSV and SQLite files byte-for-byte in content.
- All validation prints are assertions in `scripts/build_data.py`; the build fails loudly if an invariant breaks.

## 10. Known weaknesses

- Simulated data cannot reveal real platform behaviour. The detector is tested against injected events, not the market.
- One pack per SKU; real catalogues have many near-duplicates.
- Exact matching misses legitimate cross-platform equivalents.
- Fee models ignore city, cart value, membership and customer-specific offers.
- Inflation is descriptive and short-window; a 120-day window cannot separate a genuine cost push from a long promo cycle with certainty.

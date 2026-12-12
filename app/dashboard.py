"""Commute & Grocery Price-Drop Tracker — Streamlit dashboard.

Run with:  streamlit run app/dashboard.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from src.analytics import (  # noqa: E402
    STATUS_ORDER, add_cheapest, basket_comparison, build_alerts, build_snapshot,
    category_inflation, default_basket, inflation_by_product, monthly_spend_trend,
    price_history_for_product, recommend,
)
from src.commute import (  # noqa: E402
    commute_trend, fare_inflation, mode_comparison, pass_analysis, recommendation,
)
from src.config import AS_OF, CATEGORY_LABELS, DB_PATH, IMAGE_DIR, WORKING_DAYS_PER_MONTH  # noqa: E402
from src.db import build_sqlite, connect, data_sources, load_core, write_csvs  # noqa: E402
from src.normalization import unit_label  # noqa: E402

st.set_page_config(
    page_title="CompareKart · Commute & Grocery Tracker",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="auto",
)

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.block-container { padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1280px; }
h1, h2, h3 { letter-spacing: -0.02em; }
.hero {
  background: linear-gradient(120deg, #0B1F33 0%, #123C5A 55%, #0E6B5C 100%);
  color: #F6FBFF; border-radius: 18px; padding: 26px 30px 22px 30px; margin-bottom: 18px;
  box-shadow: 0 10px 28px rgba(11,31,51,.18);
}
.hero h1 { font-size: 30px; margin: 0 0 6px 0; font-weight: 800; color:#FFF; }
.hero p { margin: 0; color: #C7DCEA; font-size: 14.5px; max-width: 880px; line-height:1.5; }
.chips { margin-top: 14px; display:flex; flex-wrap:wrap; gap:8px; }
.chip { background: rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.18);
  padding: 4px 10px; border-radius: 999px; font-size: 12px; color:#E8F4FF; }
.metric-card { background:#FFFFFF; border:1px solid #E4EAF0; border-radius:14px; padding:14px 16px;
  box-shadow: 0 2px 8px rgba(16,42,67,.04); height:100%; }
.metric-label { font-size: 12px; color:#5C6B7A; font-weight:600; text-transform:uppercase; letter-spacing:.04em; }
.metric-value { font-size: 23px; font-weight:800; color:#0B1F33; margin-top:4px; line-height:1.15; }
.metric-note { font-size: 12px; color:#6B7A89; margin-top:4px; }
.pill { display:inline-block; padding:3px 9px; border-radius:999px; font-size:11.5px; font-weight:700; white-space:nowrap; }
.callout { border-radius:12px; padding:14px 16px; margin: 8px 0 14px 0; font-size:14px; line-height:1.5; }
.callout-good { background:#E7F6EE; border:1px solid #B9E4CC; color:#0C5B3B; }
.callout-warn { background:#FFF6E3; border:1px solid #F4DDA8; color:#6D4B00; }
.callout-bad  { background:#FDECEC; border:1px solid #F5C2C2; color:#8A1F1F; }
.callout-info { background:#EAF3FB; border:1px solid #C4DDF3; color:#123C5A; }
.small { color:#6B7A89; font-size:12px; }
.section-title { font-size:18px; font-weight:800; color:#0B1F33; margin: 6px 0 2px 0; }
.section-sub { color:#6B7A89; font-size:13px; margin-bottom:10px; }
div[data-testid="stSidebar"] { background: #F7F9FB; border-right:1px solid #E4EAF0; }
.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] { background:#F2F5F8; border-radius:9px 9px 0 0; padding: 8px 14px; }
.stTabs [aria-selected="true"] { background:#0B1F33 !important; color:#fff !important; }
.footer { color:#8A97A5; font-size:12px; border-top:1px solid #E4EAF0; padding-top:14px; margin-top:28px; }

/* Simulated-data notice, always visible */
.notice { display:flex; gap:8px; align-items:flex-start; background:#FFF6E3; border:1px solid #F4DDA8;
  color:#6D4B00; border-radius:10px; padding:8px 12px; font-size:12.5px; line-height:1.45; margin:0 0 14px 0; }

/* Metric cards in a grid that wraps by itself, so phones get 2 per row, not 5 tiny ones */
.metric-grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(168px, 1fr));
  gap:10px; margin: 2px 0 6px 0; }
.metric-card { min-width:0; }
.metric-value { overflow-wrap:anywhere; }

/* ---------------- Phone layout (<= 760px) ---------------- */
@media (max-width: 760px) {
  .block-container { padding-left: 0.85rem; padding-right: 0.85rem; padding-top: 0.6rem; }
  .hero { padding: 16px 16px 14px 16px; border-radius: 14px; margin-bottom: 12px; }
  .hero h1 { font-size: 21px; line-height: 1.25; }
  .hero p { font-size: 13px; }
  .chips { margin-top: 10px; gap: 6px; }
  .chip { font-size: 11px; padding: 3px 8px; }
  .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  .metric-card { padding: 10px 12px; border-radius: 12px; }
  .metric-label { font-size: 10.5px; }
  .metric-value { font-size: 18px; }
  .metric-note { font-size: 11px; }
  .section-title { font-size: 16px; }
  .section-sub { font-size: 12px; }
  .callout { padding: 11px 12px; font-size: 13px; }
  .notice { font-size: 12px; }

  /* Streamlit columns stack full width on a phone instead of squeezing 4 charts side by side */
  div[data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: 6px !important; }
  div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
  div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
    flex: 1 1 100% !important; width: 100% !important; min-width: 100% !important;
  }

  /* Tabs scroll sideways instead of wrapping into a tall block */
  .stTabs [data-baseweb="tab-list"] { overflow-x: auto; flex-wrap: nowrap; scrollbar-width: none; }
  .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar { display: none; }
  .stTabs [data-baseweb="tab"] { padding: 6px 10px; font-size: 13px; white-space: nowrap; }

  /* Tables scroll inside their own box, never the whole page */
  div[data-testid="stDataFrame"], div[data-testid="stDataFrameResizable"] { max-width: 100%; }
  h1 { font-size: 24px !important; }
  h2 { font-size: 20px !important; }
  h3, h4 { font-size: 17px !important; }
  .js-plotly-plot .plotly .modebar { display: none !important; }
}
</style>
""",
    unsafe_allow_html=True,
)

BADGE = {
    "Genuine price drop": ("#0C5B3B", "#DFF3E8"),
    "Temporary promotion": ("#6D4B00", "#FFF1D2"),
    "Misleading discount": ("#8A1F1F", "#FBE1E1"),
    "Price increase": ("#8A1F1F", "#FBE1E1"),
    "Stable": ("#41505F", "#EDF1F5"),
    "Insufficient history": ("#41505F", "#EDF1F5"),
}


def badge(status: str) -> str:
    fg, bg = BADGE.get(status, BADGE["Stable"])
    return f'<span class="pill" style="color:{fg};background:{bg}">{status}</span>'


def money(value: float, decimals: int = 0) -> str:
    return f"₹{value:,.{decimals}f}"


def signed_pct(value: float, decimals: int = 1) -> str:
    return f"{value * 100:+.{decimals}f}%"


def per_unit(unit: str) -> str:
    """Suffix used after a rupee amount, e.g. ₹834.7/L."""
    return {"g": "/kg", "ml": "/L", "count": "/piece"}[unit]


def metric_card(label: str, value: str, note: str = "", color: str = "#0B1F33") -> str:
    return (
        f'<div class="metric-card"><div class="metric-label">{label}</div>'
        f'<div class="metric-value" style="color:{color}">{value}</div>'
        f'<div class="metric-note">{note}</div></div>'
    )


def metric_row(cards: list[tuple]) -> None:
    """Render metric cards in one wrapping grid.

    A grid reflows on its own: five cards become two per row on a phone without
    any client-side width check. Each card is (label, value, note) or
    (label, value, note, colour).
    """
    cells = [metric_card(*card) for card in cards]
    st.markdown(f'<div class="metric-grid">{"".join(cells)}</div>', unsafe_allow_html=True)


PLOT_CONFIG = {"displayModeBar": False, "responsive": True, "scrollZoom": False}


def chart(fig, height: int = 350, show_legend: bool = True) -> None:
    """Plotly chart with the toolbar off, because it covers a phone screen."""
    st.plotly_chart(style_fig(fig, height, show_legend), width="stretch", config=PLOT_CONFIG)


def section(title: str, sub: str = "") -> None:
    st.markdown(f'<div class="section-title">{title}</div><div class="section-sub">{sub}</div>', unsafe_allow_html=True)


def style_fig(fig, height: int = 350, show_legend: bool = True):
    fig.update_layout(
        template="plotly_white", height=height,
        margin=dict(l=8, r=8, t=42, b=8),
        font=dict(family="Inter, sans-serif", size=12, color="#2B3A48"),
        title=dict(font=dict(size=14, color="#0B1F33")),
        legend=dict(orientation="h", yanchor="bottom", y=-0.28, x=0, font=dict(size=11)),
        showlegend=show_legend,
        hoverlabel=dict(bgcolor="white", font_size=12),
    )
    fig.update_xaxes(showgrid=False, title=None)
    fig.update_yaxes(gridcolor="#EDF1F5", zeroline=False, title=None)
    return fig


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def ensure_database() -> None:
    if DB_PATH.exists():
        return
    from src.synthetic_data import build_all

    datasets = build_all()
    datasets["data_sources"] = data_sources()
    write_csvs(datasets)
    build_sqlite(datasets)


@st.cache_data(show_spinner="Building price snapshots and baselines…")
def load_bundle() -> dict:
    ensure_database()
    conn = connect()
    data = load_core(conn)
    conn.close()

    snapshot = add_cheapest(
        build_snapshot(data["price_history"], data["listings"], data["products"], data["platforms"])
    )
    inflation = inflation_by_product(data["price_history"], data["listings"], data["products"])
    basket = default_basket(data["products"])
    data.update(
        snapshot=snapshot,
        alerts=build_alerts(snapshot),
        inflation=inflation,
        cat_inflation=category_inflation(inflation),
        basket=basket,
        basket_compare=basket_comparison(snapshot, basket, data["platforms"]),
        monthly=monthly_spend_trend(data["price_history"], data["listings"], data["products"], basket),
    )
    return data


bundle = load_bundle()
snapshot = bundle["snapshot"]
platforms = bundle["platforms"]
products = bundle["products"]
cat_inflation = bundle["cat_inflation"]
monthly = bundle["monthly"]
basket_compare = bundle["basket_compare"]
alerts = bundle["alerts"]

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🛒 CompareKart")
    st.caption("Commute & grocery price intelligence")
    page = st.radio(
        "Navigate",
        ["Overview", "Product explorer", "Basket & savings", "Commute", "Methodology & data"],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("**Coverage**")
    st.caption(
        f"{len(products)} SKUs · {len(platforms)} platforms  \n"
        f"{bundle['price_history']['date'].min():%d %b %Y} – {AS_OF:%d %b %Y}  \n"
        f"INR (₹) · Delhi NCR commute"
    )
    st.divider()
    st.markdown("**Data status**")
    st.markdown(
        '<span class="pill" style="color:#6D4B00;background:#FFF1D2">All product prices are simulated</span>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Fee rules are modelled. Metro and bus fares follow published DMRC/DTC tariffs. "
        "No platform is scraped and no live API is implied."
    )
    st.divider()
    st.caption("Seed 20261210 · reproducible dataset")

# ---------------------------------------------------------------------------
# Overview
# ---------------------------------------------------------------------------
def render_overview() -> None:
    genuine = snapshot[snapshot["status"] == "Genuine price drop"]
    cheapest_basket = basket_compare[basket_compare["complete"]].iloc[0] if basket_compare["complete"].any() else None
    latest_month = monthly.iloc[-1] if not monthly.empty else None
    prev_month = monthly.iloc[-2] if len(monthly) > 1 else None
    metro_saving = recommendation(
        mode_comparison(bundle["commute_routes"].iloc[0].to_dict(), surge=1.2)
    )

    st.markdown(
        f"""
        <div class="hero">
          <h1>CompareKart</h1>
          <p>Commute &amp; grocery price-drop tracker. Track what a household actually pays across 12 Indian platforms, tell a real price cut from a
          promotional illusion, and compare daily commute modes on published fares. All product prices are
          synthetic and clearly labelled; metro and bus tariffs follow official published slabs.</p>
          <div class="chips">
            <span class="chip">12 platforms</span><span class="chip">{len(products)} products</span>
            <span class="chip">180 days of daily prices</span><span class="chip">₹ INR</span>
            <span class="chip">Delhi NCR commute</span><span class="chip">Simulated · reproducible</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cards = [
        ("Genuine drops", f"{genuine['product_id'].nunique()}",
         "products below a stable 90-day baseline", "#0C5B3B"),
        ("Cheapest basket", money(cheapest_basket["total"]) if cheapest_basket is not None else "—",
         cheapest_basket["platform"] if cheapest_basket is not None else "no complete basket", "#0B1F33"),
        ("Basket saving", money(cheapest_basket["saving_vs_worst"]) if cheapest_basket is not None else "—",
         "vs the costliest complete platform", "#0E6B5C"),
        ("Grocery inflation", signed_pct(float(np.median(bundle["inflation"]["annualised_inflation"]))),
         "median basket SKU, annualised", "#8A4B00"),
        ("Metro vs cab", money(metro_saving["monthly_saving"]) + "/mo",
         f"on {bundle['commute_routes'].iloc[0]['origin']} → CP", "#123C5A"),
    ]
    metric_row(cards)

    st.write("")
    left, right = st.columns([1, 1.15])
    with left:
        section("Category inflation", "Annualised trend of the 75th-percentile unit price, last 120 days")
        ci = cat_inflation.sort_values("annualised_inflation")
        ci["label"] = ci["category"].map(CATEGORY_LABELS)
        fig = px.bar(
            ci, x="annualised_inflation", y="label", orientation="h",
            labels={"annualised_inflation": "Annualised inflation", "label": ""},
        )
        fig.update_traces(
            marker_color=[
                "#0E6B5C" if v <= 0.03 else "#D9A21B" if v <= 0.07 else "#C7524A"
                for v in ci["annualised_inflation"]
            ]
        )
        fig.update_xaxes(tickformat=".1%", gridcolor="#EDF1F5")
        chart(fig, 320, False)
    with right:
        section("Monthly basket spend", "Cheapest complete platform vs the costliest, same 10-SKU basket")
        if not monthly.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=monthly["month"], y=monthly["worst_spend"], name="Costliest platform",
                                     line=dict(color="#D96C5F", width=2, dash="dot"), mode="lines+markers"))
            fig.add_trace(go.Scatter(x=monthly["month"], y=monthly["spend"], name="Cheapest platform",
                                     line=dict(color="#0E6B5C", width=3), mode="lines+markers",
                                     fill="tonexty", fillcolor="rgba(14,107,92,.08)"))
            fig.update_yaxes(tickprefix="₹", tickformat=",.0f")
            chart(fig, 320)
        if monthly.empty:
            st.info("No complete basket month found.")

    st.write("")
    left, right = st.columns([1.35, 1])
    with left:
        section("Real drops worth acting on", "Price is ≥6% below a stable 90-day baseline and the reference price is not inflated")
        g = (
            snapshot[snapshot["status"] == "Genuine price drop"]
            .sort_values("pct_vs_baseline")
            .drop_duplicates("product_id")
            .head(8)
        )
        if g.empty:
            st.info("No genuine drops in today's snapshot.")
        else:
            view = pd.DataFrame({
                "Product": g["brand"] + " " + g["product_name"],
                "Pack": g["pack_size"],
                "Platform": g["name"],
                "Price": g["price"].map(lambda v: money(v, 0)),
                "90-day baseline": g["baseline_90"].map(lambda v: money(v, 0)) + "/" + g["unit"].map(unit_label).str.replace("₹/", ""),
                "Drop": g["pct_vs_baseline"].map(signed_pct),
                "Unit price": g["unit_price"].map(lambda v: money(v, 1)),
            })
            st.dataframe(view, hide_index=True, width="stretch", height=300)
    with right:
        section("Promo traps", "Displayed discount built on an inflated reference price")
        m = snapshot[snapshot["status"] == "Misleading discount"].drop_duplicates("product_id").head(5)
        if m.empty:
            st.info("No misleading discounts today.")
        for row in m.to_dict("records"):
            st.markdown(
                f'<div class="callout callout-bad"><b>{row["brand"]} {row["product_name"]}</b> · {row["pack_size"]}<br>'
                f'{row["name"]} shows {row["displayed_discount"] * 100:.0f}% off, but its reference price is '
                f'{row["reference_inflation"] * 100:+.0f}% above normal and the shelf price is '
                f'{row["pct_vs_baseline"] * 100:+.1f}% vs the 90-day baseline.</div>',
                unsafe_allow_html=True,
            )

    section("Tomorrow's shopping list", "Generated from the current snapshot, not from live prices")
    rows = []
    for product_id, group in snapshot.groupby("product_id"):
        usable = group[group["in_stock"] & ~group["below_minimum"]]
        if usable.empty:
            continue
        rows.append(recommend(usable))
    for text in rows[:4]:
        st.markdown(f'<div class="callout callout-info">› {text}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Product explorer
# ---------------------------------------------------------------------------
def render_products() -> None:
    section("Product explorer", "Search one SKU and compare the same pack across every platform that lists it")
    f1, f2, f3 = st.columns([1.6, 1, 1])
    with f1:
        query = st.text_input("Search product or brand", placeholder="Try “oil”, “Amul”, “detergent”…")
    with f2:
        categories = ["All"] + sorted(products["category"].unique())
        category = st.selectbox("Category", categories, format_func=lambda c: "All categories" if c == "All" else CATEGORY_LABELS[c])
    with f3:
        sort_mode = st.selectbox("Sort products by", ["Biggest genuine drop", "Biggest inflation", "Name"])

    pool = products.copy()
    if query:
        hay = (pool["brand"] + " " + pool["product_name"] + " " + pool["variant"]).str.lower()
        pool = pool[hay.str.contains(query.lower().strip(), regex=False)]
    if category != "All":
        pool = pool[pool["category"] == category]
    if pool.empty:
        st.warning("No product matches that search.")
        return

    latest = snapshot[snapshot["date"] == snapshot["date"].max()]
    drop_map = latest.groupby("product_id")["pct_vs_baseline"].min()
    infl_map = bundle["inflation"].set_index("product_id")["annualised_inflation"]
    if sort_mode == "Biggest genuine drop":
        pool = pool.assign(rank=pool["product_id"].map(drop_map)).sort_values("rank")
    elif sort_mode == "Biggest inflation":
        pool = pool.assign(rank=pool["product_id"].map(infl_map)).sort_values("rank", ascending=False)
    else:
        pool = pool.sort_values(["brand", "product_name"])

    labels = {
        row["product_id"]: f'{row["brand"]} · {row["product_name"]} · {row["pack_size"]}'
        for _, row in pool.iterrows()
    }
    product_id = st.selectbox("Product", list(labels), format_func=lambda pid: labels[pid])
    rows = snapshot[snapshot["product_id"] == product_id].copy()
    product = products[products["product_id"] == product_id].iloc[0]
    cheapest = rows[rows["is_cheapest"]].iloc[0] if rows["is_cheapest"].any() else rows.sort_values("landed").iloc[0]
    unit = product["unit"]

    st.markdown(
        f'<div class="callout callout-info"><b>{product["brand"]} {product["product_name"]}</b> · '
        f'{product["variant"]} · {product["pack_size"]} · MRP {money(product["mrp"])} · '
        f'category {CATEGORY_LABELS[product["category"]]}<br>'
        f'<span class="small">SKU key {product["sku_key"]} · unit basis {unit_label(unit)} · '
        f'synthetic barcode {product["barcode"]} (not scannable)</span></div>',
        unsafe_allow_html=True,
    )

    delta = cheapest["pct_vs_baseline"]
    cards = [
        ("Best landed cost", money(cheapest["landed"], 0), f"on {cheapest['name']}"),
        ("Shelf price", money(cheapest["price"], 0), f"{money(cheapest['unit_price'], 1)}{per_unit(unit)}"),
        ("vs 90-day baseline", signed_pct(delta), "green means a real drop" if delta < 0 else "at or above normal"),
        ("Saving vs costliest", money(cheapest["saving_vs_worst"], 0),
         f"{(cheapest['saving_vs_worst_pct'] * 100):.0f}% between platforms"),
    ]
    metric_row(cards)

    st.write("")
    tabs = st.tabs(["Compare platforms", "Price history", "Alerts & recommendation"])

    with tabs[0]:
        section("Same product, different checkouts", "Delivery, platform fee, coupon and minimum order included")
        qty = st.number_input("Quantity (packs)", min_value=1, max_value=20, value=1, step=1)
        view = rows.sort_values("landed").copy()
        view["unit_display"] = view["unit_price"].map(lambda v: money(v, 1))
        view["landed_display"] = (view["landed"] * qty).round(0)
        view["delta_display"] = view["pct_vs_baseline"].map(signed_pct)
        view["stock"] = np.where(view["in_stock"], "In stock", "Out of stock")
        view["min_note"] = np.where(view["below_minimum"], "Min order gap " + view["landed_gap"].map(lambda v: money(v)), "")
        table = pd.DataFrame({
            "Platform": view["name"],
            "Shelf": view["price"].map(lambda v: money(v, 0)),
            "Unit price": view["unit_display"] + per_unit(unit),
            "Fees": view["delivery_fee"].map(lambda v: money(v, 0)) + " + "
                    + view["platform_fee"].map(lambda v: money(v, 0)),
            "vs 90-day": view["delta_display"],
            "Checkout": view["landed_display"].map(lambda v: money(v, 0)),
            "Status": view["status"].map(lambda s: {
                "Genuine price drop": "🟢 Genuine drop",
                "Temporary promotion": "🟡 Temporary promo",
                "Misleading discount": "🔴 Inflated reference",
                "Price increase": "🔴 Price increase",
                "Stable": "⚪ Stable",
            }.get(s, s)),
            "Stock": view["stock"],
            "Note": view["min_note"],
        })
        st.dataframe(table, hide_index=True, width="stretch",
                     column_config={"Status": st.column_config.Column(width="medium")})
        st.caption("Fees = delivery + platform fee. On a phone, scroll the table sideways to see every column.")

        chart_df = rows.sort_values("landed").copy()
        chart_df["label"] = chart_df["name"] + np.where(chart_df["below_minimum"], " ⚠", "")
        fig = px.bar(
            chart_df, x="landed", y="label", orientation="h",
            color="status", color_discrete_map={
                "Genuine price drop": "#0E7B4F", "Temporary promotion": "#D9A21B",
                "Misleading discount": "#C7524A", "Price increase": "#C7524A", "Stable": "#7D93A8",
                "Insufficient history": "#B7C3CE",
            },
            text=chart_df["landed"].map(lambda v: money(v, 0)),
            labels={"landed": "Landed cost for one pack (₹)", "label": "", "status": "Price status"},
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_xaxes(tickprefix="₹")
        chart(fig, 330)
        st.caption(
            f"Checkout = shelf price × {qty} + delivery + platform fee − coupon. Minimum order "
            f"{money(cheapest['min_order'])} is enforced, not ignored."
        )

    with tabs[1]:
        section("180 days of unit price", f"Normalised to {unit_label(unit)} so packs of different sizes stay comparable")
        hist = price_history_for_product(bundle["price_history"], bundle["listings"], bundle["products"], product_id)
        hist = hist.merge(platforms[["platform_id", "name"]], on="platform_id", how="left")
        metric = st.radio("Show", ["Unit price", "Pack price"], horizontal=True, label_visibility="collapsed")
        ycol = "unit_price" if metric == "Unit price" else "price"
        fig = px.line(hist, x="date", y=ycol, color="name",
                      labels={"date": "", ycol: "Unit price (₹)" if metric == "Unit price" else "Pack price (₹)", "name": "Platform"})
        fig.update_traces(line=dict(width=1.4), opacity=0.55)
        daily_median = hist.groupby("date")[ycol].median().reset_index()
        fig.add_trace(go.Scatter(x=daily_median["date"], y=daily_median[ycol], name="Daily median",
                                 line=dict(color="#0B1F33", width=3)))
        median_series = daily_median[ycol].rolling(30, min_periods=10).median()
        fig.add_trace(go.Scatter(x=daily_median["date"], y=median_series, name="30-day median",
                                 line=dict(color="#C7524A", width=2, dash="dash")))
        fig.update_yaxes(tickprefix="₹")
        chart(fig, 400)
        st.caption(
            "Reference prices are what the platform displays as the struck-through MRP. A big gap between "
            "the displayed discount and the 90-day baseline is the signature of a misleading promotion."
        )

    with tabs[2]:
        section("What to do with this price")
        usable = rows[rows["in_stock"] & ~rows["below_minimum"]]
        if usable.empty:
            st.warning("No usable listing for this product today.")
        else:
            st.markdown(f'<div class="callout callout-good">{recommend(usable)}</div>', unsafe_allow_html=True)
        status_counts = rows["status"].value_counts()
        for status in STATUS_ORDER:
            if status_counts.get(status, 0):
                st.markdown(f'{badge(status)} &nbsp; {status_counts[status]} listing(s)', unsafe_allow_html=True)
        prod_alerts = alerts[alerts["product_id"] == product_id]
        if not prod_alerts.empty:
            st.markdown("#### Alerts")
            for row in prod_alerts.head(6).to_dict("records"):
                kind = "callout-bad" if row["status"] in ("Misleading discount", "Price increase") else "callout-warn"
                st.markdown(
                    f'<div class="callout {kind}"><b>{row["name"]}</b> · {row["alert"]}<br>'
                    f'<span class="small">{row["detail"]}</span></div>',
                    unsafe_allow_html=True,
                )
        st.caption("Alerts are computed from the latest snapshot; no email or push integration is wired up.")


# ---------------------------------------------------------------------------
# Basket
# ---------------------------------------------------------------------------
def render_basket() -> None:
    section("Basket & savings", "A 10-SKU monthly basket for a small urban household · edit quantities to test scenarios")
    basket_df = pd.DataFrame(bundle["basket"])[["product_id", "brand", "product_name", "pack_size", "qty"]]
    # One "Item" column keeps the editable qty column on screen on a phone.
    basket_df["item"] = basket_df["brand"] + " " + basket_df["product_name"]
    edited = st.data_editor(
        basket_df[["product_id", "item", "qty", "pack_size"]], hide_index=True, width="stretch",
        column_config={
            "product_id": None,
            "item": st.column_config.TextColumn("Item", width="medium"),
            "pack_size": st.column_config.TextColumn("Pack", width="small"),
            "qty": st.column_config.NumberColumn("Packs / month", min_value=0, max_value=60, step=1,
                                                 width="small"),
        },
        disabled=["item", "pack_size"],
        key="basket_editor_v2",
    )
    st.caption("Change the Packs / month numbers to test a different basket. On a phone, scroll the table sideways for the Pack column.")
    basket = edited[edited["qty"] > 0].to_dict("records")
    if not basket:
        st.warning("Add at least one item.")
        return

    comparison = basket_comparison(snapshot, basket, platforms)
    complete = comparison[comparison["complete"]]
    if complete.empty:
        st.error("No platform carries every item in this basket. Reduce the basket or accept a split shop.")
        st.dataframe(comparison, hide_index=True, width="stretch")
        return
    best = complete.iloc[0]
    worst = complete.iloc[-1]

    cards = [
        ("Cheapest complete basket", money(best["total"]), f"{best['platform']} · {best['items_found']} items"),
        ("Monthly saving", money(best["saving_vs_worst"]), f"vs {worst['platform']} at {money(worst['total'])}"),
        ("Annual saving", money(best["saving_vs_worst"] * 12), "same basket every month"),
        ("Items in basket", str(len(basket)), "one pack each unless edited"),
    ]
    metric_row(cards)

    st.write("")
    left, right = st.columns([1.1, 1])
    with left:
        section("Checkout cost by platform", "Complete baskets only; an assortment gap is not a price")
        fig = px.bar(
            complete.sort_values("total"), x="total", y="platform", orientation="h",
            text=complete.sort_values("total")["total"].map(lambda v: money(v)),
            labels={"total": "Monthly basket cost (₹)", "platform": ""},
        )
        fig.update_traces(textposition="outside", cliponaxis=False, marker_color="#0E6B5C")
        fig.update_xaxes(tickprefix="₹")
        chart(fig, max(280, 34 * len(complete)), False)

        disp = comparison.copy()
        disp["goods_disp"] = disp["goods"].map(lambda v: money(v))
        disp["total_disp"] = disp["total"].map(lambda v: money(v))
        disp["coupon_disp"] = disp["coupon"].map(lambda v: "−" + money(v))
        disp["coverage"] = disp["items_found"].astype(str) + "/" + str(len(basket))
        table = pd.DataFrame({
            "Platform": disp["platform"], "Channel": disp["channel"].str.replace("_", " "),
            "Goods": disp["goods_disp"], "Delivery": disp["delivery"].map(lambda v: money(v)),
            "Fee": disp["platform_fee"].map(lambda v: money(v)), "Coupon": disp["coupon_disp"],
            "Total": disp["total_disp"], "Coverage": disp["coverage"],
        })
        st.dataframe(table, hide_index=True, width="stretch", height=300)
        st.caption("A platform that misses an item is shown but excluded from the ranking, because a partial cart is not a price.")

    with right:
        section("Monthly spend trend", "Cheapest complete basket per month, same items")
        if not monthly.empty:
            fig = go.Figure()
            fig.add_trace(go.Bar(x=monthly["month"], y=monthly["spend"], name="Cheapest platform",
                                 marker_color="#0E6B5C"))
            fig.add_trace(go.Scatter(x=monthly["month"], y=monthly["worst_spend"], name="Costliest platform",
                                     mode="lines+markers", line=dict(color="#C7524A", width=2, dash="dot")))
            fig.update_yaxes(tickprefix="₹", tickformat=",.0f")
            chart(fig, 300)
        if len(monthly) > 2:
            change = monthly["spend"].iloc[-1] / monthly["spend"].iloc[-3] - 1
            st.markdown(
                f'<div class="callout callout-info">Basket spend moved <b>{signed_pct(change)}</b> over the last two months. '
                "A change can come from shelf inflation, a platform promo, or a different cheapest platform.</div>",
                unsafe_allow_html=True,
            )
        section("Inflation by shelf", "Annualised, median SKU; high inflation changes the pack you should buy")
        ci = cat_inflation.sort_values("annualised_inflation", ascending=False)
        ci["Shelf"] = ci["category"].map(CATEGORY_LABELS)
        st.dataframe(
            pd.DataFrame({
                "Shelf": ci["Shelf"],
                "Annualised": ci["annualised_inflation"].map(lambda v: signed_pct(v)),
                "Products": ci["products"],
            }),
            hide_index=True, width="stretch",
        )

    section("Where this basket leaks money", "Three findings from the current snapshot")
    leaks = []
    misleading = snapshot[snapshot["status"] == "Misleading discount"].head(1)
    if not misleading.empty:
        r = misleading.iloc[0]
        leaks.append(f"{r['name']} advertises {r['displayed_discount'] * 100:.0f}% off {r['brand']} {r['product_name']}, "
                     f"but the reference price is {r['reference_inflation'] * 100:+.0f}% above its own 90-day norm.")
    cheapest_item = best["platform"]
    leaks.append(f"A single-platform shop at {cheapest_item} costs {money(best['total'])} this month; "
                 f"the costliest complete platform costs {money(worst['total'])}.")
    if not cat_inflation.empty:
        top = cat_inflation.sort_values("annualised_inflation").iloc[-1]
        leaks.append(f"{CATEGORY_LABELS[top['category']]} inflation is {signed_pct(top['annualised_inflation'])} a year; "
                     f"review pack sizes before the next monthly order.")
    for text in leaks:
        st.markdown(f'<div class="callout callout-warn">› {text}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Commute
# ---------------------------------------------------------------------------
def render_commute() -> None:
    section("Commute fare comparison", "Delhi NCR routes · published metro/bus tariffs and modelled ride-hailing")
    routes = bundle["commute_routes"]
    labels = {r["route_id"]: f'{r["origin"]} → {r["destination"]} ({r["distance_km"]:.0f} km)' for _, r in routes.iterrows()}
    c1, c2 = st.columns([2, 1])
    with c1:
        route_id = st.selectbox("Route", list(labels), format_func=lambda rid: labels[rid])
    with c2:
        surge = st.slider("Cab surge assumption", 1.0, 2.0, 1.2, 0.05)

    route = routes[routes["route_id"] == route_id].iloc[0].to_dict()
    options = mode_comparison(route, surge=surge)
    rec = recommendation(options)
    passes = pass_analysis(options)

    cards = [
        ("Best public option", rec["best_public_mode"], money(rec["public_fare"], 0) + " per trip"),
        ("Monthly public cost", money(rec["public_monthly"]), f"{WORKING_DAYS_PER_MONTH} round trips"),
        ("Monthly cab cost", money(rec["cab_monthly"]), f"at surge {surge:.2f}"),
        ("Saving by switching", money(rec["monthly_saving"]), f"{money(rec['annual_saving'])} a year"),
    ]
    metric_row(cards)

    st.write("")
    left, right = st.columns([1.15, 1])
    with left:
        section("Mode comparison", "One-way fare, time and monthly cost")
        view = options.copy()
        view["Fare"] = view["fare"].map(lambda v: money(v, 1))
        view["Per km"] = view["cost_per_km"].map(lambda v: money(v, 1))
        view["Monthly"] = view["monthly_with_pass"].map(lambda v: money(v, 0))
        view["Time"] = view["minutes"].astype(str) + " min"
        table = pd.DataFrame({
            "Mode": view["mode"], "Fare": view["Fare"], "₹/km": view["Per km"],
            "Time": view["Time"], "Monthly (44 trips)": view["Monthly"], "Source": view["source"],
        })
        st.dataframe(table, hide_index=True, width="stretch", height=340)
        st.caption("Monthly uses 22 working days × 2 trips. Ride-hailing is a transparent model, not live Uber/Ola pricing.")

    with right:
        section("Cost per kilometre", "The distance view makes short cab trips look expensive")
        fig = px.bar(options.sort_values("cost_per_km"), x="cost_per_km", y="mode", orientation="h",
                     color="category",
                     color_discrete_map={"public_transport": "#0E6B5C", "intermediate": "#D9A21B",
                                         "ride_hailing": "#C7524A", "private": "#7D93A8"},
                     labels={"cost_per_km": "₹ per km", "mode": "", "category": "Type"})
        fig.update_xaxes(tickprefix="₹")
        chart(fig, 340)

    left, right = st.columns([1, 1])
    with left:
        section("Monthly pass break-even", "Only real pass products are priced; no invented pass")
        if passes.empty:
            st.info("No pass is offered on this route's modes.")
        else:
            pv = passes.copy()
            pv["Pass"] = pv["pass_name"]
            pv["Price"] = pv["pass_price"].map(lambda v: money(v, 0))
            pv["Per trip"] = pv["pay_per_trip"].map(lambda v: money(v, 0))
            pv["With pass"] = pv["monthly_with_pass"].map(lambda v: money(v, 0))
            pv["Break-even"] = pv["break_even_trips"].astype(str) + " trips (" + pv["break_even_days"].astype(str) + " days)"
            pv["Verdict"] = pv["cheaper"].map({True: "Pass wins", False: "Pay per trip"})
            st.dataframe(pv[["mode", "Pass", "Price", "Per trip", "With pass", "Break-even", "Verdict"]],
                         hide_index=True, width="stretch")
            st.caption("DTC general all-route pass: ₹800 non-AC / ₹1,000 AC. Delhi Metro has no unlimited monthly pass; "
                       "its best published saving is the 10% smart-card or 20% off-peak discount.")
    with right:
        section("Fare trend, last 6 months", "Metro and bus tariffs are flat inside this window")
        trend = commute_trend(bundle["commute_history"], route_id)
        fig = go.Figure()
        for col, label, color in [
            ("metro", "Metro (QR)", "#0E6B5C"), ("bus", "DTC bus", "#123C5A"),
            ("cab", "App cab", "#C7524A"), ("bike_taxi", "Bike taxi", "#D9A21B"),
        ]:
            fig.add_trace(go.Scatter(x=trend["month"], y=trend[col], name=label, mode="lines+markers",
                                     line=dict(color=color, width=2)))
        fig.update_yaxes(tickprefix="₹", tickformat=",.0f")
        chart(fig, 300)
        st.caption("Cab cost varies with the daily surge draw. Metro and bus stay constant because their last revision "
                   "was before this dataset window.")

    section("What the numbers say")
    st.markdown(
        f'<div class="callout callout-good"><b>Switch to {rec["best_public_mode"]}</b> and keep '
        f'{money(rec["annual_saving"])} a year, at the cost of {rec["extra_minutes"]} extra minutes each way. '
        f'That is {rec["saving_pct"] * 100:.0f}% below the monthly cab estimate.</div>',
        unsafe_allow_html=True,
    )
    fi = fare_inflation(bundle["commute_history"], route_id)
    if not fi.empty:
        top = fi.iloc[0]
        st.markdown(
            f'<div class="callout callout-info">Over 180 days, <b>{top["mode"].replace("_", " ")}</b> moved '
            f'{top["change_pct"]:+.1f}% between its first and last 30 days. Fares are measured, not assumed flat.</div>',
            unsafe_allow_html=True,
        )
    with st.expander("Tariff assumptions and sources"):
        st.markdown(
            "- **Delhi Metro:** distance slabs ₹11/21/32/43/54/64 (effective 25 Aug 2025), 10% smart-card discount, "
            "20% off-peak discount. Source: DMRC fare page.\n"
            "- **DTC bus:** stage fares modelled at ₹10 (≤4 km), ₹15 (4–10 km), ₹25 (>10 km); general all-route pass ₹800 non-AC.\n"
            "- **Auto, bike taxi, cab:** base + per-km + surge. These are modelled estimates, not live quotes.\n"
            "- **Own car / two-wheeler:** fuel plus parking only. Depreciation, insurance and tolls are excluded."
        )


# ---------------------------------------------------------------------------
# Methodology
# ---------------------------------------------------------------------------
def render_methodology() -> None:
    section("Methodology & data", "What is measured, what is modelled, and what this project does not claim")
    st.markdown(
        """
<div class="callout callout-warn"><b>Data provenance.</b> Every product price in this app is generated by a seeded
simulator and labelled <code>simulated</code>. The fee rules, ride-hailing fares and bus stage fares are models.
Delhi Metro slabs and DTC pass prices come from published operator pages. No live platform price is shown, and no
Blinkit, Zepto, Instamart, BigBasket, JioMart, DMart, Amazon, Flipkart, Myntra, Nykaa, Netmeds or Apollo integration
is operational.</div>
        """,
        unsafe_allow_html=True,
    )

    tabs = st.tabs(["Detection methods", "Source registry", "SQL layer", "Limitations"])

    with tabs[0]:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(
                """
#### Baselines
For each listing, the daily unit price is compared with the **median of the prior 90 days**,
excluding the current day. Baselines use unit price (₹/kg, ₹/L, ₹/piece), never raw pack price,
so a 1 L pouch and a 5 L can are not confused. The current day is excluded so a drop cannot
drag its own baseline down.

#### Genuine discount test
A price is a genuine drop only when **all** of these hold:

1. Current unit price is **≥6% below** the 90-day baseline.
2. At least **50% of the last 14 days** were also below that baseline (persistence).
3. The displayed reference price is **not more than 8% above** its own 90-day norm.

A short dip with high persistence fails rule 2 and becomes a *temporary promotion*. A large
"discount" with an inflated reference fails rule 3 and becomes a *misleading discount*.
                """
            )
        with col2:
            st.markdown(
                """
#### Inflation
For each SKU, the daily **75th-percentile unit price** across platforms is regressed on time in
log space. The slope is annualised: `exp(slope × 365) − 1`. Category inflation is the median
across SKUs, so one platform's clearance does not set the shelf trend. A 120-day window reduces
one-off promo noise. The median was tested first but sat inside promo prices and read inflation
as negative; q=0.75 had the lowest error against the generator's true trend.

#### Anomalies and volatility
Anomalies use a robust z-score of log price against a trailing 30-day median/MAD
(`0.6745 × (x − median) / MAD`), flagged above 3.5 with a >10% move. Volatility is the
90-day coefficient of variation: standard deviation ÷ mean unit price.

#### Cheapest platform
The ranking uses **landed cost**: shelf price + delivery + platform fee − coupon. Coupons and
minimum orders are enforced. A platform that misses a basket item is excluded from the basket
ranking, because an incomplete cart is not a comparable price.
                """
            )
        st.markdown(
            """
#### Ground truth check
The simulator records which events it injected (`genuine_cut`, `real_promo`, `fake_discount`, `anomaly`).
The detector recovers genuine drops and inflated-reference promotions from the price series alone.
Measured on 300 seeded paths: 83% of injected misleading promotions caught (5/6), and 43% of
genuine cuts that started in the last 30 days (3/7). The misses are 2–5% cuts, below the 6%
threshold by design. See `scripts/validate_engine.py`; unit tests cover the classification rules.
            """
        )

    with tabs[1]:
        st.dataframe(
            bundle["data_sources"][["name", "type", "status", "used_for", "notes"]],
            hide_index=True, width="stretch", height=330,
        )
        st.caption("A permitted adapter (manual log, brand export, licensed feed) can replace the synthetic source "
                   "through `src/ingestion/base.py` without changing the analytics.")

    with tabs[2]:
        st.markdown(
            "SQLite views validate the snapshot and show the SQL side of the pipeline. The `v_shelf_cheapest` view "
            "uses a 90-day moving **average**, while Python analytics uses a 90-day **median**; the column name makes "
            "the difference explicit."
        )
        try:
            conn = connect()
            sql_check = pd.read_sql("SELECT * FROM v_shelf_cheapest ORDER BY pct_vs_ma90 LIMIT 8", conn)
            conn.close()
            st.dataframe(sql_check, hide_index=True, width="stretch")
        except Exception as exc:  # pragma: no cover - defensive UI
            st.warning(f"SQL view unavailable: {exc}")
        st.code(
            """SELECT product_id, listing_id, platform_id, price, pct_vs_ma90
FROM v_shelf_cheapest
ORDER BY pct_vs_ma90
LIMIT 8;""",
            language="sql",
        )

    with tabs[3]:
        st.markdown(
            """
- **Synthetic prices.** The dataset is realistic but not live. Do not cite any number as a market price.
- **One pack per SKU.** Real catalogues have many pack sizes and near-duplicate variants; the matcher here is
  exact on brand, name, variant and pack, which is safe but conservative. Fuzzy matching would need a review queue.
- **Fee models.** Delivery and platform fees change by city, cart and customer. They are configuration here.
- **Pincode effect.** Quick-commerce prices vary by dark store. This project models one serviceable area.
- **No causality.** Inflation estimates are descriptive trends, not causal claims about input costs.
- **Commute scope.** Delhi NCR only. Ride-hailing surge is modelled. Tolls, parking variance and pass eligibility
  (student, senior) are not personalised.
- **Ingestion.** No public price API exists for the quick-commerce platforms, and automated collection is restricted
  by their terms. A production build would need a commercial data licence or manual logs.
            """
        )

    st.markdown(
        f'<div class="footer">CompareKart · built with Python, Pandas, SQLite and Streamlit · '
        f'dataset ends {AS_OF:%d %b %Y} · seed 20261210 · all product prices simulated</div>',
        unsafe_allow_html=True,
    )


PAGES = {
    "Overview": render_overview,
    "Product explorer": render_products,
    "Basket & savings": render_basket,
    "Commute": render_commute,
    "Methodology & data": render_methodology,
}

st.markdown(
    '<div class="notice">⚠️ <span><b>All prices are simulated.</b> Fee rules and cab fares are models. '
    'Metro and bus fares use published DMRC/DTC tariffs. No live platform price is shown.</span></div>',
    unsafe_allow_html=True,
)
PAGES[page]()

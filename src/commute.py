"""Commute analytics: mode comparison, monthly pass break-even, fare trends."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import WORKING_DAYS_PER_MONTH
from src.synthetic_data import commute_options


def mode_comparison(route: dict, surge: float = 1.2) -> pd.DataFrame:
    return commute_options(route, surge=surge)


def pass_analysis(options: pd.DataFrame) -> pd.DataFrame:
    """Monthly pass break-even vs paying per trip.

    Only passes with a published or clearly labelled model price appear.
    Delhi Metro has no unlimited monthly pass, so none is invented for it.
    """
    rows = []
    trips = WORKING_DAYS_PER_MONTH * 2
    for row in options.to_dict("records"):
        if row["pass_price"] is None or pd.isna(row["pass_price"]):
            continue
        single = float(row["fare"])
        break_even = int(np.ceil(row["pass_price"] / single))
        rows.append(
            dict(
                mode=row["mode"], pass_name=row["pass_name"],
                pass_price=row["pass_price"], single_fare=single,
                trips_included=trips, pay_per_trip=round(single * trips, 1),
                monthly_with_pass=row["monthly_with_pass"],
                break_even_trips=break_even,
                break_even_days=int(np.ceil(break_even / 2)),
                cheaper=row["monthly_with_pass"] < single * trips,
                source=row["source"],
            )
        )
    return pd.DataFrame(rows)


def recommendation(options: pd.DataFrame) -> dict:
    public = options[options["category"] == "public_transport"].sort_values("monthly_with_pass").iloc[0]
    cab = options[options["mode"].str.startswith("App cab")].iloc[0]
    saving = float(cab["monthly_fare"] - public["monthly_with_pass"])
    return {
        "best_public_mode": public["mode"],
        "public_monthly": float(public["monthly_with_pass"]),
        "cab_monthly": float(cab["monthly_fare"]),
        "monthly_saving": saving,
        "annual_saving": saving * 12,
        "saving_pct": saving / cab["monthly_fare"] if cab["monthly_fare"] else 0.0,
        "extra_minutes": int(public["minutes"] - cab["minutes"]),
        "public_fare": float(public["fare"]),
    }


def commute_trend(history: pd.DataFrame, route_id: str) -> pd.DataFrame:
    """Monthly cost of 22 round trips for the main modes."""
    route = history[history["route_id"] == route_id].copy()
    route["month"] = route["date"].dt.to_period("M").astype(str)
    trips = WORKING_DAYS_PER_MONTH * 2
    monthly = route.groupby("month").agg(
        metro=("metro_qr", "median"), bus=("bus", "median"),
        cab=("cab", "median"), auto=("auto", "median"),
        bike_taxi=("bike_taxi", "median"), avg_surge=("surge", "mean"),
    ).reset_index()
    for col in ["metro", "bus", "cab", "auto", "bike_taxi"]:
        monthly[col] = (monthly[col] * trips).round(0)
    return monthly


def fare_inflation(history: pd.DataFrame, route_id: str) -> pd.DataFrame:
    route = history[history["route_id"] == route_id]
    rows = []
    for mode in ["metro_qr", "bus", "cab", "auto", "bike_taxi"]:
        first = route.head(30)[mode].median()
        last = route.tail(30)[mode].median()
        rows.append(
            dict(mode=mode, change_pct=(last / first - 1) * 100 if first else 0.0,
                 first_30=first, last_30=last)
        )
    return pd.DataFrame(rows).sort_values("change_pct", ascending=False)

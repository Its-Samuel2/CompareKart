"""Landed-cost maths: goods + delivery + platform fee + tax - coupon.

A low shelf price is not always the cheapest checkout. This module turns a
listing price into what the customer actually pays for a basket, and respects
minimum-order rules instead of silently ignoring them.
"""
from __future__ import annotations

from dataclasses import dataclass

from src.normalization import parse_pack, unit_price


@dataclass(frozen=True)
class CostBreakdown:
    goods: float
    delivery: float
    platform_fee: float
    coupon: float
    total: float
    below_minimum: bool
    minimum_gap: float


def landed_cost(goods_value: float, platform: dict) -> CostBreakdown:
    """Total payable at checkout for a goods value on one platform."""
    if goods_value < 0:
        raise ValueError("Goods value cannot be negative")

    below_min = goods_value < float(platform["min_order"])
    threshold = float(platform["free_delivery_above"])
    delivery = 0.0 if (threshold == 0 or goods_value >= threshold) else float(platform["delivery_fee"])
    # Coupons are usually conditional on the minimum order; apply only then.
    coupon = 0.0
    if not below_min:
        coupon = min(goods_value * float(platform["coupon_pct"]), float(platform["coupon_cap"]))
    platform_fee = 0.0 if below_min else float(platform["platform_fee"])
    total = goods_value + delivery + platform_fee - coupon
    gap = max(0.0, float(platform["min_order"]) - goods_value)
    return CostBreakdown(
        goods=round(goods_value, 2),
        delivery=round(delivery, 2),
        platform_fee=round(platform_fee, 2),
        coupon=round(coupon, 2),
        total=round(max(total, 0.0), 2),
        below_minimum=below_min,
        minimum_gap=round(gap, 2),
    )


def listing_unit_price(price: float, pack_size: str) -> float:
    pack = parse_pack(pack_size)
    return unit_price(price, pack.total_qty, pack.unit)


def basket_platform_cost(basket: list[tuple[dict, int]], platform: dict) -> dict:
    """Cost one basket on one platform.

    `basket` is a list of (product dict, quantity). A product not listed on the
    platform makes that platform incomplete, which is reported, not hidden.
    """
    goods = 0.0
    missing = []
    for product, qty in basket:
        listing_price = product.get("price")
        if listing_price is None:
            missing.append(product["product_name"])
            continue
        goods += float(listing_price) * qty
    costs = landed_cost(goods, platform)
    return {
        "platform_id": platform["platform_id"],
        "platform": platform["name"],
        "goods": costs.goods,
        "delivery": costs.delivery,
        "platform_fee": costs.platform_fee,
        "coupon": costs.coupon,
        "total": costs.total,
        "below_minimum": costs.below_minimum,
        "minimum_gap": costs.minimum_gap,
        "items_found": len(basket) - len(missing),
        "items_missing": len(missing),
        "missing_names": missing,
    }

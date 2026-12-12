"""Canonical product catalog.

Prices are realistic 2026 shelf prices in INR but are *simulated* inputs, not
live quotes. `variant` and `pack_size` are part of the matching key, so a 1 L
oil pouch is never compared with a 5 L can.
"""
from __future__ import annotations

import pandas as pd

from src.config import CATEGORY_GST
from src.normalization import normalize_sku, parse_pack

PRODUCTS = [
    dict(product_id="P001", brand="Amul", product_name="Taaza Toned Milk", variant="Toned, pouch", category="dairy", subcategory="Milk", pack_size="500 ml", mrp=28.0),
    dict(product_id="P002", brand="Amul", product_name="Gold Full Cream Milk", variant="Full cream, pouch", category="dairy", subcategory="Milk", pack_size="1 L", mrp=68.0),
    dict(product_id="P003", brand="Mother Dairy", product_name="Classic Curd", variant="Plain, cup", category="dairy", subcategory="Curd", pack_size="400 g", mrp=40.0),
    dict(product_id="P004", brand="Amul", product_name="Butter", variant="Salted, table", category="dairy", subcategory="Butter", pack_size="500 g", mrp=285.0),
    dict(product_id="P005", brand="Britannia", product_name="Whole Wheat Bread", variant="Whole wheat, loaf", category="dairy", subcategory="Bakery", pack_size="400 g", mrp=50.0),
    dict(product_id="P006", brand="Tata", product_name="Salt", variant="Iodised, free flow", category="staples", subcategory="Salt", pack_size="1 kg", mrp=28.0),
    dict(product_id="P007", brand="Aashirvaad", product_name="Select Whole Wheat Atta", variant="Select, chakki fresh", category="staples", subcategory="Flour", pack_size="5 kg", mrp=285.0),
    dict(product_id="P008", brand="Fortune", product_name="Sunlite Refined Sunflower Oil", variant="Refined, pouch", category="staples", subcategory="Cooking oil", pack_size="1 L", mrp=160.0),
    dict(product_id="P009", brand="Saffola", product_name="Gold Refined Oil", variant="Blend, bottle", category="staples", subcategory="Cooking oil", pack_size="1 L", mrp=190.0),
    dict(product_id="P010", brand="India Gate", product_name="Classic Basmati Rice", variant="Classic, aged", category="staples", subcategory="Rice", pack_size="5 kg", mrp=650.0),
    dict(product_id="P011", brand="Tata Sampann", product_name="Unpolished Toor Dal", variant="Unpolished, plain", category="staples", subcategory="Pulses", pack_size="1 kg", mrp=185.0),
    dict(product_id="P012", brand="Maggi", product_name="2-Minute Masala Noodles", variant="Masala, value pack", category="packaged", subcategory="Noodles", pack_size="12 x 70 g", mrp=168.0),
    dict(product_id="P013", brand="Kellogg's", product_name="Corn Flakes", variant="Original, carton", category="packaged", subcategory="Breakfast cereal", pack_size="475 g", mrp=210.0),
    dict(product_id="P014", brand="Haldiram's", product_name="Aloo Bhujia", variant="Aloo, namkeen", category="packaged", subcategory="Snacks", pack_size="400 g", mrp=110.0),
    dict(product_id="P015", brand="Parle", product_name="Parle-G Glucose Biscuits", variant="Glucose, family pack", category="packaged", subcategory="Biscuits", pack_size="800 g", mrp=90.0),
    dict(product_id="P016", brand="Tata Tea", product_name="Premium Leaf", variant="Premium, leaf", category="beverages", subcategory="Tea", pack_size="500 g", mrp=275.0),
    dict(product_id="P017", brand="Nescafe", product_name="Classic Instant Coffee", variant="Classic, jar", category="beverages", subcategory="Coffee", pack_size="100 g", mrp=320.0),
    dict(product_id="P018", brand="Coca-Cola", product_name="Soft Drink", variant="Original taste, bottle", category="beverages", subcategory="Soft drinks", pack_size="1.25 L", mrp=70.0),
    dict(product_id="P019", brand="Tropicana", product_name="100% Orange Juice", variant="No added sugar", category="beverages", subcategory="Juice", pack_size="1 L", mrp=120.0),
    dict(product_id="P020", brand="Red Bull", product_name="Energy Drink", variant="Original, can", category="beverages", subcategory="Energy drinks", pack_size="250 ml", mrp=125.0),
    dict(product_id="P021", brand="Dove", product_name="Cream Beauty Bathing Bar", variant="Cream, bar", category="personal_care", subcategory="Bath", pack_size="3 x 100 g", mrp=210.0),
    dict(product_id="P022", brand="Colgate", product_name="Strong Teeth Toothpaste", variant="Strong teeth, tube", category="personal_care", subcategory="Oral care", pack_size="200 g", mrp=105.0),
    dict(product_id="P023", brand="Head & Shoulders", product_name="Anti-Dandruff Shampoo", variant="Smooth & silky", category="personal_care", subcategory="Haircare", pack_size="340 ml", mrp=340.0),
    dict(product_id="P024", brand="Nivea", product_name="Nourishing Body Milk", variant="Very dry skin", category="personal_care", subcategory="Skincare", pack_size="400 ml", mrp=399.0),
    dict(product_id="P025", brand="Surf Excel", product_name="Easy Wash Detergent Powder", variant="Easy wash", category="household", subcategory="Laundry", pack_size="1 kg", mrp=130.0),
    dict(product_id="P026", brand="Vim", product_name="Dishwash Gel", variant="Lemon", category="household", subcategory="Dishwash", pack_size="750 ml", mrp=199.0),
    dict(product_id="P027", brand="Harpic", product_name="Power Plus Toilet Cleaner", variant="Original", category="household", subcategory="Home care", pack_size="1 L", mrp=210.0),
    dict(product_id="P028", brand="Dettol", product_name="Antiseptic Liquid", variant="Original", category="household", subcategory="Hygiene", pack_size="550 ml", mrp=230.0),
    dict(product_id="P029", brand="Maybelline New York", product_name="Fit Me Matte Poreless Foundation", variant="Shade 220, natural beige", category="personal_care", subcategory="Beauty", pack_size="30 ml", mrp=549.0),
    dict(product_id="P030", brand="Dolo", product_name="650 Paracetamol Tablets", variant="650 mg, strip", category="pharmacy", subcategory="Pain relief", pack_size="15 tablets", mrp=30.0),
    dict(product_id="P031", brand="Volini", product_name="Pain Relief Gel", variant="Extra strong", category="pharmacy", subcategory="Pain relief", pack_size="30 g", mrp=135.0),
    dict(product_id="P032", brand="Pampers", product_name="All Round Protection Pants", variant="Medium, 7-12 kg", category="household", subcategory="Baby care", pack_size="46 pants", mrp=799.0),
]


def build_catalog() -> pd.DataFrame:
    df = pd.DataFrame(PRODUCTS)
    packs = df["pack_size"].map(parse_pack)
    df["net_qty"] = [p.total_qty for p in packs]
    df["unit"] = [p.unit for p in packs]
    df["pack_count"] = [p.count for p in packs]
    df["gst_rate"] = df["category"].map(CATEGORY_GST)
    df["sku_key"] = [
        normalize_sku(b, n, v, s)
        for b, n, v, s in zip(df["brand"], df["product_name"], df["variant"], df["pack_size"])
    ]
    df["barcode"] = [f"890{1000000 + i}" for i in range(len(df))]  # synthetic, not scannable
    return df

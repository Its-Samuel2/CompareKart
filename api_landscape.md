# Public data landscape

This project uses no live platform data. This document records why, and what a production build would need instead. Facts were checked in December 2026.

## The short answer

There is **no public price API** for Blinkit, Zepto, Swiggy Instamart, BigBasket, JioMart, DMart Ready, Nykaa, Myntra, Netmeds or Apollo Pharmacy. Amazon and Flipkart run restricted affiliate APIs, not open price feeds. Every major platform's terms restrict automated collection.

So the project simulates prices, labels them `simulated`, and ships an adapter seam for a permitted feed. It does not scrape.

## Platform by platform

| Platform | Official developer access | Notes |
| --- | --- | --- |
| Blinkit | None public. Seller Hub for brands (`seller.blinkit.com`) covers a brand's own catalogue and ads. | No public product or price feed. Terms restrict automated collection. |
| Zepto | None public. Brand/vendor portal (`brands.zepto.co.in`). | Brand sees its own listings only, behind sign-in. |
| Swiggy Instamart | None public. Instamart partner onboarding for brands and sellers. | Partner dashboards are account-scoped. |
| BigBasket | No public price API. Affiliate partnerships exist through third-party networks. | Affiliate terms control how prices may be displayed and refreshed. |
| JioMart | No public API; seller panel for own listings. | — |
| DMart Ready | No public API. | Store and pincode coverage vary. |
| Amazon India | Product Advertising API 5.0 is deprecated; the **Creators API** replaces it and needs 10 qualifying sales in 30 days. SP-API is seller-only. | Amazon's Conditions of Use grant a personal, non-commercial licence; commercial reuse is excluded. |
| Flipkart | **Affiliate API 1.0** for registered affiliates: category feeds, delta feeds, keyword search, product lookup. 500 products per request, 20 requests/second, feed URLs valid 10 hours. | Documentation is still published but release notes date from 2016; confirm that new affiliates are accepted and data is current. Product records include MRP, selling price, discount and an in-stock flag. |
| Nykaa | No public API. Affiliate links via partner networks. | — |
| Myntra | No public API. Affiliate programme only. | — |
| Netmeds / Apollo | No public API. | Pharmacy pricing also has regulatory constraints on display. |

## Third-party data vendors

Paid vendors offer cross-platform price and stock feeds, including quick-commerce:

- Crawlify.ai — managed price monitoring for Blinkit, Zepto and Instamart: https://www.crawlify.ai/platforms/quick-commerce-india
- QuickCommerceMap — API/CSV feeds on request: https://quickcommercemap.com/api
- Rewalto — retailer observations by pincode: https://rewalto.com/data/commerce/dmart

These are independent collectors, not platform partners. Using one does not remove the need to check the platform's terms, the vendor's collection policy and the licence you get for redistribution. A portfolio project should not resell such data.

## Legal and ethical boundary

| Action | Status here |
| --- | --- |
| Calling an official affiliate or partner API within its terms | Allowed, not implemented |
| Logging prices by hand while shopping | Allowed, not implemented |
| Buying a licensed dataset | Allowed, not implemented |
| Scraping app or web endpoints against terms | **Not done** |
| Presenting simulated prices as real | **Not done** — every price is labelled `simulated` |

The reason is not only legal caution. Unsupported scraping produces fragile pipelines, pincode-specific numbers presented as national prices, and a dataset that cannot be published. A demo that states its provenance is more useful to a reviewer than one that quietly breaks.

## How a real feed would plug in

`src/ingestion/base.py` defines the contract:

```python
class PriceSource(Protocol):
    name: str
    kind: str        # simulated | manual_log | licensed_feed
    def fetch_products(self) -> pd.DataFrame: ...
    def fetch_history(self, days: int) -> pd.DataFrame: ...
```

Required columns:

- products: `product_id, brand, product_name, variant, category, pack_size, mrp, net_qty, unit`
- history: `date, listing_id, price, reference_price, in_stock, source_type`

A permitted source returns those columns, and the rest of the pipeline — normalisation, baselines, classification, inflation, basket costing, dashboard — runs unchanged. `source_type` travels with every row into SQLite and is rendered in the app, so a mixed dataset (simulated + manual log + licensed feed) stays honest.

For example, a household could log its own weekly shop into a CSV with `source_type = manual_log` for a handful of SKUs. That would produce a small but real dataset with the same analytics.

## What production would need

1. A commercial licence or affiliate approval for the platforms that matter.
2. A per-pincode model, because quick-commerce prices differ by dark store.
3. A refresh schedule and a staleness indicator on every price.
4. An audit trail: source, URL, read time, and a hash of the response.
5. A review queue for SKU matching across platforms.
6. A legal review of how prices are displayed and how long they are cached.

## Sources

- DMRC fares: https://delhimetrorail.com/fare
- DTC pass: https://dtc.delhi.gov.in/dtc/get-dtc-pass
- Flipkart Affiliate API: https://affiliate.flipkart.com/api-docs/af_overview.html
- Amazon Creators API summary: https://datamint.xyz/guides/amazon-product-api
- Quick-commerce API facts: https://www.crawlify.ai/platforms/quick-commerce-india

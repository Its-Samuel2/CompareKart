# Sample insights

All numbers come from the current build (`seed 20261210`, dataset ends 10 Dec 2026). Product prices are simulated. Read them as a demonstration of the method, not as market facts.

## 1. The cheapest sticker is not the cheapest checkout

For Nivea Nourishing Body Milk, 400 ml:

| Platform | Shelf | Delivery | Fee | Coupon | Checkout | Unit price |
| --- | --- | --- | --- | --- | --- | --- |
| Myntra | ₹308 | ₹49 | ₹0 | ₹31 | ₹327 | ₹771/L |
| Zepto | ₹334 | ₹23 | ₹7 | ₹0 | ₹321 | ₹835/L |
| Nykaa | ₹318 | ₹49 | ₹0 | ₹0 | ₹342 | ₹795/L |

Myntra has the lowest shelf price, but Zepto still wins the checkout by ₹6 once delivery, platform fee and Myntra's coupon are applied. Fees flip the ranking. This is why landed cost — not the discount badge — drives every recommendation in the app.

## 2. A "25% off" that is not a discount

Flipkart lists Saffola Gold Refined Oil (1 L) at 25% off. Its reference price is **+18% above** its own 90-day norm, and the shelf price is **+2.8%** against the 90-day baseline. The shopper saves nothing versus the normal price; the badge is manufacturing urgency.

The same pattern appears on JioMart (Fortune sunflower oil, reference +23%) and on Amul Taaza milk at Flipkart (reference +9%, shelf price −0.6%). Five products carry this status in the snapshot.

## 3. Real cuts exist, and they cluster in staples

22 products have a genuine drop somewhere. The largest, after unit normalisation:

| Product | Pack | Platform | Price | 90-day baseline | Drop |
| --- | --- | --- | --- | --- | --- |
| Nivea Nourishing Body Milk | 400 ml | Myntra | ₹308 | ₹1,024/L | −24.7% |
| Haldiram's Aloo Bhujia | 400 g | DMart Ready | ₹78 | ₹254/kg | −23.1% |
| Fortune Sunflower Oil | 1 L | BigBasket | ₹127 | ₹159/L | −20.4% |
| Surf Excel Easy Wash | 1 kg | JioMart | ₹98 | ₹121/kg | −19.1% |
| Head & Shoulders | 340 ml | Amazon India | ₹285 | ₹999/L | −16.2% |

The app labels these "buy now if you need this" only when persistence is at least 50% over 14 days. A deep one-week dip becomes "temporary promotion" instead.

## 4. The same basket costs ₹292 more on the costliest complete platform

Monthly basket, 10 SKUs (30 milk pouches, 8 curd cups, 8 breads, atta, oil, dal, noodles, tea, detergent, toothpaste):

| Platform | Checkout | vs cheapest |
| --- | --- | --- |
| DMart Ready | ₹2,677 | — |
| BigBasket | ₹2,739 | +₹62 |
| Amazon India | ₹2,777 | +₹100 |
| JioMart | ₹2,816 | +₹139 |
| Blinkit | ₹2,884 | +₹206 |
| Zepto | ₹2,922 | +₹246 |
| Swiggy Instamart | ₹2,969 | +₹292 |

Seven platforms carry all 10 items. Flipkart carries 9 and is excluded — a cart missing an item is not a cheaper cart. Annualised, the gap is ₹3,502.

The ranking is not fixed over time. The monthly trend shows JioMart cheapest from June to September, then DMart Ready and BigBasket taking turns. A one-off comparison would have been wrong four months out of seven.

## 5. Inflation is not one number

| Shelf | Annualised | Products |
| --- | --- | --- |
| Staples & cooking | +8.2% | 6 |
| Household | +3.5% | 5 |
| Pharmacy | +3.5% | 2 |
| Dairy & bakery | +2.9% | 5 |
| Packaged foods | +0.3% | 4 |
| Beverages | +0.3% | 5 |
| Personal care | −1.3% | 5 |

Median SKU: +2.1%. Staples are the real budget pressure: rice +9.7%, atta +9.0%, toor dal +8.4%. Personal care is flat to falling on this shelf, which matches heavy promo activity rather than deflation in the market.

The first version of this estimator read staples at +6.4% and personal care at −5.9%, because the daily median sat inside promo prices. The 75th-percentile estimator moved every category closer to the generator's true trend ([methodology](methodology.md#5-inflation)).

## 6. The commute dwarfs the grocery saving

Route R1: Dwarka Sector 21 → Connaught Place, 22 km, 22 working days, 44 trips a month.

| Mode | Fare | ₹/km | Time | Monthly |
| --- | --- | --- | --- | --- |
| DTC bus pass | ₹800 pass | 1.14 | 70 min | ₹800 |
| Delhi Metro (off-peak) | ₹43.2 | 1.96 | 48 min | ₹1,901 |
| Delhi Metro (smart card) | ₹48.6 | 2.21 | 48 min | ₹2,138 |
| Delhi Metro (QR) | ₹54 | 2.45 | 48 min | ₹2,376 |
| Two-wheeler | ₹71.6 | 3.25 | 40 min | ₹3,150 |
| Bike taxi | ₹201 | 9.14 | 40 min | ₹8,844 |
| Own car | ₹205 | 9.32 | 45 min | ₹9,020 |
| Auto-rickshaw | ₹255.5 | 11.61 | 55 min | ₹11,242 |
| App cab (1.2 surge) | ₹535.2 | 24.33 | 45 min | ₹23,549 |

The bus pass saves ₹22,749 a month against the cab, or ₹2.73 lakh a year, at the cost of 25 extra minutes each way. The pass breaks even at 32 trips; the household makes 44. Delhi Metro has no unlimited monthly pass, so its best saving is the 10% smart-card or 20% off-peak discount — this project does not invent one.

The two analyses interact: switching from cab to the bus pass saves about 78 times more per month than choosing the cheapest grocery platform.

## 7. Volatility is a buying signal too

A listing with a high 90-day coefficient of variation is a platform that plays with price. Waiting a week has a real expected value there; on a stable listing it does not. The dashboard shows this as volatility in the product view and uses it in the recommendation text ("buy only this week's need").

## Caveats

- Every price above is generated by the simulator. The method is real; the numbers are not market data.
- One serviceable area and one pack per SKU.
- Fee rules are configuration, not a live checkout.
- Commute figures use published tariffs for metro and bus, and transparent models for ride-hailing.

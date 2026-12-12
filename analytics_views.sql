-- SQL views used for validation and for the "SQL checks" panel in the app.
-- Python analytics uses a 90-day *median*; the SQL view uses a 90-day moving
-- average and is labelled ma90 so the two are never confused.

DROP VIEW IF EXISTS v_latest_prices;
CREATE VIEW v_latest_prices AS
SELECT ph.*
FROM price_history ph
JOIN (
    SELECT listing_id, MAX(date) AS max_date
    FROM price_history
    GROUP BY listing_id
) last ON ph.listing_id = last.listing_id AND ph.date = last.max_date;

DROP VIEW IF EXISTS v_price_momentum;
CREATE VIEW v_price_momentum AS
WITH windowed AS (
    SELECT
        listing_id, date, price,
        AVG(price) OVER (
            PARTITION BY listing_id ORDER BY date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS ma7,
        AVG(price) OVER (
            PARTITION BY listing_id ORDER BY date
            ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) AS ma30,
        AVG(price) OVER (
            PARTITION BY listing_id ORDER BY date
            ROWS BETWEEN 89 PRECEDING AND CURRENT ROW
        ) AS ma90
    FROM price_history
)
SELECT
    w.listing_id, w.date, w.price, w.ma7, w.ma30, w.ma90,
    ROUND((w.price / w.ma90 - 1) * 100, 2) AS pct_vs_ma90
FROM windowed w
WHERE w.date = (SELECT MAX(date) FROM price_history);

DROP VIEW IF EXISTS v_shelf_cheapest;
CREATE VIEW v_shelf_cheapest AS
SELECT product_id, listing_id, platform_id, price, reference_price, pct_vs_ma90
FROM (
    SELECT p.*, m.pct_vs_ma90,
           ROW_NUMBER() OVER (PARTITION BY p.product_id ORDER BY p.price) AS rn
    FROM v_latest_prices p
    JOIN v_price_momentum m ON p.listing_id = m.listing_id
    WHERE p.in_stock = 1
) ranked
WHERE rn = 1;

DROP VIEW IF EXISTS v_platform_price_index;
CREATE VIEW v_platform_price_index AS
SELECT
    l.platform_id,
    COUNT(DISTINCT p.product_id) AS products,
    ROUND(AVG(p.price / CAST(p.reference_price AS REAL) * 100), 2) AS avg_pct_of_reference
FROM v_latest_prices p
JOIN listings l ON l.listing_id = p.listing_id
GROUP BY l.platform_id;

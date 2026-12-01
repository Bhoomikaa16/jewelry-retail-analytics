WITH monthly_sku AS (
    SELECT 
        product_id,
        MAX(sub_category) AS category,
        MAX(metal) AS metal,
        MAX(gemstone) AS gemstone,
        order_month,
        SUM(quantity) AS monthly_qty,
        SUM(revenue) AS monthly_rev
    FROM purchases
    WHERE sub_category != 'uncategorized'
    GROUP BY product_id, order_month
),
sku_stats AS (
    SELECT 
        product_id,
        MAX(category) AS category,
        MAX(metal) AS metal,
        MAX(gemstone) AS gemstone,
        SUM(monthly_rev) AS total_revenue,
        AVG(monthly_qty) AS avg_qty,
        SQRT(MAX(0, AVG(monthly_qty * monthly_qty) - AVG(monthly_qty) * AVG(monthly_qty))) AS std_qty
    FROM monthly_sku
    GROUP BY product_id
    HAVING COUNT(order_month) >= 2
),
ranked AS (
    SELECT 
        *,
        SUM(total_revenue) OVER (ORDER BY total_revenue DESC) / SUM(total_revenue) OVER () AS cum_rev_share,
        CASE WHEN avg_qty > 0 THEN std_qty / avg_qty ELSE 999 END AS cv
    FROM sku_stats
)
SELECT 
    product_id, category, metal, gemstone,
    ROUND(total_revenue, 2) AS total_revenue,
    CASE WHEN cum_rev_share <= 0.80 THEN 'A' WHEN cum_rev_share <= 0.95 THEN 'B' ELSE 'C' END AS abc_class,
    CASE WHEN cv <= 0.50 THEN 'X' WHEN cv <= 1.00 THEN 'Y' ELSE 'Z' END AS xyz_class
FROM ranked
ORDER BY total_revenue DESC;
WITH valid_users AS (
    SELECT * FROM purchases WHERE user_id != -1
),
first_buy AS (
    SELECT user_id, MIN(order_month) AS cohort_month
    FROM valid_users
    GROUP BY user_id
),
cohort_activity AS (
    SELECT 
        f.cohort_month,
        (CAST(SUBSTR(v.order_month, 1, 4) AS INT) - CAST(SUBSTR(f.cohort_month, 1, 4) AS INT)) * 12 +
        (CAST(SUBSTR(v.order_month, 6, 2) AS INT) - CAST(SUBSTR(f.cohort_month, 6, 2) AS INT)) AS month_idx,
        COUNT(DISTINCT v.user_id) AS active_users
    FROM valid_users v
    JOIN first_buy f ON v.user_id = f.user_id
    GROUP BY f.cohort_month, month_idx
)
SELECT 
    cohort_month, month_idx, active_users,
    FIRST_VALUE(active_users) OVER (PARTITION BY cohort_month ORDER BY month_idx) AS cohort_size,
    ROUND(100.0 * active_users / FIRST_VALUE(active_users) OVER (PARTITION BY cohort_month ORDER BY month_idx), 2) AS retention_pct
FROM cohort_activity
ORDER BY cohort_month, month_idx;
SELECT 
    sub_category,
    metal,
    gemstone,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(AVG(price), 2) AS avg_item_price,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2) AS revenue_share_pct
FROM purchases
WHERE sub_category != 'uncategorized'
GROUP BY sub_category, metal, gemstone
ORDER BY total_revenue DESC
LIMIT 15;
/*
SQL Operations and Queries
There are the 22 operations and queries.
*/

-- Setup: use IDs from database/seed.sql.
SET @buyer_id = 1;
SET @seller_id = 13;
SET @product_id = 1;
SET @order_id = 1;
SET @review_store_id = 2;
SET @promotion_id = 2;

-- Use UTC for the order-history timestamps.
SET time_zone = '+00:00';

-- Use one reference time.
SET @run_time = CURRENT_TIMESTAMP;
SET @month_start = CAST(DATE_FORMAT(@run_time, '%Y-%m-01') AS DATE);
SET @month_end = DATE_ADD(@month_start, INTERVAL 1 MONTH);

-- Replace with Calgary's actual date when executing.
SET @market_today = CAST('2026-11-27' AS DATE);

-- Record the execution environment.
SELECT
    DATABASE() AS database_name,
    VERSION() AS mysql_version,
    @run_time AS execution_time;


/*
01: Find food items currently available to purchase.
*/
SELECT
    p.id AS product_id,
    p.name AS product_name,
    p.category,
    s.name AS store_name,
    i.quantity_available,
    p.unit
FROM products p
JOIN listings l ON l.id = p.listing_id
JOIN stores s ON s.id = l.store_id
JOIN inventory i ON i.product_id = p.id
WHERE p.is_active = TRUE
  AND l.is_active = TRUE
  AND s.is_active = TRUE
  AND i.quantity_available > 0
  AND (
    p.best_before IS NULL
    OR p.best_before >= @market_today
)
ORDER BY p.name, p.id;


/*
02: Check available and reserved quantities for one product.
*/
SELECT
    p.id AS product_id,
    p.name,
    i.quantity_available,
    i.quantity_reserved,
    p.unit
FROM products p
JOIN inventory i ON i.product_id = p.id
WHERE p.id = @product_id;


/*
03: Find listings created within the last 24 hours.
*/
SELECT
    l.id AS listing_id,
    l.title,
    s.name AS store_name,
    l.is_active,
    l.created_at
FROM listings l
JOIN stores s ON s.id = l.store_id
WHERE l.created_at >= DATE_SUB(@run_time, INTERVAL 1 DAY)
  AND l.created_at <= @run_time
ORDER BY l.created_at DESC, l.id DESC;


/*
04: Count orders created during the selected month.
*/
SELECT
    @month_start AS month_start,
    @month_end AS next_month_start,
    COUNT(*) AS orders_created
FROM orders
WHERE created_at >= @month_start
  AND created_at < @month_end;


/*
05: Rank sellers by completed order value.
*/
SELECT
    u.id AS seller_user_id,
    COALESCE(se.display_name, u.username) AS seller_name,
    COUNT(*) AS completed_order_count,
    SUM(o.total_amount) AS completed_order_value
FROM orders o
JOIN stores s ON s.id = o.store_id
JOIN sellers se ON se.user_id = s.seller_user_id
JOIN users u ON u.id = se.user_id
WHERE o.status = 'completed'
  AND o.created_at >= DATE_SUB(@run_time, INTERVAL 30 DAY)
  AND o.created_at <= @run_time
GROUP BY u.id, se.display_name, u.username
ORDER BY completed_order_value DESC,
         completed_order_count DESC,
         u.id
LIMIT 10;


/*
06: Search available products by name, category and sale price.
*/
SELECT
    p.id AS product_id,
    p.name,
    p.category,
    p.unit,
    ROUND(p.price * (1 - COALESCE(pr.discount_percent, 0) / 100), 2) AS sale_price
FROM products p
JOIN listings l ON l.id = p.listing_id
JOIN stores s ON s.id = l.store_id
JOIN inventory i ON i.product_id = p.id
LEFT JOIN promotions pr
    ON pr.product_id = p.id
    AND pr.is_active = TRUE
WHERE p.is_active = TRUE
  AND l.is_active = TRUE
  AND s.is_active = TRUE
  AND i.quantity_available > 0
  AND p.name LIKE '%carrot%'
  AND p.category = 'Vegetables'
  AND ROUND(p.price * (1 - COALESCE(pr.discount_percent, 0) / 100), 2) BETWEEN 0.10 AND 4.00
  AND (
    p.best_before IS NULL
    OR p.best_before >= @market_today
)
ORDER BY sale_price, p.id;


/*
07: Show available products with active discounts.
*/
SELECT
    p.id AS product_id,
    p.name,
    p.price AS original_price,
    pr.discount_percent,
    ROUND(p.price * (1 - pr.discount_percent / 100), 2) AS sale_price,
    p.unit
FROM products p
JOIN promotions pr
    ON pr.product_id = p.id
    AND pr.is_active = TRUE
JOIN listings l ON l.id = p.listing_id
JOIN stores s ON s.id = l.store_id
JOIN inventory i ON i.product_id = p.id
WHERE p.is_active = TRUE
  AND l.is_active = TRUE
  AND s.is_active = TRUE
  AND i.quantity_available > 0
  AND (
    p.best_before IS NULL
    OR p.best_before >= @market_today
)
ORDER BY pr.discount_percent DESC, p.id;


/*
08: Show active stores and their pickup addresses.
*/
SELECT
    s.id AS store_id,
    s.name AS store_name,
    a.street,
    a.city,
    a.province,
    a.postal_code,
    a.country
FROM stores s
JOIN addresses a ON a.id = s.address_id
WHERE s.is_active = TRUE
ORDER BY s.id;


/*
09: Show a buyer's order history with store names.
*/
SELECT
    o.id AS order_id,
    s.name AS store_name,
    o.status,
    o.total_amount,
    o.created_at
FROM orders o
JOIN stores s ON s.id = o.store_id
WHERE o.buyer_user_id = @buyer_id
ORDER BY o.id DESC;


/*
10: Show order items and calculate line totals.
*/
SELECT
    product_id,
    product_name,
    quantity,
    unit,
    unit_price,
    ROUND(quantity * unit_price, 2) AS line_total
FROM order_items
WHERE order_id = @order_id
ORDER BY product_id;


/*
11: Summarize completed orders and their total value.
*/
SELECT
    COUNT(*) AS completed_order_count,
    COALESCE(SUM(total_amount), 0) AS completed_order_value
FROM orders
WHERE status = 'completed';


/*
12: Summarize quantities sold through completed orders.
*/
SELECT
    oi.product_id,
    oi.product_name,
    oi.unit,
    SUM(oi.quantity) AS quantity_sold
FROM order_items oi
JOIN orders o ON o.id = oi.order_id
WHERE o.status = 'completed'
GROUP BY oi.product_id, oi.product_name, oi.unit
ORDER BY oi.product_name, oi.product_id;


/*
13: Find stores with an average rating of at least 4.
*/
SELECT
    s.id AS store_id,
    s.name AS store_name,
    COUNT(*) AS review_count,
    ROUND(AVG(r.rating), 1) AS average_rating
FROM stores s
JOIN reviews r ON r.store_id = s.id
GROUP BY s.id, s.name
HAVING AVG(r.rating) >= 4
ORDER BY average_rating DESC, s.id;


/*
14: Show orders belonging to a seller's stores.
*/
SELECT
    id AS order_id,
    store_id,
    status,
    total_amount,
    created_at
FROM orders
WHERE store_id IN (
    SELECT id
    FROM stores
    WHERE seller_user_id = @seller_id
)
ORDER BY id DESC;


/*
15: Show open item requests for sellers to review.
*/
SELECT
    id AS request_id,
    buyer_user_id,
    item_name,
    quantity,
    unit,
    max_unit_price,
    status
FROM item_requests
WHERE status = 'open'
ORDER BY id DESC;


/*
16: Show inventory belonging to one seller.
*/
SELECT
    p.id AS product_id,
    p.name AS product_name,
    s.name AS store_name,
    i.quantity_available,
    i.quantity_reserved,
    p.unit
FROM inventory i
JOIN products p ON p.id = i.product_id
JOIN listings l ON l.id = p.listing_id
JOIN stores s ON s.id = l.store_id
WHERE s.seller_user_id = @seller_id
ORDER BY p.name, p.id;


/*
17: Retrieve the receipt for an order.
*/
SELECT
    order_id,
    total_amount,
    issued_at
FROM billing
WHERE order_id = @order_id;


/*
Precondition for the review operations: this result must be 0.
If it is not 0, choose another buyer/store pair without a review.
*/
SELECT COUNT(*) AS existing_review_count
FROM reviews
WHERE buyer_user_id = @buyer_id
  AND store_id = @review_store_id;


/*
Below queries make temporary data changes.
Do not commit this demonstration transaction.
*/
START TRANSACTION;


/*
18: Ensure that the buyer has a shopping cart.
An existing cart is reused instead of creating a duplicate.
*/
INSERT INTO shopping_carts (buyer_user_id)
VALUES (@buyer_id)
ON DUPLICATE KEY UPDATE buyer_user_id = @buyer_id;

-- Get the result
SELECT id, buyer_user_id, created_at
FROM shopping_carts
WHERE buyer_user_id = @buyer_id;

/*
19: Create a buyer's review.
*/
INSERT INTO reviews (buyer_user_id, store_id, rating, comment)
VALUES (
    @buyer_id,
    @review_store_id,
    4,
    'Good produce and a convenient pickup location.'
);

-- Keep the ID generated by the successful INSERT.
SET @demo_review_id = LAST_INSERT_ID();

-- Get the result
SELECT id, buyer_user_id, store_id, rating, comment
FROM reviews
WHERE id = @demo_review_id;

/*
20: Update the newly created review.
*/
UPDATE reviews
SET rating = 5,
    comment = 'Good produce and a very convenient pickup location.'
WHERE id = @demo_review_id;

-- Get the result
SELECT id, buyer_user_id, store_id, rating, comment
FROM reviews
WHERE id = @demo_review_id;

/*
21: Change a product's active promotion to 20 percent.
*/
UPDATE promotions
SET discount_percent = 20.00, is_active = TRUE
WHERE id = @promotion_id;

-- Get the result
SELECT
    pr.id AS promotion_id,
    p.name,
    pr.discount_percent,
    ROUND(p.price * (1 - pr.discount_percent / 100), 2) AS sale_price
FROM promotions pr
JOIN products p ON p.id = pr.product_id
WHERE pr.id = @promotion_id;

/*
22: Delete the review created.
*/
DELETE FROM reviews
WHERE id = @demo_review_id;

-- Get the result
SELECT COUNT(*) AS remaining_demo_reviews
FROM reviews
WHERE id = @demo_review_id;

/*
Restore the data changed.
*/
ROLLBACK;

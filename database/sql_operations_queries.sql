/*
SQL Operations and Queries (ENSF 608)
27 operations and queries on the Virtual Farmers Market database. Load
database/schema.sql and database/seed.sql first. The data changes (20-25) run in
a transaction that is rolled back at the end, so the file can be run repeatedly.

Category (each operation is counted once)                 Operations
INSERT                                                    20, 21
UPDATE                                                    22, 23
DELETE                                                    24, 25
Filtering (WHERE, LIKE, IN, BETWEEN, AND, OR)             02, 03, 14, 15, 17
ORDER BY / DISTINCT / LIMIT                               07, 10
Aggregate functions (COUNT, SUM, AVG, MIN, MAX)           04, 11, 19
GROUP BY, including HAVING                                12, 13
INNER JOIN (01 and 16 join four tables)                   01, 08, 09, 16
LEFT JOIN                                                 06, 18
JOINs combined with aggregates, filtering and grouping    05
Stored procedures (26 takes an input parameter)           26, 27
*/

-- Setup: use IDs from database/seed.sql.
SET @buyer_id = 1;
SET @seller_id = 13;
SET @product_id = 1;
SET @order_id = 1;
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
Each review belongs to an order, so a store's reviews are the reviews of its orders.
*/
SELECT
    s.id AS store_id,
    s.name AS store_name,
    COUNT(*) AS review_count,
    ROUND(AVG(r.rating), 1) AS average_rating
FROM reviews r
JOIN orders o ON o.id = r.order_id
JOIN stores s ON s.id = o.store_id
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
18: Find in-stock products that have never been ordered.
These are the foods most at risk of going unsold (SDG 12), so sellers may want to
promote them.
*/
SELECT
    p.id AS product_id,
    p.name AS product_name,
    s.name AS store_name,
    i.quantity_available,
    p.unit,
    p.best_before
FROM products p
JOIN listings l ON l.id = p.listing_id
JOIN stores s ON s.id = l.store_id
JOIN inventory i ON i.product_id = p.id
LEFT JOIN order_items oi ON oi.product_id = p.id
WHERE oi.order_id IS NULL
  AND p.is_active = TRUE
  AND l.is_active = TRUE
  AND s.is_active = TRUE
  AND i.quantity_available > 0
ORDER BY p.best_before IS NULL, p.best_before, p.name;


/*
19: Price range of food buyers can order now (lowest, highest and average sale price).
*/
SELECT
    COUNT(*) AS available_products,
    MIN(ROUND(p.price * (1 - COALESCE(pr.discount_percent, 0) / 100), 2)) AS lowest_sale_price,
    MAX(ROUND(p.price * (1 - COALESCE(pr.discount_percent, 0) / 100), 2)) AS highest_sale_price,
    ROUND(AVG(p.price * (1 - COALESCE(pr.discount_percent, 0) / 100)), 2) AS average_sale_price
FROM products p
JOIN inventory i ON i.product_id = p.id
LEFT JOIN promotions pr ON pr.product_id = p.id AND pr.is_active = TRUE
WHERE p.is_active = TRUE
  AND i.quantity_available > 0
  AND (p.best_before IS NULL OR p.best_before >= @market_today);


/*
Setup for the review operations: one of the buyer's completed orders that has no
review yet (each order can be reviewed once).
*/
SET @review_order_id = (
    SELECT o.id
    FROM orders o
    LEFT JOIN reviews r ON r.order_id = o.id
    WHERE o.buyer_user_id = @buyer_id
      AND o.status = 'completed'
      AND r.id IS NULL
    ORDER BY o.id DESC
    LIMIT 1
);
SELECT @review_order_id AS order_to_review;


/*
Below queries make temporary data changes.
Do not commit this demonstration transaction.
*/
START TRANSACTION;


/*
20: Ensure that the buyer has a shopping cart.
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
21: Create a buyer's review of a completed order.
*/
INSERT INTO reviews (order_id, rating, comment)
VALUES (
    @review_order_id,
    4,
    'Good produce and a convenient pickup location.'
);

-- Keep the ID generated by the successful INSERT.
SET @demo_review_id = LAST_INSERT_ID();

-- Get the result, with the buyer and store read from the order
SELECT r.id, r.order_id, o.buyer_user_id, o.store_id, r.rating, r.comment
FROM reviews r
JOIN orders o ON o.id = r.order_id
WHERE r.id = @demo_review_id;

/*
22: Update the newly created review.
*/
UPDATE reviews
SET rating = 5,
    comment = 'Good produce and a very convenient pickup location.'
WHERE id = @demo_review_id;

-- Get the result
SELECT id, order_id, rating, comment
FROM reviews
WHERE id = @demo_review_id;

/*
23: Change a product's active promotion to 20 percent.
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
24: Delete the review created.
*/
DELETE FROM reviews
WHERE id = @demo_review_id;

-- Get the result
SELECT COUNT(*) AS remaining_demo_reviews
FROM reviews
WHERE id = @demo_review_id;

/*
25: Remove item requests that buyers have cancelled.
*/
SELECT COUNT(*) AS cancelled_requests_before
FROM item_requests
WHERE status = 'cancelled';

DELETE FROM item_requests
WHERE status = 'cancelled';

-- Get the result
SELECT status, COUNT(*) AS requests
FROM item_requests
GROUP BY status
ORDER BY status;

/*
Restore the data changed.
*/
ROLLBACK;


/*
26: Stored procedure with an input parameter: food close to its best-before date.
Lists in-stock products at active stores that are best before within p_days days
(from the market date), with any active discount, so sellers can act before the food
goes to waste (SDG 12).
*/
DROP PROCEDURE IF EXISTS products_near_best_before;

DELIMITER //
CREATE PROCEDURE products_near_best_before(IN p_days INT)
BEGIN
    -- The market date set at the top of this file, or today if it is not set.
    DECLARE v_today DATE DEFAULT COALESCE(@market_today, CURRENT_DATE());
    SELECT
        p.id AS product_id,
        p.name AS product_name,
        s.name AS store_name,
        p.best_before,
        DATEDIFF(p.best_before, v_today) AS days_left,
        i.quantity_available,
        p.unit,
        COALESCE(pr.discount_percent, 0) AS discount_percent
    FROM products p
    JOIN listings l ON l.id = p.listing_id
    JOIN stores s ON s.id = l.store_id
    JOIN inventory i ON i.product_id = p.id
    LEFT JOIN promotions pr ON pr.product_id = p.id AND pr.is_active = TRUE
    WHERE p.is_active = TRUE
      AND l.is_active = TRUE
      AND s.is_active = TRUE
      AND i.quantity_available > 0
      AND p.best_before BETWEEN v_today AND DATE_ADD(v_today, INTERVAL p_days DAY)
    ORDER BY p.best_before, p.name;
END //
DELIMITER ;

CALL products_near_best_before(2);


/*
27: Stored procedure: food recovered through completed orders, by category.
Summarizes how much surplus food was sold instead of wasted (SDG 12).
*/
DROP PROCEDURE IF EXISTS food_recovery_by_category;

DELIMITER //
CREATE PROCEDURE food_recovery_by_category()
BEGIN
    SELECT
        p.category,
        COUNT(DISTINCT o.id) AS completed_orders,
        SUM(oi.quantity) AS quantity_sold,
        SUM(ROUND(oi.quantity * oi.unit_price, 2)) AS sales_value
    FROM order_items oi
    JOIN orders o ON o.id = oi.order_id
    JOIN products p ON p.id = oi.product_id
    WHERE o.status = 'completed'
    GROUP BY p.category
    ORDER BY sales_value DESC;
END //
DELIMITER ;

CALL food_recovery_by_category();
